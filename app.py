import base64, ctypes as c, io, json, os, subprocess, tempfile, threading, urllib.request, uuid, wave
from pathlib import Path
from flask import Flask, request, send_file, abort
from PIL import Image, ImageOps, ImageDraw, ImageFont
import espeakng_loader as engine

root = Path(__file__).resolve().parent
assets = root / "static"
data = root / "data"
data.mkdir(exist_ok=True)
app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=15 * 1024**2, TRUSTED_HOSTS=["localhost", "127.0.0.1"]
)
key = os.getenv("GEMINI_API_KEY")
lock = threading.Lock()
Image.MAX_IMAGE_PIXELS = 24000000


@app.before_request
def guard():
    if request.method == "POST" and (
        request.headers.get("X-Studio") != "1"
        or request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
    ):
        abort(403)


@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.get("/config")
def config():
    return {"ai": bool(key)}


@app.get("/media/<uuid:id>")
def media(id):
    path = data / (str(id) + ".mp4")
    if not path.exists():
        abort(404)
    return send_file(path, download_name="Maya-" + str(id)[:8] + ".mp4")


def speech(text, lang, path):
    lib = c.CDLL(str(engine.get_library_path()))
    rate = lib.espeak_Initialize(2, 0, str(engine.get_data_path()).encode(), 0)
    chunks = []

    @c.CFUNCTYPE(c.c_int, c.POINTER(c.c_short), c.c_int, c.c_void_p)
    def capture(samples, n, _):
        if n:
            chunks.append(c.string_at(samples, 2 * n))
        return 0

    try:
        lib.espeak_SetSynthCallback(capture)
        if lib.espeak_SetVoiceByName(lang.encode()):
            raise ValueError("Voice unavailable")
        lib.espeak_SetParameter(1, 166, 0)
        s = text.encode()
        lib.espeak_Synth(s, len(s) + 1, 0, 1, 0, 1, None, None)
        with wave.open(str(path), "wb") as w:
            w.setparams((1, 2, rate, 0, "NONE", ""))
            w.writeframes(b"".join(chunks))
            return w.getnframes() / rate
    finally:
        lib.espeak_Terminate()


def caption(text, size, path):
    layer = Image.new("RGBA", size)
    d = ImageDraw.Draw(layer)
    for px in range(42, 19, -2):
        font = ImageFont.truetype(str(assets / "Mixed.ttf"), px)
        lines = [""]
        for word in text.split():
            trial = (lines[-1] + " " + word).strip()
            if font.getlength(trial) > size[0] - 90:
                lines.append(word)
            else:
                lines[-1] = trial
        if len(lines) <= 4 and all(font.getlength(l) <= size[0] - 90 for l in lines):
            break
    else:
        raise ValueError("Shorten the caption or add spaces.")
    h = int(px * 1.65)
    y = int(size[1] * 0.91) - h * len(lines)
    d.rounded_rectangle(
        (22, y - 10, size[0] - 22, y + h * len(lines) + 10), 22, (11, 9, 24, 205)
    )
    for i, line in enumerate(lines):
        d.text(
            (size[0] / 2, y + h * (i + 0.5)), line, anchor="mm", font=font, fill="white"
        )
    layer.save(path)


def local(p, img, tmp, out):
    secs = p["seconds"]
    size = (720, 1280) if p["ratio"] == "9:16" else (1280, 720)
    w, h = size
    src = ImageOps.fit(img, (w * 2, h * 2), centering=(0.5, 0.06))
    src.save(tmp / "art.jpg", quality=95)
    cmd = ["ffmpeg", "-loglevel", "error", "-i", str(tmp / "art.jpg")]
    filters = []
    audio = []
    idx = 1
    z = {"in": "1+0.18", "out": "1.18-0.18", "still": "1+0"}[
        p["motion"]
    ] + f"*on/{secs*24-1}"
    filters.append(
        f"[0:v]zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)*0.06':d={secs*24}:s={w}x{h}:fps=24[base]"
    )
    video = "[base]"
    text = p["text"].strip()
    if text and p.get("captions"):
        caption(text, size, tmp / "sub.png")
        cmd += ["-i", str(tmp / "sub.png")]
        filters.append("[base][1:v]overlay=0:0[final]")
        video = "[final]"
        idx += 1
    if text and p["voice"] != "off":
        duration = speech(text, p["voice"], tmp / "speech.wav")
        if duration > secs:
            raise ValueError(
                f"Narration needs {duration:.1f}s. Increase duration or shorten the line."
            )
        cmd += ["-i", str(tmp / "speech.wav")]
        audio.append(f"[{idx}:a]")
        idx += 1
    if p.get("music"):
        cmd += ["-stream_loop", "-1", "-i", str(assets / "bells.mp3")]
        filters.append(f"[{idx}:a]volume=0.24,afade=t=out:st={secs-1}:d=1[bed]")
        audio.append("[bed]")
    if audio:
        filters.append("".join(audio) + f"amix=inputs={len(audio)}:normalize=0,apad[a]")
    cmd += ["-filter_complex", ";".join(filters), "-map", video]
    if audio:
        cmd += ["-map", "[a]", "-c:a", "aac", "-ar", "44100"]
    subprocess.run(
        cmd
        + [
            "-t",
            str(secs),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
        timeout=240,
    )


def cloud(p, img, out):
    if not key or p.get("consent") != True:
        raise ValueError("Enable the API key and confirm cloud generation.")
    if not p["prompt"].strip():
        raise ValueError("Enter a video prompt.")
    parts = [{"type": "text", "text": p["prompt"]}]
    if p["mode"] == "image":
        buf = io.BytesIO()
        img.thumbnail((1600, 1600))
        img.save(buf, "JPEG", quality=92)
        parts.append(
            {
                "type": "image",
                "mime_type": "image/jpeg",
                "data": base64.b64encode(buf.getvalue()).decode(),
            }
        )
    payload = {
        "model": "gemini-omni-1.2-flash",
        "input": parts,
        "response_format": {"type": "video", "aspect_ratio": p["ratio"]},
    }
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        json.dumps(payload).encode(),
        {"Content-Type": "application/json", "x-goog-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=420) as r:
        response = json.load(r)
    for step in response.get("steps", []):
        if step.get("type") == "model_output":
            for item in step["content"]:
                if item.get("type") == "video" and item.get("data"):
                    out.write_bytes(base64.b64decode(item["data"], validate=True))
                    return
    raise ValueError("No video returned. Check model access and prompt.")


@app.post("/render")
def render():
    if not lock.acquire(False):
        return {"error": "Another export is running."}, 409
    try:
        p = json.loads(request.form["options"])
        if (
            p["ratio"] not in ("9:16", "16:9")
            or p["mode"] not in ("local", "text", "image")
            or p["voice"] not in ("te", "en", "off")
            or p["motion"] not in ("in", "out", "still")
            or type(p["seconds"]) != int
            or not 3 <= p["seconds"] <= 60
            or len(p["text"]) > 180
            or len(p["prompt"]) > 3000
        ):
            raise ValueError("Invalid settings")
        img = None
        if p["mode"] != "text":
            source = request.files.get("image") or assets / (
                {"star": "star.png"}[p["art"]]
            )
            with Image.open(source, formats=["JPEG", "PNG", "WEBP"]) as raw:
                img = ImageOps.exif_transpose(raw).convert("RGB")
        id = str(uuid.uuid4())
        with tempfile.TemporaryDirectory(dir=data) as folder:
            tmp = Path(folder)
            out = tmp / "movie.mp4"
            if p["mode"] == "local":
                local(p, img, tmp, out)
            else:
                cloud(p, img, out)
            subprocess.run(["ffprobe", "-v", "error", str(out)], check=True)
            out.rename(data / (id + ".mp4"))
        return {"url": "/media/" + id}
    except (ValueError, KeyError, TypeError, Image.DecompressionBombError) as exc:
        return {"error": str(exc)}, 400
    except Exception as exc:
        return {
            "error": "Export failed. Check the file, dependencies or provider access. "
            + type(exc).__name__
        }, 502
    finally:
        lock.release()


if __name__ == "__main__":
    app.run(port=5050)
