import sys
import subprocess
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
import traceback
import datetime

def show_error(title, msg):
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(title, msg)

def main():
    try:
        if getattr(sys, "frozen", False):
            exe_dir = Path(sys.executable).resolve().parent   # ...\lasso\dist
        else:
            exe_dir = Path(__file__).resolve().parent         # ...\lasso

        base_dir = exe_dir.parent if exe_dir.name.lower() == "dist" else exe_dir

        log_path = base_dir / "launcher_log.txt"
        def log(line):
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"[{ts}] {line}\n")

        venv_pythonw = base_dir / ".venv" / "Scripts" / "pythonw.exe"
        app_py = base_dir / "lasso_app.py"

        log(f"EXE_DIR={exe_dir}")
        log(f"BASE_DIR={base_dir}")
        log(f"VENV_PYTHONW={venv_pythonw}")
        log(f"APP_PY={app_py}")

        if not venv_pythonw.exists():
            show_error("Missing venv", f"Can't find:\n{venv_pythonw}\n\nSee launcher_log.txt in:\n{base_dir}")
            log("ERROR: missing venv_pythonw")
            return

        if not app_py.exists():
            show_error("Missing app file", f"Can't find:\n{app_py}\n\nSee launcher_log.txt in:\n{base_dir}")
            log("ERROR: missing lasso_app.py")
            return

        # Launch app and capture stderr into a file so it can't fail silently
        err_file = base_dir / "app_stderr.txt"
        out_file = base_dir / "app_stdout.txt"
        log(f"Launching app, stdout->{out_file}, stderr->{err_file}")

        with open(out_file, "a", encoding="utf-8") as out, open(err_file, "a", encoding="utf-8") as err:
            subprocess.Popen(
                [str(venv_pythonw), str(app_py)],
                cwd=str(base_dir),
                stdout=out,
                stderr=err
            )

        log("Launch command executed successfully.")

    except Exception as e:
        tb = traceback.format_exc()
        show_error("Launcher crashed", f"{e}\n\n{tb}")
        # last resort: try write to temp
        try:
            tmp = Path.home() / "launcher_crash.txt"
            tmp.write_text(tb, encoding="utf-8")
        except Exception:
            pass

if __name__ == "__main__":
    main()
