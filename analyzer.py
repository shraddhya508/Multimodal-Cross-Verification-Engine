from pathlib import Path
import mimetypes, math, wave, struct, subprocess, tempfile, os
import numpy as np

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".ogg", ".flac"}

def _base_report(filename, kind):
    return {
        "filename": filename,
        "media_type": kind,
        "overall_status": "Needs review",
        "overall_confidence": None,
        "summary": "Automated screening completed. This report is an assistive assessment, not proof of authenticity or manipulation.",
        "checks": [],
        "limitations": [
            "This starter version uses basic signal and metadata checks, not a trained deepfake classifier.",
            "A normal result does not prove that media is authentic.",
            "A suspicious signal does not prove that media is manipulated.",
            "For reliable identity verification, use consented reference material and validated models."
        ]
    }

def _check(name, status, detail, confidence=None):
    item = {"name": name, "status": status, "detail": detail}
    if confidence is not None:
        item["confidence"] = round(float(confidence), 1)
    return item

def _image_analysis(path):
    try:
        import cv2
        img = cv2.imread(str(path))
        if img is None:
            raise ValueError("Image could not be decoded.")
        h, w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        brightness = float(gray.mean())
        report = _base_report(path.name, "Image")
        report["media_info"] = {"width": w, "height": h, "size_kb": round(path.stat().st_size/1024, 1)}
        report["checks"] = [
            _check("Image readability", "Pass", f"Image decoded successfully ({w} × {h})."),
            _check("Sharpness signal", "Info", f"Laplacian variance: {blur:.1f}. This is a focus/texture metric, not a manipulation detector."),
            _check("Brightness signal", "Info", f"Mean grayscale intensity: {brightness:.1f}/255.")
        ]
        report["overall_confidence"] = None
        return report
    except ImportError:
        raise RuntimeError("OpenCV is missing. Install requirements.txt.")

def _video_analysis(path):
    try:
        import cv2
        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            raise ValueError("Video could not be opened. Check its codec.")
        fps = cap.get(cv2.CAP_PROP_FPS) or 0
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        duration = frame_count / fps if fps > 0 else None
        samples, brightness = 0, []
        # Sample a maximum of 12 frames across the clip for a lightweight preview analysis.
        if frame_count > 0:
            for idx in np.linspace(0, max(frame_count - 1, 0), min(12, frame_count), dtype=int):
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
                ok, frame = cap.read()
                if ok:
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    brightness.append(float(gray.mean()))
                    samples += 1
        cap.release()
        report = _base_report(path.name, "Video")
        report["media_info"] = {
            "width": width, "height": height, "fps": round(fps, 2),
            "frame_count": frame_count,
            "duration_seconds": round(duration, 2) if duration is not None else None,
            "sampled_frames": samples,
            "size_kb": round(path.stat().st_size/1024, 1)
        }
        report["checks"] = [
            _check("Video readability", "Pass" if samples else "Review",
                   f"Decoded {samples} sampled frames."),
            _check("Temporal brightness variation", "Info",
                   f"Sampled-frame brightness standard deviation: {np.std(brightness):.1f}." if brightness else "No frames could be sampled."),
            _check("Lip-sync alignment", "Not evaluated",
                   "This starter build does not yet run a validated lip-sync model."),
            _check("Facial manipulation", "Not evaluated",
                   "This starter build does not run a trained facial-manipulation classifier.")
        ]
        return report
    except ImportError:
        raise RuntimeError("OpenCV is missing. Install requirements.txt.")

def _audio_analysis(path):
    try:
        # Convert common formats to mono PCM WAV using ffmpeg when available.
        source = path
        temp = None
        if path.suffix.lower() != ".wav":
            import shutil
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                report = _base_report(path.name, "Audio")
                report["checks"] = [_check("Audio decoding", "Review",
                    "Install FFmpeg and add it to PATH to analyze this audio format. WAV is supported directly.")]
                report["media_info"] = {"size_kb": round(path.stat().st_size/1024, 1)}
                return report
            fd, temp_name = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            temp = Path(temp_name)
            subprocess.run([ffmpeg, "-y", "-i", str(path), "-ac", "1", "-ar", "16000", str(temp)],
                           capture_output=True, check=True)
            source = temp
        with wave.open(str(source), "rb") as wf:
            channels, rate, frames = wf.getnchannels(), wf.getframerate(), wf.getnframes()
            width, raw = wf.getsampwidth(), wf.readframes(wf.getnframes())
        if temp:
            temp.unlink(missing_ok=True)
        if width == 2:
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        elif width == 1:
            samples = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32)-128)/128.0
        elif width == 4:
            samples = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
        else:
            raise ValueError("Unsupported WAV sample width.")
        duration = frames / rate if rate else 0
        rms = float(np.sqrt(np.mean(samples**2))) if len(samples) else 0
        peak = float(np.max(np.abs(samples))) if len(samples) else 0
        report = _base_report(path.name, "Audio")
        report["media_info"] = {"sample_rate_hz": rate, "channels": channels,
                                "duration_seconds": round(duration, 2),
                                "size_kb": round(path.stat().st_size/1024, 1)}
        report["checks"] = [
            _check("Audio readability", "Pass", f"Decoded audio ({rate} Hz, {channels} channel(s))."),
            _check("Signal level", "Info", f"RMS amplitude: {rms:.4f}; peak amplitude: {peak:.4f}."),
            _check("Synthetic voice detection", "Not evaluated",
                   "No validated synthetic-speech classifier is configured in this starter build.")
        ]
        return report
    except ImportError:
        raise RuntimeError("NumPy is missing. Install requirements.txt.")

def analyze_media(path, original_name):
    ext = path.suffix.lower()
    if ext in IMAGE_EXT:
        result = _image_analysis(path)
    elif ext in VIDEO_EXT:
        result = _video_analysis(path)
    elif ext in AUDIO_EXT:
        result = _audio_analysis(path)
    else:
        raise ValueError("Unsupported media type.")
    result["filename"] = original_name
    result["cross_verification"] = {
        "status": "Not available for single-file input",
        "detail": "Cross-modal comparison requires related image/video/audio evidence or a configured reference set. Uploading one file only performs the checks available for that media type."
    }
    return result
