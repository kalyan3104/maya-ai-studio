from flask import request, send_file, abort
from pathlib import Path
from array import array
from tempfile import TemporaryDirectory
from threading import Thread
from uuid import uuid4
import subprocess, wave, math
from cartoon import frame, storyboard

RATE = 22050


def timestamp(t):
    seconds, ms = divmod(round(t * 1000), 1000)
    return f"00:{seconds//60:02}:{seconds%60:02},{ms:03}"


def prepare(p, speech, tmp):
    rows = p["rows"]
    if (
        not isinstance(rows, list)
        or not 1 <= len(rows) <= 32
        or p["language"] not in ("te", "en")
        or len(p["title"]) > 55
    ):
        raise ValueError("Use 1–32 scenes and a short title.")
    samples = []
    for i, r in enumerate(rows):
        if (
            not isinstance(r.get("line"), str)
            or not 0 < len(r["line"].strip()) <= 95
            or r["voice"] not in range(5)
            or r["shot"] not in range(20)
        ):
            raise ValueError(f"Check scene {i+1}.")
        r["line"] = " ".join(r["line"].split())
        path = tmp / "voice.wav"
        speech(r["line"], p["language"], path, [48, 58, 33, 69, 78][r["voice"]], 186)
        with wave.open(str(path)) as f:
            audio = array("h", f.readframes(f.getnframes()))
        last = next(
            (j for j in range(len(audio) - 1, -1, -1) if abs(audio[j]) > 90), None
        )
        if last is None:
            raise ValueError(f"No speech in scene {i+1}.")
        audio = audio[: last + 500]
        r["duration"] = len(audio) / RATE
        samples.append(audio)
    spoken = sum(r["duration"] for r in rows)
    minimum = spoken + 0.15 * len(rows) + 0.25
    duration = int(p["seconds"]) or math.ceil(spoken + 0.4 * len(rows) + 0.25)
    if not minimum <= duration <= 180:
        raise ValueError(
            f"Choose Auto or at least {math.ceil(minimum)} seconds. Maximum 180 seconds."
        )
    pause = (duration - 0.25 - spoken) / len(rows)
    mix = array("h", [0]) * (RATE * duration)
    clock = 0.25
    srt = []
    for i, (r, audio) in enumerate(zip(rows, samples)):
        r["start"] = clock
        begin = int(clock * RATE)
        mix[begin : begin + len(audio)] = audio
        end = clock + r["duration"]
        srt.append(f"{i+1}\n{timestamp(clock)} --> {timestamp(end)}\n{r['line']}\n")
        clock = end + pause
    with wave.open(str(tmp / "mix.wav"), "wb") as f:
        f.setparams((1, 2, RATE, 0, "NONE", ""))
        f.writeframes(mix.tobytes())
    (tmp / "movie.srt").write_text("\n".join(srt), encoding="utf8")
    return duration, mix


def register(app, lock, data, assets, speech):
    jobs = {}
    sheet = storyboard()

    @app.get("/storyboard.jpg")
    def shots():
        return app.response_class(sheet, mimetype="image/jpeg")

    def render(id, p):
        try:
            with TemporaryDirectory(dir=data) as folder:
                tmp = Path(folder)
                duration, audio = prepare(p, speech, tmp)
                cmd = [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "rawvideo",
                    "-s",
                    "720x1280",
                    "-pix_fmt",
                    "rgb24",
                    "-r",
                    "24",
                    "-i",
                    "-",
                    "-i",
                    str(tmp / "mix.wav"),
                ]
                if p.get("music"):
                    cmd += [
                        "-stream_loop",
                        "-1",
                        "-i",
                        str(assets / "bells.mp3"),
                        "-filter_complex",
                        f"[2:a]volume=0.18,afade=t=out:st={duration-1}:d=1[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                        "-map",
                        "0:v",
                        "-map",
                        "[a]",
                    ]
                cmd += [
                    "-t",
                    str(duration),
                    "-c:v",
                    "libx264",
                    "-threads",
                    "4",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "17",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-ar",
                    "44100",
                    "-movflags",
                    "+faststart",
                    str(tmp / "movie.mp4"),
                ]
                with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
                    for i in range(duration * 24):
                        chunk = audio[i * RATE // 24 : (i + 1) * RATE // 24]
                        amp = min(
                            1, math.sqrt(sum(x * x for x in chunk) / len(chunk)) / 3100
                        )
                        proc.stdin.write(
                            frame(
                                i, p["rows"], amp, p["title"], p.get("subs")
                            ).tobytes()
                        )
                        if i % 6 == 0:
                            jobs[id] = {"progress": int(i * 99 / (duration * 24))}
                    proc.stdin.close()
                    if proc.wait(timeout=90):
                        raise RuntimeError("Encoding failed.")
                for ext in ["srt", "mp4"]:
                    (tmp / ("movie." + ext)).rename(data / (id + "." + ext))
                jobs[id] = {
                    "progress": 100,
                    "duration": duration,
                    "url": "/media/" + id,
                    "srt": "/subtitles/" + id,
                }
        except ValueError as e:
            jobs[id] = {"error": str(e)}
        except Exception:
            app.logger.exception("Story render failed")
            jobs[id] = {
                "error": "Render failed. Check the script, FFmpeg and voice installation."
            }
        finally:
            lock.release()

    @app.post("/story")
    def story():
        p = request.get_json()
        if not isinstance(p, dict):
            return {"error": "Invalid script"}, 400
        if not lock.acquire(False):
            return {"error": "Another export is running."}, 409
        id = str(uuid4())
        jobs[id] = {"progress": 0}
        Thread(target=render, args=(id, p), daemon=True).start()
        return {"job": id}, 202

    @app.get("/story/<uuid:id>")
    def status(id):
        if str(id) not in jobs:
            abort(404)
        return jobs[str(id)]

    @app.get("/subtitles/<uuid:id>")
    def subtitles(id):
        path = data / (str(id) + ".srt")
        if not path.exists():
            abort(404)
        return send_file(path, as_attachment=True, download_name="Maya.srt")
