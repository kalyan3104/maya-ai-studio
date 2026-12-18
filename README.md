# Maya AI Studio
Single-user video studio for short narrated portraits and AI clips. Python Flask, FFmpeg, eSpeak NG and a responsive browser editor.

## Start on Windows, macOS or Linux with Docker
Run from this directory with Docker Desktop running.

```sh
docker build -t maya-studio .
docker run --rm -p 127.0.0.1:5050:5050 -v maya-data:/studio/data maya-studio
```

Open http://127.0.0.1:5050 in a browser. For native Linux use Python 3.12, FFmpeg including ffprobe and libx264, then run
```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

## Make a clip
Motion renders offline. Select the kitten, or upload a JPEG, PNG or WebP below 15 MB. Set a short narration, language, camera and format. Render 3–60 seconds and download the MP4. Voice is synthetic. The camera moves over a still photo. Preview shows the starting composition approximately. Export history is browser-local. Files remain in data/ until removed.

## Optional cloud video
Set GEMINI_API_KEY in the server environment and restart (add -e GEMINI_API_KEY before the image name in docker run). Never commit keys. See https://aistudio.google.com/docs/omni for model access and pricing. Image or text generation sends your prompt and optional image to Google only after confirmation. Specify dialogue in the prompt. Duration, audio and animation depend on the provider. No guaranteed lip sync. No cloud credentials are included.

Use locally. The server has no user authentication, handles one render at a time and must not be exposed to the public internet. A public source repository does not host a running application.

Run python test.py to render and decode two test movies. Assets include original kitten artwork, bells and a merged Noto Sans / Noto Sans Telugu font under OFL (static/font-license.txt).
