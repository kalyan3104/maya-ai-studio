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


import sys

wan_dir = os.getenv("WAN_DIR")
weights = os.getenv("WAN_WEIGHTS")
wan_python = os.getenv("WAN_PYTHON", sys.executable)


def wan_ready():
    return bool(
        wan_dir
        and weights
        and (Path(wan_dir) / "generate.py").is_file()
        and Path(weights).is_dir()
        and Path(wan_python).is_file()
    )


def wan(p, img, tmp, out):
    if not wan_ready():
        raise ValueError("Configure Wan paths and restart Maya.")
    if not p["prompt"].strip():
        raise ValueError("Enter a prompt.")
    seed = int(p.get("seed", 42))
    if not 0 <= seed < 2**31:
        raise ValueError("Seed out of range")
    wide = p["ratio"] == "16:9"
    size = (1280, 704) if wide else (704, 1280)
    args = [
        wan_python,
        "generate.py",
        "--task",
        "ti2v-5B",
        "--size",
        "%d*%d" % size,
        "--ckpt_dir",
        str(Path(weights).resolve()),
        "--offload_model",
        "True",
        "--convert_model_dtype",
        "--t5_cpu",
        "--base_seed",
        str(seed),
        "--frame_num",
        "121",
        "--save_file",
        str(out),
        "--prompt=" + p["prompt"],
    ]
    if img is not None:
        src = tmp / "reference.png"
        ImageOps.fit(img, size, centering=(0.5, 0.1)).save(src)
        args.extend(["--image", str(src)])
    env = os.environ.copy()
    env.pop("GEMINI_API_KEY", None)
    env["HF_HUB_OFFLINE"] = "1"
    subprocess.run(args, cwd=wan_dir, env=env, timeout=3600, check=True)


def probe(path):
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type:format=duration",
                "-of",
                "json",
                str(path),
            ],
            timeout=15,
        )
    )
    kinds = {s["codec_type"] for s in info["streams"]}
    if "video" not in kinds:
        raise ValueError("Missing video stream.")
    return float(info["format"]["duration"]), "audio" in kinds


def assemble(p, tmp, out):
    clips = p["clips"]
    if not isinstance(clips, list) or not 1 <= len(clips) <= 12:
        raise ValueError("Choose 1–12 clips.")
    if p["ratio"] not in ("9:16", "16:9") or p["quality"] not in (720, 1080):
        raise ValueError("Invalid output format.")
    w = p["quality"]
    h = w * 16 // 9
    if p["ratio"] == "16:9":
        w, h = h, w
    total = 0
    listing = tmp / "list.txt"
    with listing.open("w") as files:
        for i, item in enumerate(clips):
            source = data / (str(uuid.UUID(item["id"])) + ".mp4")
            if not source.exists():
                raise ValueError(
                    f"Clip {i+1} is unavailable. Remove it from the timeline."
                )
            duration, audio = probe(source)
            start = float(item["start"])
            end = float(item["end"])
            if not 0 <= start < end <= duration + 0.06 or end - start < 0.2:
                raise ValueError(f"Check trim times for clip {i+1}.")
            total += end - start
            if total > 300:
                raise ValueError("Maximum length is five minutes.")
            args = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(source)]
            if not audio:
                args += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            args += [
                "-map",
                "0:v:0",
                "-map",
                "0:a:0" if audio else "1:a:0",
                "-t",
                str(end - start),
                "-vf",
                f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24,format=yuv420p",
                "-af",
                "aresample=48000,apad",
                "-ac",
                "2",
                "-c:a",
                "aac",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                str(tmp / f"{i}.mp4"),
            ]
            subprocess.run(args, check=True, timeout=300)
            files.write(f"file {i}.mp4\n")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            str(listing),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
        timeout=120,
    )


@app.post("/timeline")
def timeline():
    if not lock.acquire(False):
        return {"error": "Another export is running."}, 409
    try:
        id = str(uuid.uuid4())
        with tempfile.TemporaryDirectory(dir=data) as folder:
            tmp = Path(folder)
            out = tmp / "timeline.mp4"
            assemble(request.get_json(), tmp, out)
            duration, _ = probe(out)
            out.rename(data / (id + ".mp4"))
        return {"url": "/media/" + id, "duration": duration}
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        return {"error": str(exc)}, 400
    except subprocess.SubprocessError:
        return {"error": "Could not join these clips."}, 502
    finally:
        lock.release()


@app.get("/config")
def config():
    return {"ai": bool(key), "wan": wan_ready()}


@app.get("/media/<uuid:id>")
def media(id):
    path = data / (str(id) + ".mp4")
    if not path.exists():
        abort(404)
    return send_file(path, download_name="Maya-" + str(id)[:8] + ".mp4")


def speech(text, lang, path, pitch=50, speed=166):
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
        lib.espeak_SetParameter(1, speed, 0)
        lib.espeak_SetParameter(3, pitch, 0)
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
    if not key or p.get("consent") is not True:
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
            elif p.get("provider") == "wan":
                wan(p, img, tmp, out)
            elif p.get("provider", "gemini") == "gemini":
                cloud(p, img, out)
            else:
                raise ValueError("Unknown provider")
            duration, _ = probe(out)
            out.rename(data / (id + ".mp4"))
        return {"url": "/media/" + id, "duration": duration}
    except (ValueError, KeyError, TypeError, Image.DecompressionBombError) as exc:
        return {"error": str(exc)}, 400
    except Exception as exc:
        return {
            "error": "Export failed. Check the file, dependencies or provider access. "
            + type(exc).__name__
        }, 502
    finally:
        lock.release()


from story import register

register(app, lock, data, assets, speech)

if __name__ == "__main__":
    app.run(port=5050)
