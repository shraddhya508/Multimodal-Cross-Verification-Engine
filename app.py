from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from pathlib import Path
import uuid, json, os
from datetime import datetime, timezone
from analyzer import analyze_media

BASE = Path(__file__).resolve().parent
UPLOAD_DIR = BASE / "uploads"
RESULT_DIR = BASE / "results"
UPLOAD_DIR.mkdir(exist_ok=True)
RESULT_DIR.mkdir(exist_ok=True)

ALLOWED = {"png", "jpg", "jpeg", "webp", "bmp", "mp4", "mov", "avi", "mkv",
           "wav", "mp3", "m4a", "ogg", "flac"}
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 250 * 1024 * 1024

def allowed_file(name):
    return "." in name and name.rsplit(".", 1)[1].lower() in ALLOWED

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/api/analyze")
def analyze():
    if "media" not in request.files:
        return jsonify({"error": "Please choose a media file."}), 400
    upload = request.files["media"]
    if not upload.filename or not allowed_file(upload.filename):
        return jsonify({"error": "Unsupported file type. Upload an image, video, or audio file."}), 400

    original = secure_filename(upload.filename)
    suffix = Path(original).suffix.lower()
    stored = f"{uuid.uuid4().hex}{suffix}"
    path = UPLOAD_DIR / stored
    upload.save(path)

    try:
        report = analyze_media(path, original)
        report["id"] = uuid.uuid4().hex[:12]
        report["created_at"] = datetime.now(timezone.utc).isoformat()
        out = RESULT_DIR / f"{report['id']}.json"
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        report["report_url"] = f"/api/report/{report['id']}"
        return jsonify(report)
    except Exception as exc:
        path.unlink(missing_ok=True)
        app.logger.exception("Analysis failed")
        return jsonify({"error": f"Analysis could not be completed: {str(exc)}"}), 500

@app.get("/api/report/<report_id>")
def get_report(report_id):
    path = RESULT_DIR / f"{report_id}.json"
    if not path.exists():
        return jsonify({"error": "Report not found."}), 404
    return send_file(path, mimetype="application/json", as_attachment=True,
                     download_name=f"verification-report-{report_id}.json")

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "Multimodal Cross-Verification Engine"})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
