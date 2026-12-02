"""Posicao EM PLANTA dos corpos mapeados para o sistema 3D: malha de cada soleira (com distancia a borda, para
afinar as pontas) e linha central de cada dique. Rodar com o venv depois de preparar_superficie.py."""
import json
from pathlib import Path
import geopandas as gpd
import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy.spatial import Delaunay
from shapely.geometry import box

RAIZ = Path(__file__).resolve().parents[3]
TEX = Path(__file__).resolve().parents[1] / "texturas"
v = []
with open(RAIZ / "exports" / "meshes" / "topografia.obj") as f:
    for ln in f:
        if ln.startswith("v "):
            v.append(tuple(map(float, ln.split()[1:4])))
g = np.array(v)
x0, y0 = g[:, 0].min(), g[:, 1].min(); x1, y1 = g[:, 0].max(), g[:, 1].max()
janela = box(x0 + 150, y0 + 150, x1 - 150, y1 - 150)
lito = gpd.read_file(RAIZ.parent / "2_Banco_de_Dados" / "dados_base" / "litologia_processada.shp").to_crs(31982)


def pecas(nome):
    for geom in lito.loc[lito["formacao"] == nome, "geometry"].explode(index_parts=False):
        r = geom.intersection(janela)
        for p in getattr(r, "geoms", [r]):
            if p.geom_type == "Polygon" and p.area > 2000:
                yield p


def contorno(p, passo):
    pts = []
    for anel in [p.exterior, *p.interiors]:
        n = max(int(anel.length // passo), 8)
        pts += [anel.interpolate(d).coords[0][:2] for d in np.linspace(0, anel.length, n, endpoint=False)]
    return np.array(pts)


soleiras = []
for p in pecas("Soleira"):
    borda = contorno(p, 130.0)
    xs, ys = np.meshgrid(np.arange(p.bounds[0], p.bounds[2], 190.0), np.arange(p.bounds[1], p.bounds[3], 190.0))
    dentro = np.column_stack([xs.ravel(), ys.ravel()])
    dentro = dentro[shapely.contains_xy(p, dentro[:, 0], dentro[:, 1])]
    if len(dentro):
        dentro = dentro[shapely.distance(p.boundary, shapely.points(dentro)) > 80]
    pts = np.vstack([borda, dentro]) if len(dentro) else borda
    tri = Delaunay(pts).simplices
    c = pts[tri].mean(1)
    tri = tri[shapely.contains_xy(p, c[:, 0], c[:, 1])]
    d = np.clip(shapely.distance(p.boundary, shapely.points(pts)) / 650.0, 0, 1)
    soleiras.append(dict(area=p.area, cx=p.centroid.x, cy=p.centroid.y,
                         v=np.column_stack([pts, d]).round(2).tolist(), t=tri.tolist()))
soleiras.sort(key=lambda s: -s["area"])

diques = []
for p in pecas("Dique"):
    pts = contorno(p, 60.0)
    m = pts.mean(0); _, _, vt = np.linalg.svd(pts - m, full_matrices=False)
    t = (pts - m) @ vt[0]
    comp = float(t.max() - t.min())
    if comp < 400:
        continue
    n = max(int(comp // 320), 2)
    lim = np.linspace(t.min(), t.max() + 1e-6, n + 1)
    linha = [pts[(t >= a) & (t < b)].mean(0) for a, b in zip(lim[:-1], lim[1:]) if ((t >= a) & (t < b)).any()]
    linha = [pts[t.argmin()]] + linha + [pts[t.argmax()]]
    diques.append(dict(comp=comp, cx=float(m[0]), cy=float(m[1]), linha=np.round(linha, 1).tolist()))
diques.sort(key=lambda s: -s["comp"])
(TEX / "corpos_planta.json").write_text(json.dumps(dict(soleiras=soleiras, diques=diques)), encoding="utf-8")
print(len(soleiras), "soleiras,", len(diques), "diques >= 400 m")

# mascara dos corpos no relevo (para o raio-x: o que e dado continua visivel sobre o relevo translucido)
im = Image.open(TEX / "superficie_mapeada.png").convert("RGB")
a = np.asarray(im, float)
quente = (a[..., 0] > 150) & (a[..., 0] - a[..., 2] > 85) & (a[..., 0] - a[..., 1] > 40)
borda_clara = (a[..., 0] > 225) & (a[..., 1] > 165) & (a[..., 2] < 160)
Image.fromarray(((quente | borda_clara) * 255).astype(np.uint8)).save(TEX / "superficie_mascara.png")
