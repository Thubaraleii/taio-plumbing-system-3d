"""PILOTO 4 (dado): cobertura do topo a partir da NOSSA litologia_processada (sedimentares nas cores das camadas do bloco,
com sombreamento do relevo), intrusivas em laranja (Alto-Ti) e azul (Baixo-Ti) e pontos das amostras de geoquimica.
Tambem exporta os corpos em planta com a classe. Rodar com o venv."""
import json
from pathlib import Path
import geopandas as gpd
import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy.spatial import Delaunay
from shapely.geometry import box

RAIZ = Path(__file__).resolve().parents[3]
MESHES = RAIZ / "exports" / "meshes"
TEX = Path(__file__).resolve().parents[1] / "texturas"
N, W = 500, 3000
v = []
with open(MESHES / "topografia.obj") as f:
    for ln in f:
        if ln.startswith("v "):
            v.append(tuple(map(float, ln.split()[1:4])))
g = np.array(v).reshape(N, N, 3)
x0, x1, y0, y1 = g[0, 0, 0], g[0, -1, 0], g[0, 0, 1], g[-1, 0, 1]
lito = gpd.read_file(RAIZ.parent / "2_Banco_de_Dados" / "dados_base" / "litologia_processada.shp").to_crs(31982)
amostras = json.loads((TEX / "amostras.json").read_text())
pts_am = shapely.points([a["x"] for a in amostras], [a["y"] for a in amostras])
SED = {"Depósito quaternário": (226, 218, 184), "Teresina": (166, 170, 142), "Serra Alta": (122, 120, 118),
       "Irati": (86, 78, 70), "Palermo": (180, 158, 110), "Rio Bonito": (212, 188, 144)}
INT = {("Soleira", "Alto"): (236, 108, 20), ("Finger", "Alto"): (255, 158, 62), ("Dique", "Alto"): (236, 108, 20),
       ("Soleira", "Baixo"): (30, 104, 200), ("Finger", "Baixo"): (86, 160, 235), ("Dique", "Baixo"): (30, 104, 200)}


def px(xy):
    a = np.asarray(xy)[:, :2]
    return list(zip((a[:, 0] - x0) / (x1 - x0) * (W - 1), (y1 - a[:, 1]) / (y1 - y0) * (W - 1)))


def partes(geom):
    return [q for q in getattr(geom, "geoms", [geom]) if q.geom_type == "Polygon"]


intr = lito[lito.tipo == "intrusiva"].reset_index(drop=True)
_com = set()                       # cada amostra marca so o poligono MAIS PROXIMO (ate 100 m)
for q in pts_am:
    dist = intr.geometry.distance(q)
    if dist.min() <= 100:
        _com.add(int(dist.idxmin()))
intr["analisado"] = [k in _com for k in range(len(intr))]


def pintar(base, com_sedimentar):
    im = base.copy(); d = ImageDraw.Draw(im)
    mascara = Image.new("L", im.size, 0); dm = ImageDraw.Draw(mascara)
    if com_sedimentar:
        for r in lito[lito.tipo == "sedimentar"].itertuples():
            for p in partes(r.geometry):
                camada = Image.new("L", im.size, 0); dc = ImageDraw.Draw(camada)
                dc.polygon(px(p.exterior.coords), fill=255)
                for h in p.interiors:
                    dc.polygon(px(h.coords), fill=0)
                im.paste(SED[r.formacao], (0, 0), camada)
                d.line(px(p.exterior.coords), fill=(52, 44, 34), width=2)
    for r in intr.itertuples():
        cor = INT[(r.corpo, r.ti)]
        for p in partes(r.geometry):
            pts = px(p.exterior.coords)
            d.polygon(pts, fill=cor); dm.polygon(pts, fill=255)
            # mesmo contorno para todos: um traco branco largo cobria os diques finos; a amostra fica marcada pelo ponto
            d.line(pts + [pts[0]], fill=(35, 25, 15), width=2); dm.line(pts + [pts[0]], fill=255, width=5)
    return im, mascara


def sombrear(im, forca):
    z = g[..., 2]; dy, dx = np.gradient(z, (y1 - y0) / (N - 1), (x1 - x0) / (N - 1))
    k = 4.0
    nz = 1 / np.sqrt(1 + (k * dx) ** 2 + (k * dy) ** 2)
    luz = np.array([-0.55, 0.55, 0.63])
    s = (-k * dx * luz[0] - k * dy * luz[1] + luz[2]) * nz
    s = Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)[::-1]).resize(im.size, Image.BICUBIC)
    fator = 1 + forca * (np.asarray(s, float) / 255 - 0.63)
    return Image.fromarray(np.clip(np.asarray(im, float) * fator[..., None], 0, 255).astype(np.uint8))


def marcar_amostras(im, mascara):
    d = ImageDraw.Draw(im); dm = ImageDraw.Draw(mascara)
    for a, (u, vv) in zip(amostras, px([(a["x"], a["y"]) for a in amostras])):
        cor = (236, 108, 20) if a["ti"] == "Alto" else (30, 104, 200)
        d.ellipse([u - 15, vv - 15, u + 15, vv + 15], fill=(255, 255, 255), outline=(10, 10, 10), width=3)
        d.ellipse([u - 7, vv - 7, u + 7, vv + 7], fill=cor)
        dm.ellipse([u - 16, vv - 16, u + 16, vv + 16], fill=255)


geo, mascara = pintar(Image.new("RGB", (W, W), SED["Teresina"]), True)
geo = sombrear(geo, 0.85); marcar_amostras(geo, mascara); geo.save(TEX / "cobertura_geologia.png")
sat = Image.open(MESHES / "topografia_textura.png").convert("RGB").resize((W, W), Image.LANCZOS)
# topografia_textura.png ja esta na orientacao UV (norte em cima)
sat, _ = pintar(sat, False); marcar_amostras(sat, mascara.copy()); sat.save(TEX / "cobertura_satelite.png")
mascara.save(TEX / "cobertura_mascara.png")

janela = box(x0 + 150, y0 + 150, x1 - 150, y1 - 150)


def contorno(p, passo):
    pts = []
    for anel in [p.exterior, *p.interiors]:
        n = max(int(anel.length // passo), 8)
        pts += [anel.interpolate(s).coords[0][:2] for s in np.linspace(0, anel.length, n, endpoint=False)]
    return np.array(pts)


soleiras, diques = [], []
for r in intr.itertuples():
    for p in partes(r.geometry.intersection(janela)):
        if p.area < 2000:
            continue
        if r.corpo != "Dique":
            borda = contorno(p, 130.0)
            xs, ys = np.meshgrid(np.arange(p.bounds[0], p.bounds[2], 190.0), np.arange(p.bounds[1], p.bounds[3], 190.0))
            dentro = np.column_stack([xs.ravel(), ys.ravel()])
            dentro = dentro[shapely.contains_xy(p, dentro[:, 0], dentro[:, 1])]
            if len(dentro):
                dentro = dentro[shapely.distance(p.boundary, shapely.points(dentro)) > 80]
            pts = np.vstack([borda, dentro]) if len(dentro) else borda
            tri = Delaunay(pts).simplices; c = pts[tri].mean(1); tri = tri[shapely.contains_xy(p, c[:, 0], c[:, 1])]
            dist = np.clip(shapely.distance(p.boundary, shapely.points(pts)) / 650.0, 0, 1)
            soleiras.append(dict(ti=r.ti, corpo=r.corpo, analisado=r.analisado, area=p.area, cx=p.centroid.x, cy=p.centroid.y,
                                 v=np.column_stack([pts, dist]).round(2).tolist(), t=tri.tolist()))
        else:
            pts = contorno(p, 60.0); m = pts.mean(0); _, _, vt = np.linalg.svd(pts - m, full_matrices=False)
            t = (pts - m) @ vt[0]; comp = float(t.max() - t.min())
            if comp < 400:
                continue
            lim = np.linspace(t.min(), t.max() + 1e-6, max(int(comp // 320), 2) + 1)
            linha = [pts[(t >= a) & (t < b)].mean(0) for a, b in zip(lim[:-1], lim[1:]) if ((t >= a) & (t < b)).any()]
            linha = [pts[t.argmin()]] + linha + [pts[t.argmax()]]
            diques.append(dict(ti=r.ti, analisado=r.analisado, comp=comp, cx=float(m[0]), cy=float(m[1]), linha=np.round(linha, 1).tolist()))
soleiras.sort(key=lambda s: -s["area"]); diques.sort(key=lambda s: -s["comp"])
(TEX / "corpos_planta4.json").write_text(json.dumps(dict(soleiras=soleiras, diques=diques)), encoding="utf-8")
for ti in ("Alto", "Baixo"):
    print(ti, "soleiras/fingers", sum(s["ti"] == ti for s in soleiras), "| diques", sum(s["ti"] == ti for s in diques))
print("poligonos com amostra", int(intr.analisado.sum()), "de", len(intr), "| amostras no mapa", len(amostras))

# ---- camadas separadas para a versao web: base sem magma + mascara por grupo (R = Alto-Ti, G = Baixo-Ti) ----
NEUTRO = (188, 184, 174)                      # corpo de um grupo desligado: cinza, sem inventar a unidade que estaria ali
base_geo = Image.new("RGB", (W, W), SED["Teresina"]); d = ImageDraw.Draw(base_geo)
for r in lito[lito.tipo == "sedimentar"].itertuples():
    for p in partes(r.geometry):
        camada = Image.new("L", (W, W), 0); dc = ImageDraw.Draw(camada)
        dc.polygon(px(p.exterior.coords), fill=255)
        for h in p.interiors:
            dc.polygon(px(h.coords), fill=0)
        base_geo.paste(SED[r.formacao], (0, 0), camada)
        d.line(px(p.exterior.coords), fill=(52, 44, 34), width=2)
for r in intr.itertuples():
    for p in partes(r.geometry):
        d.polygon(px(p.exterior.coords), fill=NEUTRO)
sombrear(base_geo, 0.85).save(TEX / "cobertura_base_geologia.png")
Image.open(MESHES / "topografia_textura.png").convert("RGB").resize((W, W), Image.LANCZOS).save(TEX / "cobertura_base_satelite.png")
canais = {ti: Image.new("L", (W, W), 0) for ti in ("Alto", "Baixo")}
for r in intr.itertuples():
    dm = ImageDraw.Draw(canais[r.ti])
    for p in partes(r.geometry):
        pts = px(p.exterior.coords)
        dm.polygon(pts, fill=255); dm.line(pts + [pts[0]], fill=255, width=5)
for a, (u, vv) in zip(amostras, px([(a["x"], a["y"]) for a in amostras])):
    ImageDraw.Draw(canais[a["ti"]]).ellipse([u - 16, vv - 16, u + 16, vv + 16], fill=255)
Image.merge("RGB", (canais["Alto"], canais["Baixo"], Image.new("L", (W, W), 0))).save(TEX / "cobertura_classes.png")
print("camadas separadas ok")
