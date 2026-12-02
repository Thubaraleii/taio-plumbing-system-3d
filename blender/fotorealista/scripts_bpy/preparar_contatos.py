"""Contatos de mapa entre Alto-Ti e Baixo-Ti (rodar com o python do venv).
Saidas: texturas/contatos_ti.json (aneis do piloto 5) e contatos_alto_baixo.csv (alvos de campo).
Se o CSV ja existir, a coluna quem_corta_quem preenchida a mao e preservada."""
import csv
import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point

RAIZ = Path(__file__).resolve().parent.parent
BASE = RAIZ.parents[2] / "2_Banco_de_Dados" / "dados_base"

g = gpd.read_file(BASE / "litologia_processada.shp").to_crs("EPSG:31982")
g = g[g["tipo"] == "intrusiva"].reset_index(drop=True)
g["geometry"] = g.geometry.force_2d().make_valid()
sem_sinal = Point(585557, 7006515)          # dique sem sinal na camada original, Baixo-Ti por indicacao do autor
pts = []
for _, a in g[g.classe.str.endswith("+")].iterrows():
    for _, b in g[g.classe.str.endswith("-")].iterrows():
        d = a.geometry.distance(b.geometry)
        if d <= 100:
            r = max(d, 1) + 5
            p = a.geometry.buffer(r).intersection(b.geometry.buffer(r)).representative_point()
            obs = "o dique Baixo-Ti deste par estava sem sinal na camada original" if (b.corpo == "Dique" and b.geometry.distance(sem_sinal) < 50) else ""
            pts.append(dict(alto=f"{a.corpo} Alto-Ti", baixo=f"{b.corpo} Baixo-Ti", e=round(p.x), n=round(p.y), obs=obs))
pts.sort(key=lambda c: -c["n"])
ll = gpd.GeoSeries([Point(c["e"], c["n"]) for c in pts], crs="EPSG:31982").to_crs("EPSG:4674")
for k, (c, q) in enumerate(zip(pts, ll), 1):
    c.update(id=k, lat=round(q.y, 6), lon=round(q.x, 6))
(RAIZ / "texturas" / "contatos_ti.json").write_text(json.dumps(pts, ensure_ascii=False), encoding="utf-8")

saida = RAIZ / "contatos_alto_baixo.csv"
anotado = {}
if saida.exists():
    with saida.open(encoding="utf-8-sig", newline="") as f:
        anotado = {(l["E_31982"], l["N_31982"]): l["quem_corta_quem"] for l in csv.DictReader(f, delimiter=";")}
with saida.open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow("ponto;corpo_alto;corpo_baixo;E_31982;N_31982;lat_sirgas;lon_sirgas;quem_corta_quem;observacao".split(";"))
    for c in pts:
        w.writerow([c["id"], c["alto"], c["baixo"], c["e"], c["n"], c["lat"], c["lon"], anotado.get((str(c["e"]), str(c["n"])), ""), c["obs"]])
print(f"{len(pts)} contatos")
