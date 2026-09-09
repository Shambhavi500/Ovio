"""
OVIO DaVinci Worker Installer.
Copies / symlinks resolve_worker.py into DaVinci Resolve's Utility scripts folder:
- %APPDATA%/Blackmagic Design/DaVinci Resolve/Support/Fusion/Scripts/Utility/ovio_worker.py
- %PROGRAMDATA%/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility/ovio_worker.py
"""
import os
import sys
import shutil
from pathlib import Path

WORKER_SRC = Path(__file__).parent / "resolve_worker.py"

def get_target_dirs():
    dirs = []
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            dirs.append(Path(appdata) / "Blackmagic Design" / "DaVinci Resolve" / "Support" / "Fusion" / "Scripts" / "Utility")
        programdata = os.environ.get("PROGRAMDATA")
        if programdata:
            dirs.append(Path(programdata) / "Blackmagic Design" / "DaVinci Resolve" / "Fusion" / "Scripts" / "Utility")
    elif sys.platform == "darwin":
        home = Path.home()
        dirs.append(home / "Library" / "Application Support" / "Blackmagic Design" / "DaVinci Resolve" / "Fusion" / "Scripts" / "Utility")
    else:  # Linux
        home = Path.home()
        dirs.append(home / ".local" / "share" / "DaVinciResolve" / "Fusion" / "Scripts" / "Utility")
    return dirs

def install():
    if not WORKER_SRC.exists():
        print(f"Error: Source worker script not found at {WORKER_SRC}")
        return False

    success = False
    for target_dir in get_target_dirs():
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            target_file = target_dir / "ovio_worker.py"
            shutil.copy2(WORKER_SRC, target_file)
            print(f"[Worker Installer] Installed worker script to: {target_file}")
            success = True
        except Exception as e:
            print(f"[Worker Installer] Failed to install to {target_dir}: {e}")

    return success

if __name__ == "__main__":
    if install():
        print("[Worker Installer] Installation completed successfully.")
        print("[Worker Installer] In DaVinci Resolve, run via: Workspace > Scripts > Utility > ovio_worker")
    else:
        print("[Worker Installer] Failed to install worker script.")
