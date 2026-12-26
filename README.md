# MediBotix – Lasso Local AI Voice System

A Windows desktop app that records a doctor–patient conversation, transcribes it, and summarizes it with AI. All processing runs on the user's own machine, so audio and text are not sent to an external cloud service.

This project is a prototype built for a competition.

> [!WARNING]
> This is not a medical device. Do not use its output for diagnosis or treatment without review by a qualified medical professional. In this project's own sample, the AI reported the wrong location for the patient's pain. See [Sample output](#sample-output).

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Sample output](#sample-output)
- [Project structure](#project-structure)
- [Customization](#customization)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [Future work](#future-work)

## Features

- **In-app recording:** Press once to start, and press again to stop and save. The volume level is normalized automatically.
- **Speech to text:** The spoken language is detected automatically. The sample in this repository is in Thai.
- **Structured summary:** The summary has six sections: Summary, Key Points, Action Items, Open Questions, Tone / Intent, and Risks / Red Flags.
- **One-click processing:** Run All transcribes and then summarizes.
- **Status and log:** A status light and a log panel show the progress of each step.

## How it works

```mermaid
flowchart LR
    MIC[Microphone] -->|sounddevice| APP[lasso_app.py]
    APP --> WAV[(recording.wav)]
    WAV --> T[transcribe_audio.py<br/>faster-whisper]
    T --> TXT[(transcript.txt)]
    TXT --> S[summarize_transcript.py<br/>Ollama + Llama 3]
    S --> SUM[(summary.txt)]
```

1. **Record:** `lasso_app.py` captures mono audio from the microphone at 16,000 Hz, normalizes the volume, and saves it as `recording.wav` (16-bit PCM).
2. **Transcribe:** `transcribe_audio.py` loads the Whisper `small` model on an NVIDIA GPU and saves the text to `transcript.txt`.
3. **Summarize:** `summarize_transcript.py` sends the transcript and a prompt to the `llama3` model through `ollama run`, then saves the result to `summary.txt`. The prompt tells the model to analyze only what is in the transcript and not to invent names.

The app runs the transcription and summary scripts as separate processes. The steps pass data through files, so each one can be run or tested on its own.

## Tech stack

| Purpose | Technology | Version used in development |
| --- | --- | --- |
| Language | Python | 3.11.9 |
| User interface | Tkinter | Included with Python |
| Audio recording | sounddevice, NumPy | 0.5.5, 2.4.2 |
| Speech to text | faster-whisper, CTranslate2 | 1.2.1, 4.7.1 |
| Summarization | Ollama with the `llama3` model | Not recorded |
| `.exe` packaging | PyInstaller | 6.19.0 |

SciPy 1.17.0 is used only by `record_audio.py`, the command-line recorder.

## Requirements

- 64-bit Windows and a microphone
- [Python 3.11](https://www.python.org/downloads/)
- [Ollama](https://ollama.com/download)
- An NVIDIA GPU with CUDA 12 (cuBLAS) and cuDNN 9, or [CPU mode](#running-without-an-nvidia-gpu) if you don't have one
- An internet connection for installation and the first model download

## Installation

Run these commands in PowerShell.

**1. Clone the repository**

```powershell
git clone --depth 1 https://github.com/puthding/medibotix.git
cd medibotix
```

**2. Recreate the virtual environment**

The `.venv` folder in this repository is tied to the Python location on the development machine, so it does not work on other computers. Delete it and create a new one. Keep the name `.venv`, because the app looks for Python in that folder.

```powershell
Remove-Item -Recurse -Force .venv
py -3.11 -m venv .venv
```

**3. Install the libraries**

```powershell
.\.venv\Scripts\python.exe -m pip install faster-whisper==1.2.1 ctranslate2==4.7.1 sounddevice==0.5.5 numpy==2.4.2 scipy==1.17.0
```

**4. Download the summarization model**

```powershell
ollama pull llama3
```

The Whisper model downloads automatically the first time you transcribe.

## Usage

### Start the app

Double-click `LassoLauncher.vbs` to open the app without a console window. To see error messages, run it from PowerShell instead:

```powershell
.\.venv\Scripts\python.exe lasso_app.py
```

### Use the app

1. Make sure Ollama is running.
2. Click **🎙 Record** to start recording. The status light turns red.
3. Click **⏹ Stop** to stop and save the file.
4. Click **⚡ Run All (T→S)** to transcribe and summarize, or click **📝 Transcribe** and **🧠 Summarize** separately.
5. Read the result in the log panel, or open `transcript.txt` and `summary.txt`.

| Status light | Meaning |
| --- | --- |
| Green | Idle and ready |
| Red | Recording |
| Orange | Transcribing or summarizing |

Each new recording, transcript, and summary overwrites the previous file. Copy any results you want to keep.

### Use the command line

```powershell
.\.venv\Scripts\python.exe record_audio.py
.\.venv\Scripts\python.exe transcribe_audio.py
.\.venv\Scripts\python.exe summarize_transcript.py
```

`record_audio.py` starts and stops when you press Enter. To record for a fixed time, use `record_audio.py --gui --seconds 10`.

## Sample output

The sample files in this repository come from a Thai recording about 17 seconds long.

**Transcript, translated into English (the original Thai is in `transcript.txt`)**

```text
Okay, what brings you in today?
You have abdominal pain, right?
Where does it hurt?
It hurts in the epigastric area.
Okay.
How old are you?
I am 50 years old.
Okay.
```

**Excerpt from the summary (`summary.txt`)**

```text
Key Points
* Patient presents with abdominal pain
* Pain is located in the lower abdomen (lipoo)
* Patient is 50 years old
```

**What this sample shows**

- The system captured the main facts: the patient has abdominal pain and is 50 years old.
- The Thai transcript contains spelling errors, including in the words for "patient" and "epigastric area".
- **The summary gives the wrong pain location.** The epigastric area is in the upper abdomen, but the AI reported the lower abdomen. An error like this affects clinical assessment, so always check the summary against the original audio or conversation.

## Project structure

```text
medibotix/
├── lasso_app.py               # Main app: UI, recording, and running the other scripts
├── transcribe_audio.py        # Speech to text: recording.wav → transcript.txt
├── summarize_transcript.py    # Summary: transcript.txt → summary.txt
├── record_audio.py            # Command-line recorder (not used by the main app)
├── LassoLauncher.vbs          # Opens the app without a console window (recommended)
├── launcher.py                # Source code of the .exe launcher
├── LassoLauncher.spec         # PyInstaller configuration for the .exe
├── dist/LassoLauncher.exe     # Prebuilt launcher
├── build/                     # PyInstaller build files
├── recording.wav              # Sample recording
├── transcript.txt             # Sample transcript
├── summary.txt                # Sample summary
├── launcher_log.txt           # Launcher log
├── app_stdout.txt             # App output when started from the .exe launcher
├── app_stderr.txt             # App errors when started from the .exe launcher
└── .venv/                     # Virtual environment from the development machine
```

`LassoLauncher.exe` only opens the app. It does not contain the libraries or models, so it needs `lasso_app.py` and `.venv` in the project folder.

To rebuild the `.exe`:

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.19.0
.\.venv\Scripts\python.exe -m PyInstaller LassoLauncher.spec
```

## Customization

### Running without an NVIDIA GPU

Change the model settings in `transcribe_audio.py` as shown below. Transcription is slower than on a GPU.

```python
model = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8"
)
```

### Other settings

| Setting | File | What to change |
| --- | --- | --- |
| Speech-to-text model size | `transcribe_audio.py` | Replace `"small"` with another size, such as `"medium"` or `"large-v3"` |
| Always transcribe as Thai | `transcribe_audio.py` | Add `language="th"` to `model.transcribe(...)` |
| Summarization model | `summarize_transcript.py` | The `MODEL` variable |
| Summary format or language | `summarize_transcript.py` | The `prompt` variable |

## Troubleshooting

| Problem | Cause and solution |
| --- | --- |
| `venv missing` or `Missing venv` appears | The project folder has no `.venv`. Follow installation steps 2 and 3. |
| `LassoLauncher.exe` runs but no window opens | Check `app_stderr.txt`. If it contains `Can't find a usable init.tcl`, you have an older `lasso_app.py`. Update that file, or use `LassoLauncher.vbs`. |
| Transcription fails with a CUDA, cuBLAS, or cuDNN error | Check that CUDA 12 and cuDNN 9 are installed, or switch to CPU mode. |
| Summarization reports a missing file or `[WinError 2]` | Ollama is not installed, or Windows cannot find the `ollama` command. Install Ollama and restart the app. |
| `OLLAMA ERROR` appears | Make sure Ollama is running and that you have run `ollama pull llama3`. |

## Known limitations

- **Summarize uses the latest existing transcript.** If you make a new recording and click Summarize without transcribing it first, the app summarizes the old `transcript.txt`, which may belong to a previous patient. Use Run All instead. It stops if transcription fails.
- **Buttons are not locked during processing.** Clicking again may cause several jobs to write to the same files at once.
- **The Transcribe, Summarize, and Run All buttons can stay disabled.** If the microphone fails to open, they remain disabled until a recording succeeds or the app is restarted.
- **Speakers are not identified.** The transcript does not show whether the doctor or the patient is speaking.
- **Accuracy has not been measured.** There is no test set for Thai transcription or medical summarization.
- **Data is not encrypted.** Audio and text are stored as ordinary files in the project folder. Do not use real patient data, and do not commit these files to a repository.

## Future work

- Lock the buttons during processing, and prevent an old transcript from being summarized after a new recording
- Save each session's results separately instead of overwriting them
- Test models with better support for Thai and medical terms, and measure their accuracy
- Identify the doctor and the patient as separate speakers
- Add `requirements.txt` and `.gitignore`, and remove `.venv`, `build`, and log files from the repository

## Authors

- [xXxMrDEDOxXx](https://github.com/xXxMrDEDOxXx)
- [puthding](https://github.com/puthding)
