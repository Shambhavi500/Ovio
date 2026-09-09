"""
Diagnostic utility to check DaVinci Resolve scripting environment and IPC connectivity.
"""
import sys
import os

print(f"Python Version: {sys.version}")

lib_path = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
script_api = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
modules_path = os.path.join(script_api, "Modules")

os.environ["RESOLVE_SCRIPT_LIB"] = lib_path
os.environ["RESOLVE_SCRIPT_API"] = script_api
if modules_path not in sys.path:
    sys.path.append(modules_path)

try:
    import DaVinciResolveScript as bmd
    print("DaVinciResolveScript imported successfully:", bmd)

    resolve = bmd.scriptapp("Resolve")
    print("Resolve Scriptapp:", resolve)

    if resolve:
        print("Product Name:", resolve.GetProductName())
        print("Version:", resolve.GetVersionString())
        pm = resolve.GetProjectManager()
        if pm:
            proj = pm.GetCurrentProject()
            print("Current Project:", proj.GetName() if proj else "None")
    else:
        print("Notice: External IPC not connected directly. Use OVIO Worker inside DaVinci Resolve.")

except Exception as e:
    print(f"Diagnostic error: {e}")
