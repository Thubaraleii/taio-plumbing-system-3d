"""Compoe os renders (fundo transparente) sobre branco e recorta as sobras."""
from pathlib import Path
from PIL import Image
P = Path(__file__).resolve().parents[1] / "previews"
caixa = None
import sys
for nome in (sys.argv[1:] or ["piloto2_completo", "piloto2_sem_hipotese"]):
    im = Image.open(P / f"{nome}.png").convert("RGBA")
    if caixa is None:
        b = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
        caixa = (max(b[0] - 40, 0), max(b[1] - 40, 0), min(b[2] + 40, im.width), min(b[3] + 40, im.height))
        print("objeto", b, "em", im.size)
    f = Image.new("RGBA", im.size, (252, 252, 251, 255)); f.alpha_composite(im)
    f.crop(caixa).convert("RGB").save(P / f"{nome}.png")
