import os
import uuid
import json
import subprocess
import shutil
from pathlib import Path

# ── Load .env ─────────────────────────────────────────────────────────────────
def _load_env():
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, val = line.partition("=")
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key and not os.environ.get(key):
                    os.environ[key] = val
_load_env()

# ── httpx patch ───────────────────────────────────────────────────────────────
try:
    import httpx
    _oc = httpx.Client.__init__
    def _pc(self,*a,**kw): kw.pop("proxies",None); _oc(self,*a,**kw)
    httpx.Client.__init__ = _pc
    _oa = httpx.AsyncClient.__init__
    def _pa(self,*a,**kw): kw.pop("proxies",None); _oa(self,*a,**kw)
    httpx.AsyncClient.__init__ = _pa
except: pass

from flask import Flask, request, jsonify, send_file, Response
from flask_cors import CORS
from groq import Groq
import PyPDF2
from pydub import AudioSegment

# Progress tracking
progress_store = {}

app = Flask(__name__)
CORS(app)

UPLOAD_DIR = Path("uploads");  UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR = Path("outputs");  OUTPUT_DIR.mkdir(exist_ok=True)
SADTALKER_DIR = Path(__file__).parent.parent / "SadTalker"
KOKORO_ONNX   = Path(__file__).parent / "kokoro-v1.0.onnx"
KOKORO_VOICES = Path(__file__).parent / "voices-v1.0.bin"


def get_groq():
    key = os.environ.get("GROQ_API_KEY","").strip()
    if not key: raise ValueError("GROQ_API_KEY not set")
    return Groq(api_key=key)


def extract_pdf_text(pdf_path):
    text = ""
    with open(pdf_path,"rb") as f:
        r = PyPDF2.PdfReader(f)
        for page in r.pages:
            text += (page.extract_text() or "") + "\n"
    return text.strip()


def generate_script(prompt, pdf_text=""):
    client = get_groq()
    system = ("You are a professional video script writer. "
              "Write ONLY spoken words — no stage directions, no headers. "
              "Natural speech, 30-90 seconds at normal pace.")
    if pdf_text:
        user = f"Turn this document into a spoken video script:\n\n{pdf_text[:4000]}\n\nInstructions: {prompt}"
    else:
        user = prompt or "Create a 60-second engaging video script about AI technology."
    r = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role":"system","content":system},{"role":"user","content":user}],
        max_tokens=1024, temperature=0.7)
    return r.choices[0].message.content


def tts_kokoro(script, output_wav):
    """Generate TTS using Kokoro (local, free)."""
    from kokoro_onnx import Kokoro
    import soundfile as sf
    import numpy as np

    kokoro = Kokoro(str(KOKORO_ONNX), str(KOKORO_VOICES))

    # Split into chunks to avoid token limits
    sentences = [s.strip() for s in script.replace('\n',' ').split('.') if s.strip()]
    all_samples = []
    sr = 24000

    for sentence in sentences:
        if not sentence: continue
        samples, sample_rate = kokoro.create(
            sentence + ".", voice="am_adam", speed=0.95, lang="en-us"
        )
        sr = sample_rate
        all_samples.append(samples)
        # Small pause between sentences
        all_samples.append(np.zeros(int(sr * 0.2)))

    combined = np.concatenate(all_samples)
    sf.write(output_wav, combined, sr)

    # Convert to 16kHz mono for lipsync
    wav_16k = output_wav.replace(".wav", "_16k.wav")
    AudioSegment.from_file(output_wav).set_frame_rate(16000).set_channels(1).export(wav_16k, format="wav")
    os.replace(wav_16k, output_wav)
    return output_wav


def tts_groq(script, output_wav):
    """Fallback TTS using Groq Orpheus."""
    import requests
    api_key = os.environ.get("GROQ_API_KEY","").strip()
    resp = requests.post(
        "https://api.groq.com/openai/v1/audio/speech",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model":"canopylabs/orpheus-v1-english","input":script,"voice":"daniel","response_format":"wav"},
    )
    resp.raise_for_status()
    with open(output_wav,"wb") as f: f.write(resp.content)
    wav_16k = output_wav.replace(".wav","_16k.wav")
    AudioSegment.from_file(output_wav).set_frame_rate(16000).set_channels(1).export(wav_16k, format="wav")
    os.replace(wav_16k, output_wav)
    return output_wav


def generate_tts(script, output_wav):
    """Try Kokoro first, fallback to Groq."""
    if KOKORO_ONNX.exists() and KOKORO_VOICES.exists():
        try:
            print("→ Using Kokoro TTS")
            return tts_kokoro(script, output_wav)
        except Exception as e:
            print(f"Kokoro failed: {e}, trying Groq TTS")
    print("→ Using Groq Orpheus TTS")
    return tts_groq(script, output_wav)


def run_sadtalker(image_path, audio_path, output_dir):
    """Run SadTalker for facial animation + lipsync."""
    if not SADTALKER_DIR.exists():
        raise RuntimeError("SadTalker not found at " + str(SADTALKER_DIR))

    cmd = [
        "python", str(SADTALKER_DIR / "inference.py"),
        "--driven_audio", audio_path,
        "--source_image", image_path,
        "--result_dir", output_dir,
        "--still",
        "--preprocess", "crop",
        "--size", "256",
    ]
    print("→ Running SadTalker...")
    r = subprocess.run(cmd, cwd=str(SADTALKER_DIR), capture_output=True, text=True, timeout=3600)
    if r.returncode != 0:
        print("SadTalker stderr:", r.stderr[-2000:])
        raise RuntimeError("SadTalker failed: " + r.stderr[-500:])

    # Find output video
    mp4s = list(Path(output_dir).glob("**/*.mp4"))
    if not mp4s:
        raise RuntimeError("SadTalker produced no output video")
    return str(sorted(mp4s, key=lambda x: x.stat().st_mtime)[-1])


def add_subtitles(video_path, script, output_path):
    srt_path = str(Path(video_path).with_suffix(".srt"))
    probe = subprocess.run(
        ["ffprobe","-v","quiet","-print_format","json","-show_format",video_path],
        capture_output=True, text=True)
    try: total_dur = float(json.loads(probe.stdout)["format"]["duration"])
    except: total_dur = max(5.0, len(script.split())*0.4)

    words  = script.split()
    chunks = [words[i:i+7] for i in range(0,len(words),7)]
    cdur   = total_dur / max(len(chunks),1)

    def fmt(t):
        h,m = int(t//3600),int((t%3600)//60)
        s,ms = int(t%60),int((t%1)*1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    with open(srt_path,"w",encoding="utf-8") as f:
        for i,chunk in enumerate(chunks):
            f.write(f"{i+1}\n{fmt(i*cdur)} --> {fmt((i+1)*cdur)}\n{' '.join(chunk)}\n\n")

    style = "FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=2"
    cmd = ["ffmpeg","-i",video_path,"-vf",f"subtitles={srt_path}:force_style='{style}'",
           "-c:a","copy",output_path,"-y","-loglevel","error"]
    r = subprocess.run(cmd)
    if Path(srt_path).exists(): os.remove(srt_path)
    if r.returncode != 0 or not Path(output_path).exists():
        shutil.copy(video_path, output_path)
    return output_path


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "groq": bool(os.environ.get("GROQ_API_KEY")),
        "kokoro": KOKORO_ONNX.exists() and KOKORO_VOICES.exists(),
        "sadtalker": SADTALKER_DIR.exists(),
    })


@app.route("/api/generate-script", methods=["POST"])
def api_generate_script():
    if not os.environ.get("GROQ_API_KEY","").strip():
        return jsonify({"error": "GROQ_API_KEY not set"}), 400
    prompt   = request.form.get("prompt","")
    pdf_text = ""
    if "pdf" in request.files:
        pdf_file = request.files["pdf"]
        tmp = str(UPLOAD_DIR / f"{uuid.uuid4()}.pdf")
        pdf_file.save(tmp)
        try: pdf_text = extract_pdf_text(tmp)
        finally: os.remove(tmp)
    try:
        script = generate_script(prompt, pdf_text)
        return jsonify({"script": script, "pdf_preview": pdf_text[:500]})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/generate-video", methods=["POST"])
def api_generate_video():
    if "image" not in request.files:
        return jsonify({"error": "image required"}), 400
    if "audio" not in request.files:
        return jsonify({"error": "audio required"}), 400
    script = request.form.get("script","").strip()
    if not script:
        return jsonify({"error": "script required"}), 400

    sid  = request.form.get("job_id") or str(uuid.uuid4())
    sdir = UPLOAD_DIR / sid
    sdir.mkdir(exist_ok=True)

    progress_store[sid] = {"step": 1, "message": "Preparing files...", "percent": 5}

    try:
        img_file = request.files["image"]
        img_ext  = Path(img_file.filename).suffix or ".jpg"
        img_path = str(sdir / f"avatar{img_ext}")
        img_file.save(img_path)

        aud_file = request.files["audio"]
        aud_path = str(sdir / f"voice_ref{Path(aud_file.filename).suffix or '.mp3'}")
        aud_file.save(aud_path)

        # Step 1: TTS
        progress_store[sid] = {"step": 1, "message": "Generating speech from script...", "percent": 15}
        print("→ Step 1: Generating TTS speech...")
        tts_wav = str(sdir / "speech.wav")
        generate_tts(script, tts_wav)

        # Step 2: SadTalker
        progress_store[sid] = {"step": 2, "message": "Animating avatar (this takes 5-15 min on CPU)...", "percent": 30}
        print("→ Step 2: Animating avatar with SadTalker...")
        safe_img = str(SADTALKER_DIR / f"input_{sid}.jpg")
        safe_wav = str(SADTALKER_DIR / f"input_{sid}.wav")
        safe_out = str(SADTALKER_DIR / f"output_{sid}")
        os.makedirs(safe_out, exist_ok=True)

        from PIL import Image
        Image.open(img_path).convert("RGB").save(safe_img)
        shutil.copy(tts_wav, safe_wav)

        try:
            raw_mp4 = run_sadtalker(safe_img, safe_wav, safe_out)
        finally:
            if Path(safe_img).exists(): os.remove(safe_img)
            if Path(safe_wav).exists(): os.remove(safe_wav)

        # Step 3: Subtitles
        progress_store[sid] = {"step": 3, "message": "Adding subtitles...", "percent": 90}
        print("→ Step 3: Adding subtitles...")
        final_mp4 = str(OUTPUT_DIR / f"{sid}.mp4")
        add_subtitles(raw_mp4, script, final_mp4)

        progress_store[sid] = {"step": 4, "message": "Done!", "percent": 100}
        return jsonify({"video_id": sid, "video_url": f"/api/video/{sid}", "message": "Video generated!"})

    except Exception as e:
        import traceback
        return jsonify({"error": str(e), "trace": traceback.format_exc()}), 500
    finally:
        shutil.rmtree(sdir, ignore_errors=True)


@app.route("/api/video/<video_id>", methods=["GET"])
def serve_video(video_id):
    video_id   = Path(video_id).name
    video_path = OUTPUT_DIR / f"{video_id}.mp4"
    if not video_path.exists():
        alts = list(OUTPUT_DIR.glob(f"{video_id}*"))
        if alts: video_path = alts[0]
        else: return jsonify({"error": "Video not found"}), 404

    file_size    = video_path.stat().st_size
    range_header = request.headers.get("Range")

    if not range_header:
        resp = send_file(str(video_path), mimetype="video/mp4", conditional=True)
        resp.headers["Accept-Ranges"]  = "bytes"
        resp.headers["Content-Length"] = str(file_size)
        return resp

    byte_start, byte_end = 0, file_size-1
    m = range_header.replace("bytes=","").split("-")
    if m[0]: byte_start = int(m[0])
    if len(m)>1 and m[1]: byte_end = int(m[1])
    byte_end = min(byte_end, file_size-1)
    length   = byte_end - byte_start + 1

    def gen():
        with open(video_path,"rb") as f:
            f.seek(byte_start); rem = length
            while rem > 0:
                data = f.read(min(262144,rem))
                if not data: break
                rem -= len(data); yield data

    resp = Response(gen(), status=206, mimetype="video/mp4", direct_passthrough=True)
    resp.headers["Content-Range"]  = f"bytes {byte_start}-{byte_end}/{file_size}"
    resp.headers["Accept-Ranges"]  = "bytes"
    resp.headers["Content-Length"] = str(length)
    resp.headers["Cache-Control"]  = "no-cache"
    return resp


@app.route("/api/job/create", methods=["POST"])
def create_job():
    sid = str(uuid.uuid4())
    progress_store[sid] = {"step": 0, "message": "Queued...", "percent": 2}
    return jsonify({"job_id": sid})


@app.route("/api/progress/<job_id>", methods=["GET"])
def get_progress(job_id):
    job_id = Path(job_id).name
    p = progress_store.get(job_id, {"step": 0, "message": "Not found", "percent": 0})
    return jsonify(p)


@app.route("/api/videos", methods=["GET"])
def list_videos():
    videos = [{"id":f.stem,"name":f.name,
               "size_mb":round(f.stat().st_size/1_048_576,2),
               "created":f.stat().st_mtime}
              for f in sorted(OUTPUT_DIR.glob("*.mp4"), key=lambda x: x.stat().st_mtime, reverse=True)]
    return jsonify({"videos": videos})


if __name__ == "__main__":
    port = int(os.environ.get("PORT",5000))
    print(f"SadTalker: {'✓' if SADTALKER_DIR.exists() else '✗'}")
    print(f"Kokoro:    {'✓' if KOKORO_ONNX.exists() else '✗'}")
    app.run(debug=True, host="0.0.0.0", port=port)
