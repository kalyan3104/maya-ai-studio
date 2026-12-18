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
