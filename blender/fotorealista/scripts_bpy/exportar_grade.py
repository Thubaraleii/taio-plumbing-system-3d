"""Grade das bases das camadas (contato_z) e do relevo, usada pela face de corte da versao web.
  blender.exe --background ../bloco_piloto6.blend --python exportar_grade.py   -> web/grade.json"""
import json
from pathlib import Path

import bpy

AQUI = Path(__file__).resolve().parent
exec(compile((AQUI / "montar_piloto3.py").read_text(encoding="utf-8").rsplit("\nmain()", 1)[0], "montar_piloto3.py", "exec"))

G = 192
vs = bpy.data.objects["topografia_mapeada"].data.vertices
n = int(round(len(vs) ** 0.5))
assert n * n == len(vs)
x0, x1, y0, y1 = vs[0].co.x, vs[n - 1].co.x, vs[0].co.y, vs[n * (n - 1)].co.y


def relevo(x, y):
    fx = (x - x0) / (x1 - x0) * (n - 1); fy = (y - y0) / (y1 - y0) * (n - 1)
    i, j = min(int(fy), n - 2), min(int(fx), n - 2); ty, tx = fy - i, fx - j
    z = lambda a, b: vs[a * n + b].co.z
    return (z(i, j) * (1 - tx) + z(i, j + 1) * tx) * (1 - ty) + (z(i + 1, j) * (1 - tx) + z(i + 1, j + 1) * tx) * ty


xs = [x0 + (x1 - x0) * j / (G - 1) for j in range(G)]
ys = [y0 + (y1 - y0) * i / (G - 1) for i in range(G)]
saida = dict(g=G, lim=[x0, x1, y0, y1], fundos=FUNDOS,
             contatos=[[round(contato_z(k, x, y)) for y in ys for x in xs] for k in range(len(FUNDOS) - 1)],
             relevo=[round(relevo(x, y)) for y in ys for x in xs])
(AQUI.parent / "web" / "grade.json").write_text(json.dumps(saida, separators=(",", ":")), encoding="utf-8")
print("grade ok", n, "->", G, "relevo", min(saida["relevo"]), max(saida["relevo"]))
