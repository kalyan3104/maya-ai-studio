import app, json, subprocess

client = app.app.test_client()
p = dict(
    mode="local",
    art="star",
    text="ఆకాశం నుంచి ఒక చుక్క నా మీద పడింది!",
    seconds=10,
    motion="in",
    voice="te",
    music=True,
    captions=True,
    ratio="9:16",
    prompt="",
)


def export():
    r = client.post(
        "/render", data={"options": json.dumps(p)}, headers={"X-Studio": "1"}
    )
    print(r.json, flush=True)
    assert r.status_code == 200
    file = "data/" + r.json["url"].split("/")[-1] + ".mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-i", file, "-f", "null", "-"], check=True)
    assert (
        float(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "csv=p=0",
                    file,
                ]
            )
        )
        == p["seconds"]
    )


export()
p.update(
    text="A star in the sky",
    voice="en",
    seconds=4,
    ratio="16:9",
    motion="out",
    art="star",
)
export()

from unittest.mock import patch
from pathlib import Path
import tempfile, io, base64

headers = {"X-Studio": "1"}
p.update(music=False, voice="off", text="", seconds=3)


def send():
    return client.post("/render", data={"options": json.dumps(p)}, headers=headers)


silent = send().json["url"].split("/")[-1]
clips = [dict(id=silent, start=0, end=1), dict(id=silent, start=1, end=2)]


def join():
    return client.post(
        "/timeline", json=dict(clips=clips, quality=720, ratio="16:9"), headers=headers
    )


joined = join()
assert joined.status_code == 200 and abs(joined.json["duration"] - 2) < 0.1
clips[0]["start"] = 2
assert join().status_code == 400
p.update(mode="image", prompt="A kitten jumps", provider="wan")
with patch.object(app, "wan_dir", None), patch.object(
    app.urllib.request, "urlopen"
) as net:
    assert send().status_code == 400
    net.assert_not_called()
with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    (folder / "generate.py").touch()
    with patch.object(app, "wan_dir", temp), patch.object(
        app, "weights", temp
    ), patch.object(app.subprocess, "run") as run:
        app.wan(p, app.Image.new("RGB", (120, 120)), folder, folder / "movie.mp4")
        args = run.call_args.args[0]
        assert "--image" in args and "--prompt=A kitten jumps" in args
        assert "GEMINI_API_KEY" not in run.call_args.kwargs["env"]
        app.wan(p, None, folder, folder / "movie.mp4")
        assert "--image" not in run.call_args.args[0]
with patch.object(app, "key", "mock"), patch.object(
    app.urllib.request, "urlopen"
) as net:
    p.update(provider="gemini")
    assert send().status_code == 400
    net.assert_not_called()
    p.update(consent=True)
    encoded = base64.b64encode((app.data / (silent + ".mp4")).read_bytes()).decode()
    net.return_value = io.BytesIO(
        json.dumps(
            {
                "steps": [
                    {
                        "type": "model_output",
                        "content": [{"type": "video", "data": encoded}],
                    }
                ]
            }
        ).encode()
    )
    assert send().status_code == 200
    assert json.loads(net.call_args.args[0].data)["input"][1]["type"] == "image"
print("Timeline, local CLI and cloud request checks passed")

import time

story = dict(
    title="A surprise",
    language="en",
    seconds=0,
    music=False,
    subs=True,
    rows=[dict(voice=1, shot=3, line="Hello!")],
)


def story_test(payload):
    response = client.post("/story", json=payload, headers=headers)
    assert response.status_code == 202
    for _ in range(300):
        result = client.get("/story/" + response.json["job"]).json
        if "error" in result or "url" in result:
            return result
        time.sleep(0.1)
    raise AssertionError("Story render timeout")


result = story_test(story)
assert result.get("progress") == 100, result
assert b"Hello!" in client.get(result["srt"]).data
assert client.get(result["url"]).status_code == 200
assert "error" in story_test(dict(story, rows=[]))
print("Story and caption checks passed")
