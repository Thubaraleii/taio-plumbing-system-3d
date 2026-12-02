"""Gera as texturas tileaveis do bloco fotorrealista a partir das imagens GERADAS POR IA (ilustrativas, nao sao
fotos de afloramento): carta com 6 recortes + 1 diabasio. Rodar com o python do venv."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

BASE = Path(__file__).resolve().parents[1] / "texturas"
carta = Image.open(BASE / "originais" / "carta_gpt.webp").convert("RGB")
CAIXAS = [(4, 4, 509, 508), (516, 4, 1020, 508), (1028, 4, 1532, 508), (4, 516, 509, 1020), (516, 516, 1020, 1020), (1028, 516, 1532, 1020)]
rec = {i + 1: carta.crop(c) for i, c in enumerate(CAIXAS)}
diab = Image.open(BASE / "originais" / "diabasio_gpt.webp").convert("RGB")


def sem_emenda(a, faixa=0.18):
    """Mistura a imagem com ela mesma deslocada meio periodo: nas bordas vale a versao deslocada (continua)."""
    for eixo in (0, 1):
        n = a.shape[eixo]
        d = np.minimum(np.arange(n), np.arange(n)[::-1]) / (n * faixa)
        p = np.clip(d, 0, 1); p = p * p * (3 - 2 * p)
        p = p.reshape([-1 if k == eixo else 1 for k in range(3)])
        a = a * p + np.roll(a, n // 2, axis=eixo) * (1 - p)
    return a


def recolorir(a, alvo, contraste=1.0):
    """Mantem o desenho (luminancia) e troca a cor media."""
    L = a.mean(2, keepdims=True)
    k = 1 + (L / L.mean() - 1) * contraste
    return np.asarray(alvo, float) * k


def salvar(nome, img, alvo=None, contraste=1.0, desfoque=0.0):
    if desfoque:
        img = img.filter(ImageFilter.GaussianBlur(desfoque))  # remove o xadrez de 2 px da geracao
    a = sem_emenda(np.asarray(img, float))
    if alvo is not None:
        a = recolorir(a, alvo, contraste)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(BASE / f"{nome}.png")


salvar("diabasio_a", diab, desfoque=0.7)
salvar("diabasio_b", rec[1])
salvar("teresina", rec[4], (158, 160, 138), 1.2)
salvar("serra_alta", rec[5], (112, 110, 108), 0.55)
salvar("irati", rec[5], (74, 68, 62), 1.0)
salvar("palermo", rec[4], (176, 156, 112), 1.1)
salvar("rio_bonito", rec[3], (204, 180, 138), 1.0)
salvar("itarare", rec[2], (126, 118, 106), 0.8)
salvar("embasamento", rec[2], (82, 78, 76), 1.1)
print("texturas prontas em", BASE)
