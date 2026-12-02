"""REALIDADE do bloco: pinta no satelite os poligonos de soleira e dique da litologia atualizada (posicao verdadeira) e
exporta, para o corte ESQUEMATICO, a posicao norte-sul e a extensao de cada corpo mapeado. Rodar com o venv."""
import json
from pathlib import Path
import geopandas as gpd
import numpy as np
from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parents[3]
MESHES = RAIZ / "exports" / "meshes"
TEX = Path(__file__).resolve().parents[1] / "texturas"
N = 500
v = []
with open(MESHES / "topografia.obj") as f:
    for ln in f:
        if ln.startswith("v "):
            v.append(tuple(map(float, ln.split()[1:4])))
g = np.array(v).reshape(N, N, 3)
jj, ii = np.meshgrid(np.arange(N) / (N - 1), np.arange(N) / (N - 1))
A = np.column_stack([g[..., 0].ravel(), g[..., 1].ravel(), np.ones(N * N)])
mu = np.linalg.lstsq(A, jj.ravel(), rcond=None)[0]; mv = np.linalg.lstsq(A, ii.ravel(), rcond=None)[0]   # UTM -> UV

lito = gpd.read_file(RAIZ.parent / "2_Banco_de_Dados" / "dados_base" / "litologia_processada.shp").to_crs(31982)
base = Image.open(MESHES / "topografia_textura.png").convert("RGB").resize((3000, 3000), Image.LANCZOS)
W, H = base.size
mascara = Image.new("L", base.size, 0); dm = ImageDraw.Draw(mascara)
bordas = []


def px(xy):
    x, y = np.asarray(xy)[:, 0], np.asarray(xy)[:, 1]
    u = mu[0] * x + mu[1] * y + mu[2]; vv = mv[0] * x + mv[1] * y + mv[2]
    return list(zip(u * (W - 1), (1 - vv) * (H - 1)))


corpos = {}
for nome in ("Soleira", "Dique"):
    lista = []
    for geom in lito.loc[lito["formacao"] == nome, "geometry"].explode(index_parts=False):
        if geom.is_empty or geom.area < 2000:
            continue
        pts = px(geom.exterior.coords)
        dm.polygon(pts, fill=255); bordas.append(pts)
        for furo in geom.interiors:
            dm.polygon(px(furo.coords), fill=0)
        x0, y0, x1, y1 = geom.bounds
        lista.append(dict(y=geom.centroid.y, x=geom.centroid.x, y0=y0, y1=y1, x0=x0, x1=x1, area=geom.area))
    corpos[nome] = sorted(lista, key=lambda c: -c["area"])
    print(nome, len(lista), "corpos")
cor = Image.new("RGB", base.size, (224, 62, 24))
tinta = Image.composite(Image.blend(base, cor, 0.82), base, mascara)
d = ImageDraw.Draw(tinta)
for pts in bordas:
    d.line(pts + [pts[0]], fill=(255, 196, 120), width=4)
tinta.save(TEX / "superficie_mapeada.png")
(TEX / "corpos_mapeados.json").write_text(json.dumps(corpos), encoding="utf-8")
print("u~x", mu.round(8), "v~y", mv.round(8))
