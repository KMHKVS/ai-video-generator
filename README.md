# AvatarAI – AI Video Generator

Generate AI videos with a **talking avatar** synced to your audio, with AI-written scripts powered by **Groq (LLaMA 3.3)**.

---

## Features

| Feature | Details |
|---|---|
| 🖼 Avatar Image | Upload any portrait photo – it becomes your talking avatar |
| 🎙 Voice Audio | Upload your audio – lips sync to it automatically |
| 📄 PDF Script Source | Upload a PDF and Groq AI extracts + rewrites it as a script |
| 🤖 AI Script Generation | Groq LLaMA 3.3 generates natural, spoken-word scripts |
| 👄 Lip Sync | Wav2Lip (if installed) or built-in OpenCV phoneme animation |
| 📝 Subtitles | Auto-generated captions burned into the video |
| ⬇ Download | Download the final MP4 video |

---

## Prerequisites

- **Python 3.9+**
- **Node.js 18+**
- **ffmpeg** (required for video processing)
- **Groq API key** — free at [console.groq.com](https://console.groq.com)

### Install ffmpeg

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html and add to PATH
```

---

## Quick Start

### 1. Clone / Extract the project
```bash
cd ai-video-generator
```

### 2. Run setup (one-time)
```bash
bash setup.sh
```
This will:
- Ask for your Groq API key
- Install Python dependencies in a virtual environment
- Install Node/React dependencies

### 3. Start the application
```bash
bash start.sh
```

Open **http://localhost:3000** in your browser.

---

## Manual Setup (if scripts don't work)

### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Set your API key
export GROQ_API_KEY=your_key_here  # Windows: set GROQ_API_KEY=your_key_here

python app.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## Optional: Wav2Lip (High-Quality Lipsync)

For production-quality lip sync, install Wav2Lip:

```bash
# From the project root
git clone https://github.com/Rudrabha/Wav2Lip.git
cd Wav2Lip
pip install -r requirements.txt

# Download the pretrained model
mkdir -p checkpoints
# Download wav2lip_gan.pth from:
# https://iiitaphyd-my.sharepoint.com/personal/radrabha_m_research_iiit_ac_in/_layouts/15/onedrive.aspx?id=%2Fpersonal%2Fradrabha%5Fm%5Fresearch%5Fiiit%5Fac%5Fin%2FDocuments%2FWav2Lip%5FResults%2FModels%2Fwav2lip%5Fgan%2Epth&parent=%2Fpersonal%2Fradrabha%5Fm%5Fresearch%5Fiiit%5Fac%5Fin%2FDocuments%2FWav2Lip%5FResults%2FModels
# Place the .pth file in Wav2Lip/checkpoints/
```

When Wav2Lip is installed, the app automatically uses it for best quality.

---

## Project Structure

```
ai-video-generator/
├── backend/
│   ├── app.py              # Flask API server
│   ├── lipsync_engine.py   # Lipsync logic (Wav2Lip / OpenCV)
│   ├── requirements.txt    # Python dependencies
│   └── .env.example        # Environment variable template
├── frontend/
│   ├── src/
│   │   ├── App.jsx         # Main React application
│   │   └── App.css         # Styling
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── setup.sh                # One-time setup script
├── start.sh                # Start both servers
└── README.md
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Check server + Groq config |
| POST | `/api/generate-script` | Generate script via Groq |
| POST | `/api/generate-video` | Generate lipsync video |
| GET | `/api/video/<id>` | Stream/download video |
| GET | `/api/videos` | List all generated videos |

### `/api/generate-script` (POST multipart/form-data)
| Field | Type | Required |
|---|---|---|
| `prompt` | text | No |
| `pdf` | file | No |

### `/api/generate-video` (POST multipart/form-data)
| Field | Type | Required |
|---|---|---|
| `image` | file (jpg/png) | **Yes** |
| `audio` | file (mp3/wav) | **Yes** |
| `script` | text | **Yes** |

---

## Tips for Best Results

- **Image**: Use a clear, front-facing portrait. Good lighting, neutral background.
- **Audio**: Clear speech, minimal background noise. WAV or MP3, 16kHz+ sample rate.
- **Script**: Keep under 90 seconds. Groq generates natural speech-ready text.
- **PDF**: Works best with text-heavy documents (articles, reports, presentations).

---

## Tech Stack

- **AI Script**: Groq Cloud · LLaMA 3.3 70B Versatile
- **Lipsync**: Wav2Lip (optional) / OpenCV phoneme animation (built-in)
- **Backend**: Python · Flask · PyPDF2 · librosa · pydub
- **Frontend**: React 18 · Vite · custom CSS
- **Video**: ffmpeg

---

## License

MIT License — free to use and modify.

---

## Windows Instructions

### Setup
```bat
setup.bat
```

### Start
```bat
start.bat
```

### Manual (if bat scripts don't work)
```bat
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

:: Set your API key (one time)
set GROQ_API_KEY=your_key_here

python app.py
```

Open a **second terminal** for the frontend:
```bat
cd frontend
npm install
npm run dev
```

Then open http://localhost:3000
