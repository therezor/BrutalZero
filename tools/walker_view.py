"""What you see from inside your walker: the pack's own cockpit, drawn larger and lower.

As it is, the instruments reach up to the middle of a 320x170 screen, and a soldier nearer than 230 units is hidden
behind them. Here they fill only the lowest fifth, dot for dot at the board's size.
"""
import io
from PIL import Image
from model_sprites import png

W, H, LEFT, UP, ROWS = 344, 269, 12, 10, 186      # the whole picture; how much of it is off the screen to the left and on top; what is kept
# The engine shows a weapon's picture 0.7083 x 0.85 as large: this takes it back
TEXTURES = "".join(f'Sprite WLKV{f}0, {W}, {ROWS} {{ XScale 0.70833 YScale 0.85 Offset {47 + LEFT}, {27 + UP} Patch WLKVP{f}, 0, 0 }}\n' for f in "ABCD")

def pictures(read):
    for f in "ABCD":
        img = Image.open(io.BytesIO(read(f"sprites/vehicles/weapons/mekh{f.lower()}0.png"))).convert("RGBA")
        solid = img.getchannel("A").resize((W, H), Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0)
        img = img.convert("RGBa").resize((W, H), Image.LANCZOS).convert("RGBA"); img.putalpha(solid)
        yield "wlkvp" + f.lower(), png(img.crop((0, 0, W, ROWS)), 0, 0)
