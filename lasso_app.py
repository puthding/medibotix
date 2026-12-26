import os
import threading
import subprocess

# LassoLauncher.exe (PyInstaller) leaks these variables to this process. They point
# at its temp folder (_MEIxxxx), which is deleted once the launcher exits, so Tk
# can't start. Must run before tkinter is imported.
for _var in ("TCL_LIBRARY", "TK_LIBRARY"):
    if "_MEI" in os.environ.get(_var, ""):
        del os.environ[_var]

import tkinter as tk
from tkinter import scrolledtext, messagebox

import numpy as np
import sounddevice as sd


class LassoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Lasso Local AI Voice System")
        self.root.geometry("1000x650")

        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.venv_python = os.path.join(self.base_dir, ".venv", "Scripts", "python.exe")

        # Keep your old scripts (UNCHANGED)
        self.script_transcribe = "transcribe_audio.py"
        self.script_summarize = "summarize_transcript.py"

        # Recording output that your transcribe expects
        self.recording_path = os.path.join(self.base_dir, "recording.wav")

        # Recording state
        self.is_recording = False
        self.stream = None
        self.audio_chunks = []
        self.sample_rate = 16000   # match your old script / Whisper preference
        self.channels = 1
        self.dtype = "float32"

        # ===== UI =====
        top = tk.Frame(root)
        top.pack(fill="x", padx=10, pady=10)

        self.light = tk.Canvas(top, width=22, height=22, highlightthickness=0)
        self.light.pack(side="left", padx=(0, 8))
        self.light_id = self.light.create_oval(2, 2, 20, 20, fill="green", outline="")

        self.status_var = tk.StringVar(value="Idle")
        tk.Label(top, textvariable=self.status_var, font=("Segoe UI", 12, "bold")).pack(side="left", padx=(0, 20))

        btns = tk.Frame(root)
        btns.pack(fill="x", padx=10, pady=(0, 8))

        self.btn_record = tk.Button(btns, text="🎙 Record (Push to start)", width=26, command=self.toggle_record)
        self.btn_record.pack(side="left", padx=6)

        self.btn_transcribe = tk.Button(btns, text="📝 Transcribe", width=18, command=self.run_transcribe)
        self.btn_transcribe.pack(side="left", padx=6)

        self.btn_summarize = tk.Button(btns, text="🧠 Summarize", width=18, command=self.run_summarize)
        self.btn_summarize.pack(side="left", padx=6)

        self.btn_all = tk.Button(btns, text="⚡ Run All (T→S)", width=18, command=self.run_all)
        self.btn_all.pack(side="left", padx=6)

        self.log = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=120, height=30)
        self.log.pack(fill="both", expand=True, padx=10, pady=10)

        self.log_write("Ready.\n")
        self.log_write("Record is handled INSIDE the app (instant stop + instant save).\n")
        self.log_write("Transcribe/Summarize run your existing scripts via venv.\n\n")

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        if not os.path.exists(self.venv_python):
            self.log_write(f"❌ venv python not found: {self.venv_python}\n")
            messagebox.showwarning(
                "venv missing",
                "Can't find .venv\\Scripts\\python.exe in this folder.\n"
                "Make sure you created the venv inside 'lasso'."
            )

    # ---------- UI helpers ----------
    def set_light(self, color: str, status_text: str):
        self.light.itemconfig(self.light_id, fill=color)
        self.status_var.set(status_text)

    def log_write(self, text: str):
        self.log.insert(tk.END, text)
        self.log.see(tk.END)

    # ---------- WAV save (no scipy needed) ----------
    def write_wav_int16(self, path: str, audio_float: np.ndarray, sr: int):
        import wave
        audio_float = np.asarray(audio_float, dtype=np.float32)
        audio_float = np.clip(audio_float, -1.0, 1.0)
        audio_i16 = (audio_float * 32767.0).astype(np.int16)

        with wave.open(path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # int16
            wf.setframerate(sr)
            wf.writeframes(audio_i16.tobytes())

    # ---------- Recording (TRUE toggle) ----------
    def toggle_record(self):
        if not self.is_recording:
            self.start_record()
        else:
            self.stop_record()

    def start_record(self):
        try:
            self.audio_chunks = []
            self.is_recording = True
            self.set_light("red", "Recording…")
            self.btn_record.config(text="⏹ Stop (Push again)")

            self.btn_transcribe.config(state="disabled")
            self.btn_summarize.config(state="disabled")
            self.btn_all.config(state="disabled")

            self.log_write("\n🔴 Recording started\n")

            def callback(indata, frames, time_info, status):
                if status:
                    # non-fatal warnings
                    pass
                self.audio_chunks.append(indata.copy())

            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=self.dtype,
                callback=callback
            )
            self.stream.start()

        except Exception as e:
            self.is_recording = False
            self.set_light("green", "Idle")
            self.btn_record.config(text="🎙 Record (Push to start)")
            messagebox.showerror("Recording error", str(e))
            self.log_write(f"❌ Recording error: {e}\n")

    def stop_record(self):
        try:
            if self.stream:
                self.stream.stop()
                self.stream.close()
                self.stream = None

            self.is_recording = False
            self.set_light("green", "Idle")
            self.btn_record.config(text="🎙 Record (Push to start)")

            self.btn_transcribe.config(state="normal")
            self.btn_summarize.config(state="normal")
            self.btn_all.config(state="normal")

            self.log_write("🟢 Recording stopped\n")

            if not self.audio_chunks:
                self.log_write("⚠ No audio captured.\n")
                return

            audio = np.concatenate(self.audio_chunks, axis=0).squeeze()

            # light normalization (optional)
            peak = float(np.max(np.abs(audio))) if audio.size else 0.0
            if peak > 0:
                audio = (audio / max(peak, 1e-6)) * 0.95

            self.write_wav_int16(self.recording_path, audio, self.sample_rate)
            self.log_write(f"✅ Saved: recording.wav ({self.sample_rate} Hz)\n")

        except Exception as e:
            self.is_recording = False
            self.set_light("green", "Idle")
            self.btn_record.config(text="🎙 Record (Push to start)")
            messagebox.showerror("Stop error", str(e))
            self.log_write(f"❌ Stop error: {e}\n")

    # ---------- Run scripts (venv) ----------
    def run_script_blocking(self, script_name: str):
        script_path = os.path.join(self.base_dir, script_name)
        if not os.path.exists(script_path):
            raise RuntimeError(f"Missing: {script_name}")

        self.log_write(f"\n▶ Running: {script_name}\n")
        self.log_write(f"   Using: {self.venv_python}\n")

        p = subprocess.Popen(
    [self.venv_python, script_path],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    encoding="utf-8",
    errors="replace",
    cwd=self.base_dir
)

        for line in p.stdout:
            self.log_write(line)
        code = p.wait()
        if code != 0:
            # Raise so Run All stops here instead of summarizing an old transcript
            raise RuntimeError(f"{script_name} failed (exit={code})")
        self.log_write(f"\n✅ Finished {script_name} (exit={code})\n")

    def run_transcribe(self):
        def worker():
            try:
                self.set_light("#f0ad4e", "Working… (Transcribe)")
                self.run_script_blocking(self.script_transcribe)
            except Exception as e:
                self.log_write(f"\n❌ Transcribe error: {e}\n")
            finally:
                self.set_light("green", "Idle")
        threading.Thread(target=worker, daemon=True).start()

    def run_summarize(self):
        def worker():
            try:
                self.set_light("#f0ad4e", "Working… (Summarize)")
                self.run_script_blocking(self.script_summarize)
            except Exception as e:
                self.log_write(f"\n❌ Summarize error: {e}\n")
            finally:
                self.set_light("green", "Idle")
        threading.Thread(target=worker, daemon=True).start()

    def run_all(self):
        def worker():
            try:
                self.set_light("#f0ad4e", "Working… (Run All)")
                self.run_script_blocking(self.script_transcribe)
                self.run_script_blocking(self.script_summarize)
            except Exception as e:
                self.log_write(f"\n❌ Run All error: {e}\n")
            finally:
                self.set_light("green", "Idle")
        threading.Thread(target=worker, daemon=True).start()

    def on_close(self):
        try:
            if self.is_recording:
                self.stop_record()
        finally:
            self.root.destroy()


def main():
    root = tk.Tk()
    LassoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
