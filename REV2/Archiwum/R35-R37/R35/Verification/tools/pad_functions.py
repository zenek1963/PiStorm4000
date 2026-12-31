"""Match the KiCad pad function before and after a native schematic update."""

def has_function(pad, expected):
    return pad.GetPinFunction() in (expected, f"{expected}_{pad.GetNumber()}")
