print('bmd type:', type(bmd))
print('dir(bmd):', dir(bmd))
try:
    print('bmd.scriptapp:', bmd.scriptapp('Resolve'))
except Exception as e:
    print('error:', e)
