import colour

def hex_to_lab(hex):
    lab = colour.XYZ_to_Lab(colour.sRGB_to_XYZ(colour.notation.HEX_to_RGB(hex)))
    return lab

def delta_e(lab1, lab2):
    delta = colour.delta_E(lab1, lab2)
    return delta

