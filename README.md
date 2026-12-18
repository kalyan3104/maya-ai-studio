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

## Version 2 — hybrid generation
For Image to video or Text to video, select Local GPU or Cloud. Neither provider is a fallback for the other. The setup indicators check file paths or key presence only. A model run may still fail because of hardware, missing dependencies, provider access, or quota. Keep the browser open until the render finishes.

### Local GPU (native installation)
Use a separate Python environment for the official [Wan 2.2 CLI](https://github.com/Wan-Video/Wan2.2). Follow its installation and GPU requirements, install its dependencies and download the original Wan-AI/Wan2.2-TI2V-5B checkpoint, not the Diffusers version. Verify the official CLI example works before connecting Maya. Use only trusted local installations. The standard Dockerfile is for Motion and cloud modes.

Set these absolute paths before starting Maya in its own environment, replacing the examples with your locations.

```bash
export WAN_DIR=/opt/Wan2.2
export WAN_WEIGHTS=/models/Wan2.2-TI2V-5B
export WAN_PYTHON=/opt/wan-venv/bin/python
python app.py
```

On Windows PowerShell use $env:WAN_DIR = 'C:\Wan2.2' and likewise for the weights and python.exe paths. The app runs generate.py with CPU offload, 121 frames and a user-specified seed. Wan produces silent video. Native output is 704×1280 or 1280×704. Use the timeline for exact 9:16 or 16:9 dimensions. A fixed seed can help compare prompts but cannot guarantee character consistency. No automatic lip sync.

### Timeline
Open a rendered clip from My exports or generate a new one. Choose Add to timeline. Trim using In and Out in seconds, reorder with arrows, preview individual trims muted and select 720p or 1080p. Format in the editor sets the output aspect ratio. Up to 12 clips, 5 minutes total, minimum 0.2 seconds per clip. Export normalizes to 24 fps H.264 with stereo AAC and pads mixed aspect ratios. Scaling to 1080p does not create additional source detail. Timeline edits persist in this browser only.

### Verification
Run python test.py with FFmpeg and the Python requirements installed. It writes sample outputs to data/, tests actual offline rendering and joining and simulates the Wan subprocess and Gemini HTTP responses. It does not spend API credits or load model weights.

## Version 3 — Story director
Open Story director from the clip editor. The included 20-scene Telugu garden story renders locally without a cloud key. Select a thumbnail to change its dialogue, speaker and action. Use the arrows to reorder or add and remove scenes. Paste script accepts one line per scene, with optional speaker labels:

```text
Narrator: ఒక రాత్రి ఇద్దరు దొంగలు వచ్చారు.
Tenali: ఏమేవ్! ఊళ్లో దొంగలు పడ్డారట!
Wife: అయితే మన బంగారం ఎక్కడ దాచాలి?
Purple: బావిలో చూద్దాం!
Green: ముందు నీళ్లు తోడాలి!
```

Choose Telugu or English for the whole movie and match the speaker to a character visible in the selected scene. Pick Auto for natural spacing. Fixed lengths distribute spare time between lines. If speech cannot fit, choose a longer duration or shorten the script. Limit 32 scenes of 95 characters each and three minutes overall.

Render story creates a 720×1280 24 fps MP4 plus a timed SRT file. Captions controls the burned-in subtitles. The draft is local to this browser. Save script downloads the dialogue and speaker labels only. Active jobs can resume polling after a page reload while the same server stays up. My exports in the clip editor also lists finished movies after the director receives the result.

This mode uses a fixed cast and animated 2D scenes. Speech energy controls the speaking character's mouth. Voices are pitch variations of synthetic speech, without phoneme matching or cloning. It does not invoke the separate Wan or Gemini integrations.
