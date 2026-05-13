import { useState, useRef } from "react";
import "./App.css";

const API_BASE = "http://localhost:5000/api";

function App() {
  const [step, setStep] = useState(1); // 1=upload, 2=script, 3=generating, 4=result
  const [image, setImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [audio, setAudio] = useState(null);
  const [audioName, setAudioName] = useState("");
  const [pdf, setPdf] = useState(null);
  const [pdfName, setPdfName] = useState("");
  const [prompt, setPrompt] = useState("");
  const [script, setScript] = useState("");
  const [editedScript, setEditedScript] = useState("");
  const [videoUrl, setVideoUrl] = useState("");
  const [videoId, setVideoId] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingMsg, setLoadingMsg] = useState("");
  const [error, setError] = useState("");
  const [pdfText, setPdfText] = useState("");

  const imageRef = useRef();
  const audioRef = useRef();
  const pdfRef = useRef();
  const progressInterval = useRef(null);
  const [progress, setProgress] = useState({step:0, message:"Starting...", percent:0});

  const handleImage = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setImage(file);
    const url = URL.createObjectURL(file);
    setImagePreview(url);
  };

  const handleAudio = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setAudio(file);
    setAudioName(file.name);
  };

  const handlePdf = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setPdf(file);
    setPdfName(file.name);
  };

  const generateScript = async () => {
    if (!image || !audio) {
      setError("Please upload both an image and audio file.");
      return;
    }
    setError("");
    setLoading(true);
    setLoadingMsg("Generating script with Groq AI...");

    try {
      const formData = new FormData();
      formData.append("prompt", prompt || "Create an engaging video script");
      if (pdf) formData.append("pdf", pdf);

      const res = await fetch(`${API_BASE}/generate-script`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();

      if (!res.ok) throw new Error(data.error || "Script generation failed");

      setScript(data.script);
      setEditedScript(data.script);
      setPdfText(data.pdf_text || "");
      setStep(2);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const generateVideo = async () => {
    if (!editedScript.trim()) {
      setError("Script cannot be empty.");
      return;
    }
    setError("");
    setStep(3);
    setLoading(true);
    setProgress({step:0, message:"Preparing...", percent:5});

    const messages = [
      "Preparing your avatar...",
      "Analyzing audio waveforms...",
      "Syncing lips to audio...",
      "Rendering your AI video...",
      "Adding captions...",
      "Finalizing video...",
    ];
    let msgIdx = 0;
    setLoadingMsg(messages[0]);
    const msgInterval = setInterval(() => {
      msgIdx = (msgIdx + 1) % messages.length;
      setLoadingMsg(messages[msgIdx]);
    }, 3000);

    try {
      const formData = new FormData();
      formData.append("image", image);
      formData.append("audio", audio);
      formData.append("script", editedScript);

      const res = await fetch(`${API_BASE}/generate-video`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();

      if (!res.ok) throw new Error(data.error || "Video generation failed");

      setVideoUrl(`${API_BASE}/video/${data.video_id}`);
      setVideoId(data.video_id);
      setStep(4);
    } catch (err) {
      setError(err.message);
      setStep(2);
    } finally {
      clearInterval(msgInterval);
      if (progressInterval.current) clearInterval(progressInterval.current);
      setLoading(false);
    }
  };

  const reset = () => {
    setStep(1);
    setImage(null);
    setImagePreview(null);
    setAudio(null);
    setAudioName("");
    setPdf(null);
    setPdfName("");
    setPrompt("");
    setScript("");
    setEditedScript("");
    setVideoUrl("");
    setVideoId("");
    setError("");
    setPdfText("");
  };

  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <div className="logo">
            <span className="logo-icon">◈</span>
            <span className="logo-text">AvatarAI</span>
          </div>
          <div className="tagline">Powered by Groq · LLaMA 3.3 · Wav2Lip</div>
        </div>
      </header>

      <main className="main">
        {/* Progress Steps */}
        <div className="steps">
          {["Upload", "Script", "Generate", "Result"].map((label, i) => (
            <div key={i} className={`step ${step === i + 1 ? "active" : step > i + 1 ? "done" : ""}`}>
              <div className="step-circle">{step > i + 1 ? "✓" : i + 1}</div>
              <span className="step-label">{label}</span>
            </div>
          ))}
          <div className="step-line"></div>
        </div>

        {error && (
          <div className="error-banner">
            <span>⚠</span> {error}
          </div>
        )}

        {/* STEP 1: Upload */}
        {step === 1 && (
          <div className="card step-card">
            <h2 className="card-title">Upload Your Assets</h2>
            <p className="card-sub">Provide an avatar image, voice audio, and optionally a PDF script source</p>

            <div className="upload-grid">
              {/* Image Upload */}
              <div
                className={`upload-zone ${imagePreview ? "has-file" : ""}`}
                onClick={() => imageRef.current.click()}
              >
                {imagePreview ? (
                  <div className="preview-wrap">
                    <img src={imagePreview} alt="Avatar" className="avatar-preview" />
                    <div className="preview-badge">Avatar Ready ✓</div>
                  </div>
                ) : (
                  <>
                    <div className="upload-icon">🖼</div>
                    <div className="upload-label">Avatar Image</div>
                    <div className="upload-hint">PNG, JPG, WEBP</div>
                  </>
                )}
                <input ref={imageRef} type="file" accept="image/*" onChange={handleImage} hidden />
              </div>

              {/* Audio Upload */}
              <div
                className={`upload-zone ${audio ? "has-file" : ""}`}
                onClick={() => audioRef.current.click()}
              >
                {audio ? (
                  <div className="preview-wrap">
                    <div className="audio-icon-big">🎙</div>
                    <div className="preview-badge">Audio Ready ✓</div>
                    <div className="file-name">{audioName}</div>
                  </div>
                ) : (
                  <>
                    <div className="upload-icon">🎙</div>
                    <div className="upload-label">Voice Audio</div>
                    <div className="upload-hint">MP3, WAV, M4A</div>
                  </>
                )}
                <input ref={audioRef} type="file" accept="audio/*" onChange={handleAudio} hidden />
              </div>

              {/* PDF Upload */}
              <div
                className={`upload-zone pdf-zone ${pdf ? "has-file" : ""}`}
                onClick={() => pdfRef.current.click()}
              >
                {pdf ? (
                  <div className="preview-wrap">
                    <div className="audio-icon-big">📄</div>
                    <div className="preview-badge">PDF Ready ✓</div>
                    <div className="file-name">{pdfName}</div>
                  </div>
                ) : (
                  <>
                    <div className="upload-icon">📄</div>
                    <div className="upload-label">Script PDF</div>
                    <div className="upload-hint">Optional · PDF only</div>
                  </>
                )}
                <input ref={pdfRef} type="file" accept=".pdf" onChange={handlePdf} hidden />
              </div>
            </div>

            <div className="prompt-section">
              <label className="input-label">Script Instructions (optional)</label>
              <textarea
                className="prompt-input"
                placeholder="e.g. 'Create a professional product introduction video' or 'Summarize the document as a 60-second pitch'"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                rows={3}
              />
            </div>

            <button
              className="btn btn-primary"
              onClick={generateScript}
              disabled={loading || !image || !audio}
            >
              {loading ? (
                <span className="btn-loading">
                  <span className="spinner"></span> {loadingMsg}
                </span>
              ) : (
                "Generate Script with Groq →"
              )}
            </button>
          </div>
        )}

        {/* STEP 2: Script Review */}
        {step === 2 && (
          <div className="card step-card">
            <div className="script-header">
              <div>
                <h2 className="card-title">Review & Edit Script</h2>
                <p className="card-sub">Groq AI generated this script. Edit it as needed before generating your video.</p>
              </div>
              <div className="asset-thumbs">
                {imagePreview && <img src={imagePreview} alt="Avatar" className="thumb" />}
                <div className="audio-thumb">🎙</div>
              </div>
            </div>

            {pdfText && (
              <div className="pdf-preview">
                <div className="pdf-preview-label">📄 PDF Source Preview</div>
                <div className="pdf-text">{pdfText}</div>
              </div>
            )}

            <label className="input-label">Generated Script</label>
            <textarea
              className="script-input"
              value={editedScript}
              onChange={(e) => setEditedScript(e.target.value)}
              rows={12}
              placeholder="Your script will appear here..."
            />

            <div className="script-meta">
              <span>~{Math.ceil(editedScript.split(" ").length * 0.4)}s estimated duration</span>
              <span>{editedScript.split(" ").length} words</span>
            </div>

            <div className="btn-row">
              <button className="btn btn-ghost" onClick={() => setStep(1)}>
                ← Back
              </button>
              <button
                className="btn btn-primary"
                onClick={generateVideo}
                disabled={!editedScript.trim()}
              >
                Generate Video →
              </button>
            </div>
          </div>
        )}

        {/* STEP 3: Generating */}
        {step === 3 && (
          <div className="card step-card generating-card">
            <div className="generating-visual">
              <div className="avatar-orb">
                {imagePreview && <img src={imagePreview} alt="Avatar" className="orb-img" />}
                <div className="orb-ring r1"></div>
                <div className="orb-ring r2"></div>
                <div className="orb-ring r3"></div>
              </div>
              <div className="wave-bars">
                {[...Array(12)].map((_, i) => (
                  <div key={i} className="wave-bar" style={{ animationDelay: `${i * 0.1}s` }}></div>
                ))}
              </div>
            </div>
            <h2 className="generating-title">Creating Your AI Video</h2>
            <p className="generating-msg">{progress.message || loadingMsg}</p>
            <div className="progress-steps">
              {["Generating Speech","Animating Avatar","Adding Subtitles"].map((label,i) => (
                <div key={i} className={`progress-step ${progress.step > i+1 ? "done" : progress.step === i+1 ? "active" : ""}`}>
                  <div className="ps-circle">{progress.step > i+1 ? "✓" : i+1}</div>
                  <span>{label}</span>
                </div>
              ))}
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{width: `${progress.percent}%`, transition:"width 1s ease"}}></div>
            </div>
            <p className="progress-percent">{progress.percent}%</p>
          </div>
        )}

        {/* STEP 4: Result */}
        {step === 4 && (
          <div className="card step-card result-card">
            <div className="result-badge">✓ Video Ready</div>
            <h2 className="card-title">Your AI Video</h2>

            <div className="video-wrap">
              <video
                controls
                autoPlay
                className="result-video"
                src={videoUrl}
              >
                Your browser does not support video.
              </video>
            </div>

            <div className="result-actions">
              <button
                className="btn btn-primary"
                onClick={async () => {
                  try {
                    const res = await fetch(`${API_BASE}/video/${videoId}`);
                    if (!res.ok) throw new Error("Download failed");
                    const blob = await res.blob();
                    const url  = URL.createObjectURL(blob);
                    const a    = document.createElement("a");
                    a.href     = url;
                    a.download = `avatar-ai-video-${videoId.slice(0,8)}.mp4`;
                    document.body.appendChild(a);
                    a.click();
                    document.body.removeChild(a);
                    URL.revokeObjectURL(url);
                  } catch(e) {
                    alert("Download error: " + e.message);
                  }
                }}
              >
                ⬇ Download MP4
              </button>
              <button className="btn btn-ghost" onClick={reset}>
                + Create New Video
              </button>
            </div>

            <div className="script-preview">
              <div className="script-preview-label">Script Used</div>
              <div className="script-preview-text">{editedScript}</div>
            </div>
          </div>
        )}
      </main>

      <footer className="footer">
        <span>AvatarAI © 2024 · Groq LLaMA 3.3 · Wav2Lip Lipsync · OpenCV</span>
      </footer>
    </div>
  );
}

export default App;
