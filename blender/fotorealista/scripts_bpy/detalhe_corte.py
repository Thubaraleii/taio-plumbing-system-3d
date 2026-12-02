"""Detalhe dos contatos 1-3 (dique x dique): so os diques inferidos, vistos de cima e inclinados.
  blender --background ../bloco_piloto5.blend --python detalhe_corte.py"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent.parent
sc = bpy.context.scene
pts = [c for c in json.loads((OUT / "texturas" / "contatos_ti.json").read_text(encoding="utf-8")) if c["id"] <= 3]
aneis = [bpy.data.objects[f"contato_verificar_{c['id']}"] for c in pts]
centro = sum((a.location for a in aneis), Vector()) / len(aneis)

mostrar = ("dique_inferido_alto",)
for o in sc.objects:
    if o.type != "MESH":
        continue
    baixo_cortado = o.name.startswith("dique_inferido_baixo") and o.name.endswith("_cortado")
    o.hide_render = not (o.name.startswith(mostrar) or baixo_cortado or o in aneis)
for o in aneis:
    o.scale = (1.5, 1.5, 0.6)

alvo = bpy.data.objects["alvo"]; alvo.location = centro
co = sc.camera; co.data.lens = 120
az, el, dist = math.radians(-60), math.radians(62), 36000
co.location = centro + Vector((dist * math.cos(el) * math.cos(az), dist * math.cos(el) * math.sin(az), dist * math.sin(el)))
sc.render.resolution_x, sc.render.resolution_y = 1500, 1100
sc.render.filepath = str(OUT / "previews" / "piloto5_5_detalhe_corte.png")
bpy.ops.render.render(write_still=True)
