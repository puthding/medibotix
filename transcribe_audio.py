import sys
from pathlib import Path
from faster_whisper import WhisperModel

# Force UTF-8 output for safety
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE_DIR = Path(__file__).parent
AUDIO_FILE = BASE_DIR / "recording.wav"
OUT_TXT = BASE_DIR / "transcript.txt"

model = WhisperModel(
    "small",
    device="cuda",
    compute_type="float16"
)

def main():
    if not AUDIO_FILE.exists():
        raise FileNotFoundError(f"Audio file not found: {AUDIO_FILE}")

    print("Transcribing... (auto language detect enabled)")

    segments, info = model.transcribe(
        str(AUDIO_FILE),
        beam_size=5
    )

    lines = []
    for seg in segments:
        t = (seg.text or "").strip()
        if t:
            lines.append(t)

    text = "\n".join(lines).strip()

    OUT_TXT.write_text(text, encoding="utf-8")

    # Print REAL preview (Thai/English shows in GUI now)
    preview = text[:300].replace("\n", " ")
    print(f"Saved transcript.txt ({len(text)} chars). Preview:")
    print(preview)

    lang = getattr(info, "language", None)
    prob = getattr(info, "language_probability", None)
    if lang is not None:
        if prob is not None:
            print(f"Detected language: {lang} (prob={prob:.2f})")
        else:
            print(f"Detected language: {lang}")

if __name__ == "__main__":
    main()
