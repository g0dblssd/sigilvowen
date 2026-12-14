"""Set VRAM compression (and normal-map handling) on the baked character textures.

Run after `godot --headless --path . --import` has created the .import files, then import again.
"""
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
for path in glob.glob(os.path.join(HERE, "..", "..", "assets", "models", "sigilwoven", "textures", "*.jpg.import")):
    with open(path) as f:
        text = f.read()
    values = {"compress/mode": "2", "mipmaps/generate": "true", "compress/normal_map": "1" if "_normal." in path else "2",
              "detect_3d/compress_to": "0"}
    for key, value in values.items():
        text = re.sub(rf"^{re.escape(key)}=.*$", f"{key}={value}", text, flags=re.M)
    with open(path, "w") as f:
        f.write(text)
