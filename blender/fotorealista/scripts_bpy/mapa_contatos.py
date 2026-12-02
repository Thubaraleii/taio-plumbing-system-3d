"""Painel dos 6 contatos Alto-Ti x Baixo-Ti com os poligonos da camada ORIGINAL (venv)."""
import json
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

OUT = Path(__file__).resolve().parent.parent
B = OUT.parents[2] / "2_Banco_de_Dados" / "dados_base"
g = gpd.read_file(B / "litologia_atualizado3011.shp").to_crs("EPSG:31982")
t = g["tipo"].astype(str).str.strip().str.replace("−", "-", regex=False)
g["ti"] = ["alto" if v.endswith("+") else "baixo" for v in t]       # o dique sem sinal e Baixo-Ti (autor)
g["geometry"] = g.geometry.force_2d()
pts = json.loads((OUT / "texturas" / "contatos_ti.json").read_text(encoding="utf-8"))

fig, eixos = plt.subplots(2, 3, figsize=(15, 10.6))
for ax, c in zip(eixos.ravel(), pts):
    for ti, cor in (("baixo", "#1e68c8"), ("alto", "#ec6c14")):
        g[g.ti == ti].plot(ax=ax, facecolor=cor, edgecolor="black", linewidth=0.6, alpha=0.85)
    r = 600
    ax.set_xlim(c["e"] - r, c["e"] + r); ax.set_ylim(c["n"] - r, c["n"] + r); ax.set_aspect("equal")
    ax.add_patch(plt.Circle((c["e"], c["n"]), 150, fill=False, color="#d9007a", lw=2))
    ax.set_title(f"{c['id']}. {c['alto']} × {c['baixo']}\nE {c['e']}  N {c['n']}", fontsize=10)
    ax.plot([c["e"] - r + 80, c["e"] - r + 380], [c["n"] - r + 80] * 2, "k", lw=3)
    ax.text(c["e"] - r + 230, c["n"] - r + 120, "300 m", ha="center", fontsize=8)
    ax.set_xticks([]); ax.set_yticks([])
fig.legend(handles=[Patch(color="#ec6c14", label="Alto-Ti"), Patch(color="#1e68c8", label="Baixo-Ti")], loc="lower center", ncol=2)
fig.suptitle("Contatos de mapa entre Alto-Ti e Baixo-Ti: relação de corte a verificar (camada litologia_atualizado3011)")
fig.tight_layout(rect=(0, 0.035, 1, 0.97))
fig.savefig(OUT / "previews" / "contatos_alto_baixo_mapa.png", dpi=110)
