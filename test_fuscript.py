import sys
import os

try:
    import fusionscript as bmd
    print("fusionscript imported successfully:", bmd)
    resolve = bmd.scriptapp("Resolve")
    print("Resolve object from bmd.scriptapp('Resolve'):", resolve)
    fusion = bmd.scriptapp("Fusion")
    print("Fusion object from bmd.scriptapp('Fusion'):", fusion)
    
    if resolve:
        print("Product Name:", resolve.GetProductName())
        print("Version:", resolve.GetVersionString())
        pm = resolve.GetProjectManager()
        print("Project Manager:", pm)
        if pm:
            proj = pm.GetCurrentProject()
            print("Current Project:", proj.GetName() if proj else "None")
except Exception as e:
    import traceback
    traceback.print_exc()
