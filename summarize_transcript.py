import os
import sys
import subprocess
from pathlib import Path

# Force UTF-8 output so Thai text doesn't crash on Windows code pages
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# Cosmetic: silence HF symlink warning on Windows (doesn't affect function)
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

TRANSCRIPT_PATH = Path("transcript.txt")
OUT_PATH = Path("summary.txt")

MODEL = "llama3"  # change to your ollama model name if different (e.g. "llama3:8b")

if not TRANSCRIPT_PATH.exists():
    raise SystemExit("transcript.txt not found. Run transcribe_audio.py first.")

transcript = TRANSCRIPT_PATH.read_text(encoding="utf-8", errors="replace").strip()

prompt = f"""
You are a silent analysis assistant. Do NOT roleplay. Do NOT invent names.
Only analyze what is present in the transcript.

OUTPUT FORMAT:
1) Summary (5-8 lines)
2) Key Points (bullets)
3) Action Items (bullets)
4) Open Questions (bullets)
5) Tone / Intent (1-2 lines)
6) Risks / Red Flags (bullets, if any)

TRANSCRIPT:
{transcript}
""".strip()

print("Running local LLM (Ollama)...")

# Run ollama and capture output safely on Windows
result = subprocess.run(
    ["ollama", "run", MODEL],
    input=prompt,
    text=True,
    capture_output=True,
    encoding="utf-8",
    errors="replace"
)

if result.returncode != 0:
    print("\n--- OLLAMA ERROR ---\n")
    print(result.stderr)
    raise SystemExit(result.returncode)

output = (result.stdout or "").strip()

# Save first, so a display problem can never lose the summary
OUT_PATH.write_text(output, encoding="utf-8", errors="replace")

print("\n--- SUMMARY ---\n")
print(output)
print("\n--- END ---\n")

print(f"Saved {OUT_PATH.name}")
