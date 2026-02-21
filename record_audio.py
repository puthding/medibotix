import sys
import time
from pathlib import Path

import sounddevice as sd
import numpy as np
import scipy.io.wavfile as wav

# -----------------------
# GUI integration flags
# -----------------------
GUI_MODE = "--gui" in sys.argv

# Optional args:
#   --seconds 10   (auto-stop after 10s in GUI mode)
def get_arg_int(name: str, default: int) -> int:
    if name in sys.argv:
        try:
            i = sys.argv.index(name)
            return int(sys.argv[i + 1])
        except Exception:
            return default
    return default

GUI_SECONDS = get_arg_int("--seconds", 15)  # change default if you want

# -----------------------
# Audio config
# -----------------------
SAMPLE_RATE = 16000  # Whisper likes 16kHz
CHANNELS = 1

BASE_DIR = Path(__file__).parent
OUTPUT_FILE = BASE_DIR / "recording.wav"


def main():
    if not GUI_MODE:
        print("Press Enter to START recording")
        input()

    print("Recording...")
    if GUI_MODE:
        print(f"(GUI MODE) Auto-stop after {GUI_SECONDS}s")
    else:
        print("Press Enter to STOP")

    recording = []

    def callback(indata, frames, time_info, status):
        if status:
            print(status)
        recording.append(indata.copy())

    # Start stream
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS, callback=callback):
        if GUI_MODE:
            # Record for a fixed duration so GUI can "toggle" without needing keyboard input
            t0 = time.time()
            while (time.time() - t0) < GUI_SECONDS:
                time.sleep(0.05)
        else:
            input()

    if not recording:
        print("No audio captured.")
        return

    audio = np.concatenate(recording, axis=0)

    # Ensure correct dtype for wav.write (int16 recommended)
    audio = np.clip(audio, -1.0, 1.0)
    audio_int16 = (audio * 32767).astype(np.int16)

    wav.write(str(OUTPUT_FILE), SAMPLE_RATE, audio_int16)
    print(f"Saved {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
