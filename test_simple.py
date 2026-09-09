import sys, os
print("Imported sys, os")
lib_path = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
script_api = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
modules_path = os.path.join(script_api, "Modules")
os.environ["RESOLVE_SCRIPT_LIB"] = lib_path
os.environ["RESOLVE_SCRIPT_API"] = script_api
sys.path.append(modules_path)
print("Before import DaVinciResolveScript")
try:
    import DaVinciResolveScript as bmd
    print("Imported DaVinciResolveScript successfully:", bmd)
except Exception as e:
    print("Import error:", e)
