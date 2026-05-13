"""
lipsync_engine.py
Lipsync engine:
1. Wav2Lip (if installed) — neural lipsync, best quality
2. OpenCV mouth-blend — animates real mouth region cleanly
"""

import os
import cv2
import numpy as np
import librosa
import subprocess
from pathlib import Path


def get_audio_features(audio_path: str, fps: int = 25):
    y, sr = librosa.load(audio_path, sr=16000, mono=True)
    duration    = len(y) / sr
    total_frames = int(duration * fps)
    frame_len   = max(1, len(y) // max(total_frames, 1))

    amplitudes = []
    for i in range(total_frames):
        start = i * frame_len
        end   = min(start + frame_len, len(y))
        chunk = y[start:end]
        rms   = float(np.sqrt(np.mean(chunk ** 2))) if len(chunk) > 0 else 0.0
        amplitudes.append(rms)

    max_amp = max(amplitudes) if amplitudes else 1.0
    if max_amp > 0:
        amplitudes = [a / max_amp for a in amplitudes]

    smooth = amplitudes.copy()
    alpha  = 0.4
    for i in range(1, len(smooth)):
        smooth[i] = alpha * smooth[i] + (1 - alpha) * smooth[i - 1]

    return amplitudes, smooth, duration, total_frames


def detect_mouth_region(img: np.ndarray):
    """
    Detect face and return mouth bounding box (x, y, w, h).
    Uses dlib 68-point landmarks if available, else Haar cascade.
    """
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Try dlib for accurate landmarks
    try:
        import dlib
        detector  = dlib.get_frontal_face_detector()
        predictor_path = str(Path(__file__).parent / "shape_predictor_68_face_landmarks.dat")
        if Path(predictor_path).exists():
            predictor = dlib.shape_predictor(predictor_path)
            dets = detector(gray, 1)
            if len(dets) > 0:
                shape = predictor(gray, dets[0])
                # Landmarks 48-67 are mouth
                pts = np.array([[shape.part(i).x, shape.part(i).y] for i in range(48, 68)])
                mx  = max(0, pts[:,0].min() - 10)
                my  = max(0, pts[:,1].min() - 5)
                mw  = min(w - mx, pts[:,0].max() - pts[:,0].min() + 20)
                mh  = min(h - my, pts[:,1].max() - pts[:,1].min() + 20)
                return int(mx), int(my), int(mw), int(mh)
    except Exception:
        pass

    # Haar cascade fallback
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(80, 80))

    if len(faces) > 0:
        faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)
        fx, fy, fw, fh = faces[0]
        # Mouth is roughly at 75-90% of face height
        mx = fx + int(fw * 0.20)
        my = fy + int(fh * 0.75)   # well below mustache
        mw = int(fw * 0.60)
        mh = int(fh * 0.16)
    else:
        # Heuristic
        mx = int(w * 0.30)
        my = int(h * 0.68)
        mw = int(w * 0.40)
        mh = int(h * 0.10)

    mx = max(0, min(mx, w - 1))
    my = max(0, min(my, h - 1))
    mw = min(mw, w - mx)
    mh = min(mh, h - my)
    return mx, my, mw, mh


def render_mouth_patch(patch: np.ndarray, amp: float, smooth_amp: float) -> np.ndarray:
    """Blend open/close animation into the mouth patch using real skin tones."""
    ph, pw  = patch.shape[:2]
    result  = patch.copy().astype(np.float32)
    open_px = int(ph * 0.5 * smooth_amp) if smooth_amp > 0.05 else 0
    open_px = max(0, min(open_px, ph // 2 - 1))

    if open_px < 2:
        return patch

    cy, cx = ph // 2, pw // 2

    # Dark mouth interior
    mask = np.zeros((ph, pw), dtype=np.float32)
    cv2.ellipse(mask, (cx, cy), (int(pw * 0.40), open_px), 0, 0, 360, 1.0, -1)
    mask = cv2.GaussianBlur(mask, (7, 7), 3)
    dark = np.array([15, 10, 12], dtype=np.float32)
    mask3 = np.stack([mask]*3, axis=2)
    result = result * (1 - mask3) + dark * mask3

    # Teeth
    if open_px > int(ph * 0.12):
        tm = np.zeros((ph, pw), dtype=np.float32)
        th = max(2, int(open_px * 0.35))
        ty = cy - open_px + th
        cv2.ellipse(tm, (cx, ty), (int(pw * 0.28), th), 0, 0, 360, 1.0, -1)
        tm = cv2.GaussianBlur(tm, (5, 5), 2) * 0.80
        teeth = np.array([222, 218, 210], dtype=np.float32)
        tm3 = np.stack([tm]*3, axis=2)
        result = result * (1 - tm3) + teeth * tm3

    return np.clip(result, 0, 255).astype(np.uint8)


def _opencv_lipsync(image_path: str, audio_path: str, output_path: str) -> str:
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    h, w = img.shape[:2]
    mx, my, mw, mh = detect_mouth_region(img)
    print(f"  Mouth region: x={mx} y={my} w={mw} h={mh} (image {w}x{h})")

    fps = 25
    amplitudes, smooth_amps, duration, total_frames = get_audio_features(audio_path, fps)

    temp_path = output_path.replace(".mp4", "_noaudio.mp4")
    fourcc    = cv2.VideoWriter_fourcc(*"mp4v")
    writer    = cv2.VideoWriter(temp_path, fourcc, fps, (w, h))

    for i in range(total_frames):
        amp  = amplitudes[i]  if i < len(amplitudes)  else 0.0
        samp = smooth_amps[i] if i < len(smooth_amps) else 0.0

        frame = img.copy()
        patch = img[my: my + mh, mx: mx + mw].copy()
        animated = render_mouth_patch(patch, amp, samp)

        # Feathered blend
        feather = np.ones((mh, mw), dtype=np.float32)
        border  = max(2, min(mh, mw) // 5)
        for b in range(border):
            v = b / border
            feather[b, :]    = np.minimum(feather[b, :],    v)
            feather[-(b+1),:] = np.minimum(feather[-(b+1),:], v)
            feather[:, b]    = np.minimum(feather[:, b],    v)
            feather[:,-(b+1)] = np.minimum(feather[:,-(b+1)], v)

        f3 = np.stack([feather]*3, axis=2)
        region  = frame[my: my+mh, mx: mx+mw].astype(np.float32)
        blended = region * (1 - f3) + animated.astype(np.float32) * f3
        frame[my: my+mh, mx: mx+mw] = np.clip(blended, 0, 255).astype(np.uint8)
        writer.write(frame)

    writer.release()

    cmd = [
        "ffmpeg", "-i", temp_path, "-i", audio_path,
        "-c:v", "libx264", "-preset", "fast", "-crf", "22",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        output_path, "-y", "-loglevel", "error",
    ]
    r = subprocess.run(cmd)
    if Path(temp_path).exists():
        os.remove(temp_path)
    if r.returncode != 0 or not Path(output_path).exists():
        raise RuntimeError("ffmpeg failed")
    return output_path


def _try_wav2lip(image_path, audio_path, output_path) -> bool:
    wav2lip = Path("Wav2Lip")
    ckpt    = wav2lip / "checkpoints" / "wav2lip_gan.pth"
    if not ckpt.exists():
        ckpt = wav2lip / "checkpoints" / "wav2lip.pth"
    if not wav2lip.exists() or not ckpt.exists():
        return False
    try:
        cmd = [
            "python", str(wav2lip / "inference.py"),
            "--checkpoint_path", str(ckpt),
            "--face",    image_path,
            "--audio",   audio_path,
            "--outfile", output_path,
            "--nosmooth",
        ]
        r = subprocess.run(cmd, capture_output=True, timeout=300)
        return r.returncode == 0 and Path(output_path).exists()
    except Exception as e:
        print(f"Wav2Lip error: {e}")
        return False


def create_lipsync_video(image_path: str, audio_path: str, output_path: str) -> str:
    if _try_wav2lip(image_path, audio_path, output_path):
        print("✓ Wav2Lip used")
        return output_path
    print("→ OpenCV mouth-blend")
    return _opencv_lipsync(image_path, audio_path, output_path)
