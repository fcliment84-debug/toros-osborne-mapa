#!/usr/bin/env python3
"""Genera el og-image.png (1200x630) usando PIL.
Composición: fondo oscuro + silueta del toro + título + subtítulo + URL.
"""
from PIL import Image, ImageDraw, ImageFont
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BULL_PNG = ROOT / "site" / "icons" / "bull.png"
OUT = ROOT / "site" / "og-image.png"

W, H = 1200, 630
BG = (15, 15, 16)
ACCENT = (217, 37, 23)
TEXT = (242, 242, 243)
DIM = (156, 156, 163)

def find_font(names, size):
    candidates = [
        f"/System/Library/Fonts/{n}.ttc" for n in names
    ] + [
        f"/System/Library/Fonts/{n}.ttf" for n in names
    ] + [
        f"/Library/Fonts/{n}.ttf" for n in names
    ] + [
        f"/System/Library/Fonts/Supplemental/{n}.ttf" for n in names
    ]
    for c in candidates:
        try:
            return ImageFont.truetype(c, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()

font_title = find_font(["HelveticaNeue", "Helvetica", "SFNSDisplay-Bold", "Arial Bold"], 96)
font_sub   = find_font(["HelveticaNeue", "Helvetica", "Arial"], 36)
font_url   = find_font(["Menlo", "Courier New", "Helvetica"], 26)

img = Image.new("RGB", (W, H), BG)
draw = ImageDraw.Draw(img)

# Banda decorativa superior (línea roja sutil)
draw.rectangle([0, 0, W, 6], fill=ACCENT)

# Toro silueta (a la derecha)
bull = Image.open(BULL_PNG).convert("RGBA")
bull_h = 460
ratio = bull_h / bull.height
bull = bull.resize((int(bull.width * ratio), bull_h), Image.LANCZOS)
# Forzar el toro a color blanco/gris claro para contraste
bw = Image.new("RGBA", bull.size, (255, 255, 255, 0))
for x in range(bull.width):
    for y in range(bull.height):
        r,g,b,a = bull.getpixel((x,y))
        if a > 30:
            bw.putpixel((x,y), (240, 240, 243, a))
img.paste(bw, (W - bull.width - 60, (H - bull_h)//2 - 10), bw)

# Banda lateral roja semitransparente al borde derecho
overlay = Image.new("RGBA", (W, H), (0,0,0,0))
od = ImageDraw.Draw(overlay)
od.rectangle([W - 8, 0, W, H], fill=(*ACCENT, 220))
img.paste(overlay, (0, 0), overlay)

# Título
title = "Toros de Osborne"
draw.text((70, 170), title, font=font_title, fill=TEXT)

# Subtítulo principal
sub_main = "92 en pie · 14 desaparecidos · 39 BIC"
draw.text((72, 290), sub_main, font=font_sub, fill=ACCENT)

# Subtítulo secundario
sub_meta = "Mapa interactivo · ubicaciones · historia"
draw.text((72, 340), sub_meta, font=font_sub, fill=DIM)

# URL al pie
draw.text((72, H - 60), "toros-osborne-mapa.vercel.app", font=font_url, fill=DIM)

# Línea inferior
draw.rectangle([0, H - 4, W, H], fill=ACCENT)

img.save(OUT, "PNG", optimize=True)
print(f"✔ og-image: {OUT} ({OUT.stat().st_size//1024} KB)")
