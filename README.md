# Notter 🎙️

Audio Transcription Manager with AI-powered speaker diarization and local LLM interaction.

🔗 **Project page:** https://thehomelab.dev/projects/notter

## Features

- 🎵 **Audio Transcription** - GPU-accelerated transcription with OpenAI Whisper
- 👥 **Speaker Diarization** - Automatic speaker identification using advanced audio features
- 🤖 **AI Chat** - Interact with transcriptions using local LLM (Ollama)
- 📝 **Session Management** - Organize and manage multiple transcription sessions
- ✏️ **Editable Content** - Edit summaries, action points, notes, and speaker names
- 📥 **Export** - Download markdown reports with summary and action points
- 🖥️ **Web Interface** - Modern, intuitive web UI
- 🔒 **Local Processing** - All transcription and AI runs on your machine

## Quick Start

### Option 1: System Tray (Recommended - Runs in Background)

**Windows:**
1. Double-click `start-tray.bat` to launch Notter in system tray
2. Look for the 🎙️ microphone icon in your taskbar notification area (bottom-right)
3. Browser opens automatically
4. Right-click icon to:
   - **Open Notter** - Launch web interface
   - **Show Logs** - Open console window with real-time logs
   - **Restart Services** - Restart Flask if needed
   - **Quit** - Stop all services

**Additional Tools:**
- `show-logs.bat` - View real-time Flask logs
- `check-status.bat` - Check if services are running

**Create Desktop Shortcut:**
```powershell
.\create-tray-shortcut.ps1
```

### Option 2: Console Window (Shows Output)

**Windows:**
1. Double-click `start.bat` to launch Notter with console
2. Browser will open automatically at http://localhost:6000
3. Console shows status messages

### Option 3: Command Line

**Windows (PowerShell):**
```powershell
.\start.ps1
```

**Windows (Command Prompt):**
```cmd
start.bat
```

**Cross-platform (Python):**
```bash
python start.py
```

### Installation

1. Make sure you have Python 3.8+ installed
2. Install the required dependencies:

```bash
pip install -r requirements.txt
```

Note: On first run, the Whisper model will be downloaded automatically.

### Usage

Basic usage:
```bash
python transcribe.py <audio_file>
```

Examples:
```bash
# Transcribe a meeting recording
python transcribe.py meeting.mp3

# Use a more accurate model (slower)
python transcribe.py interview.wav --model medium

# Save output to a file in JSON format
python transcribe.py recording.m4a --output transcript.json --format json

# Specify language and save as SRT subtitles
python transcribe.py podcast.mp3 --language en --format srt --output podcast.srt
```

### Command Line Options

| Option | Description |
|--------|-------------|
| `audio_file` | Path to the audio file to transcribe (required) |
| `-m, --model` | Whisper model size: tiny, base, small, medium, large (default: base) |
| `-l, --language` | Language code (e.g., 'en', 'es', 'fr'). Auto-detected if not specified |
| `-o, --output` | Output file path. Prints to stdout if not specified |
| `-f, --format` | Output format: text, json, srt (default: text) |

### Model Selection Guide

| Model | Speed | Accuracy | Memory |
|-------|-------|----------|--------|
| tiny | Fastest | Basic | ~1 GB |
| base | Fast | Good | ~1 GB |
| small | Medium | Better | ~2 GB |
| medium | Slow | Great | ~5 GB |
| large | Slowest | Best | ~10 GB |

### Output Formats

**Text Format (default)**
```
[Speaker 1] (00:00:00.000):
  Hello, welcome to the meeting.

[Speaker 2] (00:00:05.230):
  Thank you for having me.
```

**JSON Format**
```json
[
  {
    "start": 0.0,
    "end": 4.5,
    "speaker": "Speaker 1",
    "text": "Hello, welcome to the meeting."
  },
  {
    "start": 5.23,
    "end": 8.1,
    "speaker": "Speaker 2",
    "text": "Thank you for having me."
  }
]
```

**SRT Format**
```
1
00:00:00,000 --> 00:00:04,500
[Speaker 1] Hello, welcome to the meeting.

2
00:00:05,230 --> 00:00:08,100
[Speaker 2] Thank you for having me.
```

### How Speaker Detection Works

The tool uses a multi-layered approach for speaker diarization:

1. **Audio Feature Extraction**: Extracts multiple types of features proven effective for speaker recognition:
   - **MFCCs (Mel-frequency cepstral coefficients)**: Capture vocal tract characteristics
   - **Delta MFCCs**: First-order derivatives capturing temporal dynamics of speech
   - **Delta-delta MFCCs**: Second-order derivatives for acceleration patterns
   - **Spectral centroid**: Center of mass of the spectrum (voice "brightness")
   - **Spectral bandwidth**: Spread of the spectrum around centroid

2. **Feature Normalization**: Applies cepstral mean normalization (CMN) to reduce channel effects and improve speaker discrimination across different recording conditions.

3. **Speaker Clustering**: Uses hierarchical agglomerative clustering with cosine distance, which is more effective for speaker embeddings than Euclidean distance. The algorithm automatically determines the optimal number of speakers using silhouette scoring.

4. **Fallback Detection**: If audio analysis isn't possible, falls back to pause-based detection with a 0.5-second threshold (suitable for natural conversations).

This approach is significantly more accurate than simple pause detection as it analyzes actual voice characteristics including pitch, tone, timbre, and speech dynamics to distinguish speakers, even when they speak in quick succession.

### Requirements

- Python 3.8+
- FFmpeg (for audio file processing)
- Sufficient RAM for the chosen model

### Installing FFmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update && sudo apt install ffmpeg
```

**Windows:**
Download from https://ffmpeg.org/download.html and add to PATH.

## How it works

Notter is built as a simple, local pipeline so you can get transcriptions and AI-driven summaries without sending data to the cloud.

1. Upload or drop an audio file (or call via CLI)
   - The web UI or the `/api/upload` endpoint accepts audio (mp3, wav, m4a, flac, webm).
   - Files are saved to the `uploads/` folder and a session is created in `sessions/`.

2. Transcription & diarization
   - The `AudioTranscriber` (backed by Whisper) processes the file, producing time-stamped segments and speaker labels.
   - Speaker diarization uses audio features (MFCCs, deltas, spectral features) and clustering to split speakers reliably.

3. AI summarization & analysis
   - After transcription, `generate_summary` calls a local LLM (Ollama) to produce a human-friendly summary, action points, and suggested notes.
   - These are saved into the session JSON and shown in the UI for editing.

4. Interactive review & edit
   - The web UI lets you rename speakers, correct text, update summaries, and add notes.
   - You can also chat with the session via `/api/session/<id>/chat` to ask the local LLM questions about the transcript.

5. Export & reports
   - Export formats include plain text, JSON, and SRT subtitles from the CLI (`python transcribe.py file --format srt`) or via UI downloads.
   - Full markdown reports with summary and action items are available in the repository (`report*.md`) and can be generated per session.

6. Run options & utilities
   - Recommended: run the **system tray** (Windows) with `start-tray.bat` (adds a tray icon and runs the web UI in the background).
   - Console mode: `start.bat` or `python start.py` to run a foreground server (browser opens at the address shown in the console—typically `http://localhost:6000`).
   - Quick CLI transcriptions: `python transcribe.py <audio_file> [--model medium] [--format srt|json]`.
   - Useful scripts: `show-logs.bat`/`show_logs.py`, `check-status.bat`/`check_status.py` to inspect service health.

7. Privacy & performance
   - Everything runs locally—no cloud uploads required. If you have a GPU, Notter will use it for faster transcription.
   - Dependencies: Python 3.8+, FFmpeg (for audio I/O), and the Whisper model files (downloaded automatically on first run).