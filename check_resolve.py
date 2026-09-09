import sys
import os

print(f"Python: {sys.version}")

lib_path = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
script_api = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
modules_path = os.path.join(script_api, "Modules")

os.environ["RESOLVE_SCRIPT_LIB"] = lib_path
os.environ["RESOLVE_SCRIPT_API"] = script_api
if modules_path not in sys.path:
    sys.path.append(modules_path)

import DaVinciResolveScript as bmd
print("Module bmd:", bmd)

app_resolve = bmd.scriptapp("Resolve")
print("scriptapp('Resolve'):", app_resolve)

app_fusion = bmd.scriptapp("Fusion")
print("scriptapp('Fusion'):", app_fusion)
