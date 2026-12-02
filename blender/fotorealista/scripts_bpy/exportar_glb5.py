"""Exporta a geometria do piloto 3 para a versao web (so geometria; os materiais sao refeitos no navegador).
  blender.exe --background bloco_piloto3.blend --python exportar_glb.py"""
from pathlib import Path
import bpy
from mathutils import Vector, noise

OUT = Path(__file__).resolve().parents[1] / "web"
for o in list(bpy.data.objects):
    if o.type == "CURVE":
        o.data.bevel_resolution = 1
    if o.type not in ("MESH", "CURVE"):
        bpy.data.objects.remove(o)
    else:
        o.hide_render = False
        o.hide_set(False)
bpy.ops.object.select_all(action="DESELECT")
curvas = [o for o in bpy.data.objects if o.type == "CURVE"]
for o in curvas:
    o.select_set(True)
if curvas:
    bpy.context.view_layer.objects.active = curvas[0]
    bpy.ops.object.convert(target="MESH")

HIP = {"alto": [(0.78, 0.17, 0.006), (1.0, 0.36, 0.015), (1.0, 0.66, 0.14)],
       "baixo": [(0.006, 0.055, 0.30), (0.022, 0.20, 0.72), (0.22, 0.55, 1.0)]}
for nome_h, ti, alvo_tri in (("sistema_hipotese_alto", "alto", 70000), ("sistema_hipotese_baixo", "baixo", 60000),
                             ("sistema_hipotese_baixo_cortado", "baixo", 60000)):
    trio = HIP[ti]
    h = bpy.data.objects[nome_h]
    n_tri = sum(len(p.vertices) - 2 for p in h.data.polygons)
    d = h.modifiers.new("reduzir", "DECIMATE"); d.ratio = min(1.0, alvo_tri / n_tri)
    bpy.ops.object.select_all(action="DESELECT"); h.select_set(True); bpy.context.view_layer.objects.active = h
    for m in list(h.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    cores = [Vector(c) for c in trio]
    att = h.data.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(h.data.vertices):
        t = noise.fractal(Vector((v.co.x / 1500, v.co.y / 2000, v.co.z / 800)), 1.0, 2.0, 4) * 0.55 + 0.5
        t = min(max(t, 0.0), 1.0)
        c = cores[0].lerp(cores[1], min(t * 2, 1)) if t < 0.5 else cores[1].lerp(cores[2], (t - 0.5) * 2)
        att.data[i].color = (c.x, c.y, c.z, 1.0)
    h.data.color_attributes.active_color = att
    print("hipotese", ti, n_tri, "->", sum(len(p.vertices) - 2 for p in h.data.polygons))
bpy.ops.export_scene.gltf(filepath=str(OUT / "bloco5.glb"), export_format="GLB", export_apply=True, export_materials="PLACEHOLDER",
                          export_cameras=False, export_lights=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                          export_active_vertex_color_when_no_material=True)
