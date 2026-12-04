# Multimodal Cross-Verification Engine

A Flask starter application for screening image, video, and audio files and producing a downloadable JSON report.

## What this version actually does
- Accepts common image, video, and audio formats.
- Reads image dimensions and basic image signal measurements.
- Samples video frames and reports basic video metadata and brightness variation.
- Reads WAV audio signal levels. Other audio formats can be converted when FFmpeg is installed.
- Clearly marks advanced checks such as deepfake classification, voice cloning detection, and lip-sync as **Not evaluated** until validated models are integrated.
- Produces a JSON report that can be consumed by a separate main project.

**Important:** This is a functional starter/MVP, not a complete deepfake detector. Basic signal measurements cannot establish whether media is genuine or manipulated.

## Setup

Python 3.10 or newer is recommended.

```bash
# Windows
py -m venv .venv
.venv\\Scripts\\activate

# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

For MP3/M4A/OGG/FLAC analysis, install FFmpeg and make sure `ffmpeg` is available in PATH. WAV works without FFmpeg.

## API

`POST /api/analyze`

Use multipart form data with the file field named `media`.

Example:
```bash
curl -X POST -F "media=@sample.mp4" http://127.0.0.1:5000/api/analyze
```

`GET /api/report/<id>` downloads the generated JSON report.

`GET /health` is a health-check endpoint.

## Integration with the main project

Call `POST https://YOUR-DEPLOYED-DOMAIN/api/analyze` from your main backend. Send the uploaded file as multipart form data using the field name `media`. Do not expose private API keys in browser JavaScript.

## Production checklist
- Set `debug=False`.
- Add authentication, rate limits, HTTPS, and malware scanning.
- Use object storage instead of local uploads for production.
- Add automatic file cleanup and retention limits.
- Add validated, licensed detection models and evaluate them on representative data.
- Keep uncertainty visible; do not label media fake based only on one weak signal.
