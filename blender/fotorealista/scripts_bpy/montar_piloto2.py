"""PILOTO 2: realidade em cima, esquema embaixo.

  TOPO   (DADO)      relevo real com soleiras e diques MAPEADOS pintados na posicao verdadeira;
  FACE   (ESQUEMA)   face leste macica com as 7 camadas (ordem real, espessuras esquematicas para leitura);
  SISTEMA            corpos em relevo sobre a face. Cada soleira/dique de topo fica na posicao N-S (projetada L-O) de um
                     corpo mapeado. Niveis: mapeado (opaco, grao de diabasio) / inferido / hipotese (liso, translucido).

    python preparar_superficie.py   (venv)   e depois   blender.exe --background --python montar_piloto2.py
"""
import json
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

AQUI = Path(__file__).resolve().parent
exec(compile((AQUI / "montar_preview.py").read_text(encoding="utf-8").rsplit("\nmain()", 1)[0], "montar_preview.py", "exec"))

EX_TOPO = 3.2
FUNDOS = [-380, -1300, -2150, -3100, -4700, -6700, -8800]   # base visual de cada camada (CAMADAS), esquematica
Z_SOL = {"irati": -1720, "rio_bonito": -3880, "itarare": -5750}
Z_RES = -7750
random.seed(11)


def tz(z):
    return (z - 340.0) * EX_TOPO


def ondula(s, k, amp=150.0):
    return amp * (noise.noise(Vector((s / 6500.0, k * 7.3, 0.4))) + 0.35 * noise.noise(Vector((s / 1700.0, k * 3.1, 2.2))))


def limite(k, s):
    """Cota visual da base da camada k na posicao s ao longo da face."""
    if k == len(FUNDOS) - 1:
        return FUNDOS[k]
    return FUNDOS[k] + ondula(s, k, 90 if k == 0 else 190)


def rugosidade_face(s, z, s0, s1):
    """Saliencia da face: bancos horizontais + rugosidade; zera perto das quinas para as faces fecharem."""
    banco = noise.noise(Vector((s / 5200.0, z / 150.0, 1.7)))
    gr = noise.fractal(Vector((s / 700.0, z / 420.0, 5.0)), 1.0, 2.0, 4)
    borda = min(1.0, max(0.0, min(s - s0, s1 - s) / 700.0))
    return (110.0 * banco + 55.0 * gr) * borda


def face(nome, perfil, fixo, eixo, mats, mat_contato):
    """perfil: [(s, z_topo_visual)]; eixo 'x' = face leste (x fixo, s = y); eixo 'y' = face sul (y fixo, s = x)."""
    s0, s1 = perfil[0][0], perfil[-1][0]

    def ponto(s, z, extra=0.0):
        r = rugosidade_face(s, z, s0, s1) + extra
        return (fixo + r, s, z) if eixo == "x" else (s, fixo - r, z)

    nv = 22
    for k, cam in enumerate(CAMADAS):
        verts, faces = [], []
        for s, zt in perfil:
            topo = zt if k == 0 else min(limite(k - 1, s), zt)
            base = min(limite(k, s), topo)
            verts += [ponto(s, topo + (base - topo) * j / nv) for j in range(nv + 1)]
        for i in range(len(perfil) - 1):
            for j in range(nv):
                a, b = i * (nv + 1) + j, (i + 1) * (nv + 1) + j
                faces.append((a, a + 1, b + 1, b))
        novo_obj(f"{nome}_{cam}", verts, faces, mats[cam])
        if k < len(CAMADAS) - 1:     # linha de contato
            cu = bpy.data.curves.new(f"{nome}_contato_{k}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 17; cu.bevel_resolution = 2
            sp = cu.splines.new("POLY"); sp.points.add(len(perfil) - 1)
            for i, (s, zt) in enumerate(perfil):
                sp.points[i].co = (*ponto(s, min(limite(k, s), zt), 10), 1)
            cu.materials.append(mat_contato)
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(cu.name, cu))


def mat_magma_hipotese():
    m = bpy.data.materials.new("hipotese"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links
    co = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 0.75, 1.5)
    L.new(co.outputs["Object"], mp.inputs["Vector"])
    rd = nt.nodes.new("ShaderNodeTexNoise"); rd.inputs["Scale"].default_value = 1 / 1250.0; rd.inputs["Detail"].default_value = 7.0
    rd.inputs["Distortion"].default_value = 0.9
    L.new(mp.outputs[0], rd.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); L.new(rd.outputs["Fac"], rp.inputs["Fac"])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.36, (0.30, 0.012, 0.004, 1)
    e[1].position, e[1].color = 0.68, (1.0, 0.36, 0.03, 1)
    meio = rp.color_ramp.elements.new(0.51); meio.color = (0.86, 0.075, 0.008, 1)
    L.new(rp.outputs["Color"], b.inputs["Base Color"]); L.new(rp.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.42
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Alpha"].default_value = 0.86
    gr = nt.nodes.new("ShaderNodeTexNoise"); gr.inputs["Scale"].default_value = 1 / 260.0; gr.inputs["Detail"].default_value = 4.0
    L.new(co.outputs["Object"], gr.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.55; bp.inputs["Distance"].default_value = 130.0
    L.new(gr.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def corpo_soleira(nome, x, y, z, meia, esp, prof, mat, col, queda=0.0):
    """Soleira lenticular: espessa no meio, pontas afiladas e irregulares, saliente `prof` para fora da face."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    fase = random.uniform(0, 50)
    for v in bm.verts:
        d = v.co.normalized()
        u = d.y                                   # -1..1 ao longo da soleira
        afina = max(0.0, 1.0 - abs(u) ** 2.2) ** 0.55 + 0.06
        irr = 1.0 + 0.42 * noise.noise(Vector((u * 3.1 + fase, d.x * 1.7, d.z * 1.7)))
        zz = d.z * esp * afina * irr + queda * u * u * meia
        zz += 0.45 * esp * noise.noise(Vector((u * 2.2 + fase, 4.0, 0.0)))
        v.co = Vector((d.x * prof * afina * irr, u * meia * (1 + 0.10 * noise.noise(Vector((d.z * 5 + fase, d.x * 5, 0)))), zz))
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(nome, me); ob.location = (x, y, z); col.objects.link(ob)
    return ob


def corpo_conduto(nome, a, b, r0, r1, mat, col, sinuosidade=1.0, alargar=(1.9, 1.9)):
    """Conduto sinuoso com raio variavel, alargando nas juncoes (a -> b)."""
    a, b = Vector(a), Vector(b)
    n = max(7, int((b - a).length / 420))
    cu = bpy.data.curves.new(nome, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1.0; cu.bevel_resolution = 7; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(n - 1)
    fase = random.uniform(0, 80)
    for i in range(n):
        t = i / (n - 1)
        p = a.lerp(b, t)
        env = math.sin(math.pi * t)
        p.y += sinuosidade * env * 330 * noise.noise(Vector((t * 3.4 + fase, 0.0, 0.0)))
        p.x += sinuosidade * env * 90 * noise.noise(Vector((t * 4.1 + fase, 9.0, 0.0)))
        r = r0 + (r1 - r0) * t
        r *= 1 + (alargar[0] - 1) * max(0.0, 1 - t / 0.22) ** 2 + (alargar[1] - 1) * max(0.0, 1 - (1 - t) / 0.22) ** 2
        r *= 1 + 0.22 * noise.noise(Vector((t * 7.0 + fase, 3.0, 0.0)))
        sp.points[i].co = (*p, 1); sp.points[i].radius = r
    cu.materials.append(mat)
    ob = bpy.data.objects.new(nome, cu); col.objects.link(ob)
    return ob


def fundir(col, nome, mat, voxel):
    """Une todos os corpos da colecao numa unica pele organica (sem paredes internas aparecendo na transparencia)."""
    objs = list(col.objects)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = nome
    ob.data.remesh_voxel_size = voxel
    bpy.ops.object.voxel_remesh()
    sm = ob.modifiers.new("suavizar", "SMOOTH"); sm.factor = 0.6; sm.iterations = 5
    ob.data.materials.clear(); ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def main():
    limpar()
    sc = bpy.context.scene
    grade, idx = ler_grade()                                  # grade[i][j]: i -> norte, j -> leste
    n = len(grade)
    xs0, xs1 = grade[0][0][0] - CENTRO_X, grade[0][-1][0] - CENTRO_X
    ys0, ys1 = grade[0][0][1] - CENTRO_Y, grade[-1][0][1] - CENTRO_Y
    leste = [(grade[i][-1][1] - CENTRO_Y, tz(grade[i][-1][2])) for i in range(n)]
    sul = [(grade[0][j][0] - CENTRO_X, tz(grade[0][j][2])) for j in range(n)]
    oeste = [(grade[i][0][1] - CENTRO_Y, tz(grade[i][0][2])) for i in range(n)]
    norte = [(grade[-1][j][0] - CENTRO_X, tz(grade[-1][j][2])) for j in range(n)]

    def topo_leste(y):
        t = min(max((y - leste[0][0]) / (leste[-1][0] - leste[0][0]) * (n - 1), 0), n - 1.001)
        i = int(t)
        return leste[i][1] + (leste[i + 1][1] - leste[i][1]) * (t - i)

    mats = {
        "teresina": mat_rocha("m_teresina", "teresina", 2800, 0.9, relevo=1.0, faixas=0.42),
        "serra_alta": mat_rocha("m_serra_alta", "serra_alta", 2800, 0.85, relevo=1.0, faixas=0.32),
        "irati": mat_rocha("m_irati", "irati", 2200, 0.75, relevo=1.0, faixas=0.45),
        "palermo": mat_rocha("m_palermo", "palermo", 2600, 0.9, relevo=1.0, faixas=0.36),
        "rio_bonito": mat_rocha("m_rio_bonito", "rio_bonito", 3000, 0.92, relevo=1.0, faixas=0.36),
        "itarare": mat_rocha("m_itarare", "itarare", 4200, 0.9, relevo=1.0, faixas=0.26),
        "embasamento": mat_rocha("m_embasamento", "embasamento", 4800, 0.82, relevo=1.2),
    }
    contato = bpy.data.materials.new("contato"); contato.use_nodes = True
    contato.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.018, 0.012, 0.008, 1)
    contato.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    face("face_leste", leste, xs1, "x", mats, contato)
    face("face_sul", sul, ys0, "y", mats, contato)
    # faces ocultas e chao (fecham o solido)
    for nome, perfil, f in (("oeste", oeste, lambda s, z: (xs0, s, z)), ("norte", norte, lambda s, z: (s, ys1, z))):
        verts = []
        for s, zt in perfil:
            verts += [f(s, zt), f(s, FUNDOS[-1])]
        novo_obj(nome, verts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(perfil) - 1)], mats["itarare"])
    novo_obj("chao", [(xs0, ys0, FUNDOS[-1]), (xs1, ys0, FUNDOS[-1]), (xs1, ys1, FUNDOS[-1]), (xs0, ys1, FUNDOS[-1])], [(0, 1, 2, 3)], mats["embasamento"])

    # ---------------- TOPO = DADO ----------------
    verts = [(p[0] - CENTRO_X, p[1] - CENTRO_Y, tz(p[2])) for r in grade for p in r]
    uvs = [(idx[j] / (N - 1), idx[i] / (N - 1)) for i in range(n) for j in range(n)]
    fcs = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
    mr = bpy.data.materials.new("relevo_mapeado"); mr.use_nodes = True
    nt = mr.node_tree; bs = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(str(TEX / "superficie_mapeada.png")); tx.extension = "EXTEND"
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.95
    topo = novo_obj("topografia_mapeada", verts, fcs, mr, suave=True)
    uv = topo.data.uv_layers.new(name="UVMap")
    for poly in topo.data.polygons:
        for li in poly.loop_indices:
            uv.data[li].uv = uvs[topo.data.loops[li].vertex_index]

    # ---------------- SISTEMA (esquema ancorado no mapa) ----------------
    corpos = json.loads((TEX / "corpos_mapeados.json").read_text(encoding="utf-8"))
    sol = corpos["Soleira"]
    for c in sol + corpos["Dique"]:
        for k in ("y", "y0", "y1"):
            c[k] -= CENTRO_Y
    dentro = lambda y: min(max(y, ys0 + 900), ys1 - 900)
    vermelho = ((0.20, 0.008, 0.002, 1), (1.0, 0.17, 0.018, 1))
    m_map = mat_rocha("magma_mapeado", "diabasio_a", 2100, 0.42, relevo=1.0, tinta=vermelho, brilho=0.34)
    m_inf = mat_rocha("magma_inferido", "diabasio_b", 2600, 0.5, relevo=0.9, tinta=((0.14, 0.006, 0.002, 1), (0.85, 0.11, 0.012, 1)), brilho=0.26)
    m_hip = mat_magma_hipotese()
    cols = {}
    for nome in ("mapeado", "inferido", "hipotese"):
        cols[nome] = bpy.data.collections.new(nome); sc.collection.children.link(cols[nome])
    X = xs1 + 60

    # 1) soleiras MAPEADAS: logo abaixo do relevo, na posicao N-S e com a extensao N-S reais
    topos = []
    for i, c in enumerate(sol[:4]):
        a, b = dentro(c["y0"]), dentro(c["y1"])
        meia = max((b - a) / 2, 800.0); yc = (a + b) / 2
        base_topo = min(topo_leste(yc + k * meia * 0.5) for k in (-1, 0, 1))
        esp = 330 if i == 0 else 240
        zc = max(base_topo - esp - 90, FUNDOS[0] + 40)
        corpo_soleira(f"soleira_mapeada_{i + 1}", X, yc, zc, meia, esp, 620 - 60 * i, m_map, cols["mapeado"])
        topos.append((yc, zc, meia))
    pesos = sum(c["area"] for c in sol)
    ya = dentro(sum(c["y"] * c["area"] for c in sol) / pesos)        # eixo = centro de area das soleiras mapeadas

    # 2) HIPOTESE: reservatorio, soleiras empilhadas e tronco
    H = cols["hipotese"]
    corpo_soleira("reservatorio", X - 120, ya - 700, Z_RES, 12200, 880, 1250, m_hip, H, queda=-0.00001)
    corpo_soleira("reservatorio_lobo", X - 120, ya + 5200, Z_RES - 250, 6200, 430, 900, m_hip, H)
    corpo_conduto("raiz", (X, ya - 300, FUNDOS[-1] + 330), (X, ya - 500, Z_RES), 300, 520, m_hip, H, 0.5, (1.0, 2.0))
    niveis = [("itarare", ya + 900, 7000, 640, 1050), ("rio_bonito", ya - 1500, 5300, 540, 950), ("irati", ya + 700, 3900, 430, 850)]
    soleiras = [(ya - 700, Z_RES, 12200)]
    ant = (X + 80, ya - 400, Z_RES + 200)
    for i, (nm, yc, meia, esp, prof) in enumerate(niveis):
        yc = dentro(yc)
        corpo_soleira(f"soleira_{nm}", X, yc, Z_SOL[nm], meia, esp, prof, m_hip, H, queda=random.uniform(0.02, 0.045))
        soleiras.append((yc, Z_SOL[nm], meia))
        p = (X + 80, ya + (350 if i % 2 == 0 else -350), Z_SOL[nm])
        corpo_conduto(f"tronco_{i + 1}", ant, p, 560 - 90 * i, 480 - 90 * i, m_hip, H, 1.5, (1.8, 2.3))
        ant = p
    if topos:
        yt, zt, _ = min(topos, key=lambda t: abs(t[0] - ya))
        corpo_conduto("tronco_topo", ant, (X + 80, yt, zt), 300, 250, m_hip, H, 1.2, (2.2, 2.4))
    # condutos secundarios entre niveis (alimentacao multipla)
    for (y1, z1, m1), (y2, z2, m2) in zip(soleiras[:-1], soleiras[1:]):
        for f_ in (-0.62, 0.55):
            y = dentro(y2 + f_ * m2)
            corpo_conduto("ramo", (X, y + random.uniform(-500, 500), z1 + 90), (X, y, z2), 170, 130, m_hip, H, 1.1, (2.4, 2.6))
    # soleiras mapeadas secundarias recebem alimentacao do nivel Irati
    ys_i, _, meia_i = soleiras[-1]
    for yt, zt, _ in topos:
        if abs(yt - ys_i) <= meia_i * 0.95:
            yo = dentro(min(max(yt, ys_i - meia_i * 0.8), ys_i + meia_i * 0.8))
            corpo_conduto("alim_soleira", (X, yo, Z_SOL["irati"] + 60), (X, yt, zt - 40), 150, 115, m_hip, H, 1.3, (2.4, 2.4))
        else:
            zl = Z_SOL["rio_bonito"] + 350
            corpo_soleira("soleira_sob_mapeada", X - 60, dentro(yt), zl, 2300, 300, 600, m_hip, H, queda=0.03)
            corpo_conduto("alim_soleira", (X, dentro(yt - 400), zl), (X, yt, zt - 40), 190, 130, m_hip, H, 1.3, (2.4, 2.4))
            borda = min(max(yt, ya - 5200), ya + 5200)
            corpo_conduto("alim_sob_mapeada", (X, borda, Z_RES + 150), (X, dentro(yt - 900), zl), 260, 190, m_hip, H, 1.4, (2.2, 2.2))

    # 3) DIQUES: um por posicao N-S de dique mapeado (os maiores, espacados); terminam numa soleira
    escolhidos = []
    for c in corpos["Dique"]:
        y = c["y"]
        if ys0 + 900 < y < ys1 - 900 and all(abs(y - o) > 1750 for o in escolhidos):
            escolhidos.append(y)
        if len(escolhidos) == 11:
            break
    ordem = [soleiras[3], soleiras[2], soleiras[1], soleiras[0]]     # Irati, Rio Bonito, Itarare, reservatorio
    for k, y in enumerate(sorted(escolhidos)):
        zt = topo_leste(y) - 25
        fonte = next((s for s in ordem if abs(y - s[0]) < s[2] * 0.82), None)
        if fonte is None:                       # fora de todas: soleira lateral esquematica que leva ate o dique
            nivel = Z_SOL["rio_bonito"] if k % 2 else Z_SOL["itarare"]
            borda = min(max(y, ya - 5200), ya + 5200)
            yc, meia = (y + borda) / 2, abs(y - borda) / 2 + 900
            corpo_soleira("soleira_lateral", X - 60, yc, nivel + random.uniform(-250, 250), meia, 360, 650, m_hip, H, queda=random.uniform(-0.04, 0.05))
            corpo_conduto("alim_lateral", (X, borda, Z_RES + 150), (X, borda + (y - borda) * 0.2, nivel), 230, 170, m_hip, H, 1.2, (2.2, 2.0))
            fonte = (y, nivel, meia)
        zf = fonte[1]
        y_meio = y + random.uniform(-300, 300)
        z_corte = max(zf + 0.45 * (zt - zf), FUNDOS[1])      # trecho superior = inferido (grao de diabasio); abaixo = hipotese
        corpo_conduto(f"dique_inferido_{k + 1}", (X + 40, y_meio, z_corte), (X + 40, y, zt), 100, 62, m_inf, cols["inferido"], 0.7, (1.1, 1.5))
        corpo_conduto(f"dique_hipotese_{k + 1}", (X + 40, y_meio + random.uniform(-350, 350), zf + 60), (X + 40, y_meio, z_corte + 60),
                      150, 98, m_hip, H, 1.1, (2.5, 1.0))
        if k % 3 == 1:                          # apofise: pequena soleira saindo do dique
            za = zf + random.uniform(0.35, 0.62) * (zt - zf)
            corpo_soleira("apofise", X, y_meio + random.uniform(-700, 700), za, random.uniform(1000, 1700), 120, 400, m_hip, H)

    fundir(H, "sistema_hipotese", m_hip, 62.0)

    # ---------------- camera e luz ----------------
    alvo = bpy.data.objects.new("alvo", None); sc.collection.objects.link(alvo); alvo.location = (xs1 - 4200, 0, -2900)
    cam = bpy.data.cameras.new("cam"); cam.lens = 120; cam.clip_start = 500; cam.clip_end = 600000
    co = bpy.data.objects.new("camera", cam); sc.collection.objects.link(co)
    az, el, dist = math.radians(-24), math.radians(15), 150000
    co.location = Vector(alvo.location) + Vector((dist * math.cos(el) * math.cos(az), dist * math.cos(el) * math.sin(az), dist * math.sin(el)))
    t = co.constraints.new("TRACK_TO"); t.target = alvo; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
    sc.camera = co
    for nome, forca, ang, rot in (("principal", 3.3, 8, (50, 0, 52)), ("frontal", 0.9, 30, (76, 0, 112)), ("zenital", 0.7, 20, (18, 0, 10))):
        l = bpy.data.lights.new(nome, "SUN"); l.energy = forca; l.angle = math.radians(ang)
        o = bpy.data.objects.new(nome, l); sc.collection.objects.link(o); o.rotation_euler = tuple(map(math.radians, rot))
    w = bpy.data.worlds.new("fundo"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.82, 0.85, 0.9, 1); bg.inputs["Strength"].default_value = 0.55
    sc.render.engine = "CYCLES"; sc.cycles.samples = 56; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 24
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1100
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = str(OUT / "previews" / "piloto2_completo.png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "bloco_piloto2.blend"))
    # segunda imagem: so o que e dado/inferido (sem a hipotese), para explicar o modelo em dois passos
    bpy.data.objects["sistema_hipotese"].hide_render = True
    sc.render.filepath = str(OUT / "previews" / "piloto2_sem_hipotese.png")
    bpy.ops.render.render(write_still=True)


main()
