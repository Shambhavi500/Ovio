"""
OVIO Unified Diagnostics Runner.
Runs DaVinci Resolve IPC check and Partner/Cloud connectivity checks.
"""
import sys
import subprocess
from pathlib import Path

scripts_dir = Path(__file__).resolve().parent
diag_dir = scripts_dir / "diagnostics"

def run_script(script_path: Path):
    print("=" * 60)
    print(f"RUNNING: {script_path.name}")
    print("=" * 60)
    res = subprocess.run([sys.executable, str(script_path)])
    return res.returncode

if __name__ == "__main__":
    ret_ipc = run_script(diag_dir / "check_resolve_ipc.py")
    ret_cloud = run_script(diag_dir / "check_partner_and_gcp.py")
    
    print("\n" + "=" * 60)
    print("DIAGNOSTICS SUMMARY")
    print("=" * 60)
    print(f"  Resolve IPC Check: {'PASS' if ret_ipc == 0 else 'NOTICE'}")
    print(f"  Partner & GCP Check: {'PASS' if ret_cloud == 0 else 'FAIL'}")
    print("=" * 60)
    sys.exit(ret_cloud)
