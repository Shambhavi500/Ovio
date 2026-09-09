import sys
print("sys.path:", sys.path)
print("globals:", list(globals().keys()))
for k in ["resolve", "fusion", "fu", "bmd", "app", "comp"]:
    print(f"{k} in globals: {k in globals()}")
