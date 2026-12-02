"""PREVIEW do bloco fotorrealista (composicao do esboco 1: face leste aberta, tronco central, soleiras empilhadas).

    blender.exe --background --python montar_preview.py

Reaproveita a logica de montar_cena_teste.py (mesma recentralizacao, mergulho regional e espessuras). Tres niveis:
  MAPEADO  = solidos *_estilizado (soleira e diques) com textura de diabasio, opacos;
  HIPOTESE = reservatorio, condutos e soleiras esquematicas, TRANSLUCIDOS (colecao "hipotese").
Itarare e embasamento sao esquematicos. Texturas geradas por IA (ilustrativas). Gera 2 versoes de cor das intrusoes.
"""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

BASE = Path(__file__).resolve().parents[3]
MESHES = BASE / "exports" / "meshes"
OUT = Path(__file__).resolve().parents[1]
TEX = OUT / "texturas"

CENTRO_X, CENTRO_Y, Z_REF = 593463.0, 7012062.0, 165.0
EX_RELEVO, EX_PILHA, Z_JOELHO = 3.2, 8.0, 620.0   # exagero vertical: relevo mais suave, pilha mais alta


def fz(z):
    return (z - Z_JOELHO) * (EX_RELEVO if z >= Z_JOELHO else EX_PILHA) + 1300.0

N = 500                       # grade de topografia.obj
PASSO = 2                     # subamostragem do terreno
PROF = [0.0, 350.0, 430.0, 485.0, 585.0, 854.0]
TREND_A, TREND_B, TREND_X0, TREND_Y0, Z_TILT = 0.01034, -0.00025, 592300.0, 7015058.8, 1053.5
ESP_ITARARE = 520.0           # esquematico
ESP_EMBAS = 480.0             # esquematico
CAMADAS = ["teresina", "serra_alta", "irati", "palermo", "rio_bonito", "itarare", "embasamento"]
RELEVO_ATE = 0.50             # o relevo cobre a metade oeste; a metade leste fica aberta para ver o sistema
random.seed(7)


def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def imagem(nome):
    return bpy.data.images.load(str(TEX / f"{nome}.png"), check_existing=True)


def mat_rocha(nome, tex, ladrilho, rugosidade, relevo=0.6, faixas=0.0, tinta=None, brilho=0.0, esmaecer=None):
    """Triplanar (projecao BOX em coordenadas do objeto) + relevo derivado da propria textura."""
    m = bpy.data.materials.new(nome); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links
    new = nt.nodes.new
    saida = new("ShaderNodeOutputMaterial"); bsdf = new("ShaderNodeBsdfPrincipled")
    coord = new("ShaderNodeTexCoord"); mapa = new("ShaderNodeMapping")
    mapa.inputs["Scale"].default_value = (1 / ladrilho,) * 3
    L.new(coord.outputs["Object"], mapa.inputs["Vector"])
    img = new("ShaderNodeTexImage"); img.image = imagem(tex); img.projection = "BOX"; img.projection_blend = 0.25
    L.new(mapa.outputs["Vector"], img.inputs["Vector"])
    cor = img.outputs["Color"]
    if faixas:   # subcamadas: faixas horizontais irregulares, so de brilho (nao criam unidades novas)
        sep = new("ShaderNodeSeparateXYZ"); L.new(coord.outputs["Object"], sep.inputs[0])
        comb = new("ShaderNodeCombineXYZ"); L.new(sep.outputs["Z"], comb.inputs["Z"])
        rd = new("ShaderNodeTexNoise"); rd.inputs["Scale"].default_value = 1 / 330.0; rd.inputs["Detail"].default_value = 2.0
        L.new(comb.outputs[0], rd.inputs["Vector"])
        faixa = new("ShaderNodeMapRange")
        faixa.inputs["From Min"].default_value = 0.38; faixa.inputs["From Max"].default_value = 0.62
        faixa.inputs["To Min"].default_value = 1 - faixas; faixa.inputs["To Max"].default_value = 1 + faixas
        L.new(rd.outputs["Fac"], faixa.inputs["Value"])
        mul = new("ShaderNodeVectorMath"); mul.operation = "SCALE"
        L.new(cor, mul.inputs[0]); L.new(faixa.outputs["Result"], mul.inputs["Scale"])
        cor = mul.outputs[0]
    bw = new("ShaderNodeRGBToBW"); L.new(img.outputs["Color"], bw.inputs[0])
    if tinta:    # versao "magma": o grao do diabasio modula uma rampa vermelho-laranja
        rampa = new("ShaderNodeValToRGB"); L.new(bw.outputs[0], rampa.inputs["Fac"])
        e = rampa.color_ramp.elements
        e[0].position, e[0].color = 0.005, tinta[0]
        e[1].position, e[1].color = 0.16, tinta[1]
        cor = rampa.outputs["Color"]
        L.new(cor, bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = brilho
    L.new(cor, bsdf.inputs["Base Color"])
    bump = new("ShaderNodeBump"); bump.inputs["Strength"].default_value = relevo; bump.inputs["Distance"].default_value = ladrilho * 0.012
    L.new(bw.outputs[0], bump.inputs["Height"]); L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rugosidade
    if esmaecer:   # (z_transparente, z_opaco, alfa_minimo)
        geo = new("ShaderNodeNewGeometry"); sz = new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sz.inputs[0])
        fx = new("ShaderNodeMapRange"); fx.interpolation_type = "SMOOTHSTEP"
        fx.inputs["From Min"].default_value = esmaecer[0]; fx.inputs["From Max"].default_value = esmaecer[1]
        fx.inputs["To Min"].default_value = esmaecer[2]; fx.inputs["To Max"].default_value = 1.0
        L.new(sz.outputs["Z"], fx.inputs["Value"]); L.new(fx.outputs["Result"], bsdf.inputs["Alpha"])
    L.new(bsdf.outputs[0], saida.inputs["Surface"])
    return m


def mat_hipotese(nome, cor, alfa, brilho):
    m = bpy.data.materials.new(nome); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = cor
    b.inputs["Alpha"].default_value = alfa
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Emission Color"].default_value = cor
    b.inputs["Emission Strength"].default_value = brilho
    nt = m.node_tree
    co = nt.nodes.new("ShaderNodeTexCoord"); rd = nt.nodes.new("ShaderNodeTexNoise")
    rd.inputs["Scale"].default_value = 1 / 1100.0; rd.inputs["Detail"].default_value = 5.0
    nt.links.new(co.outputs["Object"], rd.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(rd.outputs["Fac"], rp.inputs["Fac"])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.40, (cor[0] * 0.45, cor[1] * 0.30, cor[2] * 0.30, 1)
    e[1].position, e[1].color = 0.66, (min(cor[0] * 1.15, 1), min(cor[1] * 1.7, 1), cor[2], 1)
    if cor[0] < 0.5:   # versao diabasio: cinza-azulado, so variando o brilho
        e[0].color = (cor[0] * 0.7, cor[1] * 0.7, cor[2] * 0.7, 1)
        e[1].color = (cor[0] * 1.5, cor[1] * 1.5, cor[2] * 1.5, 1)
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"]); nt.links.new(rp.outputs["Color"], b.inputs["Emission Color"])
    return m


def novo_obj(nome, verts, faces, mat, colecao=None, suave=False):
    me = bpy.data.meshes.new(nome); me.from_pydata(verts, [], faces); me.update()
    if suave:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(nome, me); (colecao or bpy.context.scene.collection).objects.link(ob)
    if mat:
        me.materials.append(mat)
    return ob


def ler_grade():
    v = []
    with open(MESHES / "topografia.obj") as f:
        for ln in f:
            if ln.startswith("v "):
                v.append(tuple(map(float, ln.split()[1:4])))
    assert len(v) == N * N
    idx = list(range(0, N, PASSO))
    if idx[-1] != N - 1:
        idx.append(N - 1)
    return [[v[i * N + j] for j in idx] for i in idx], idx


def contatos(x, y, zt):
    """Cotas reais dos 8 limites (topo do pacote ... chao), sempre limitadas pelo relevo."""
    tilt = Z_TILT + TREND_A * (x - TREND_X0) + TREND_B * (y - TREND_Y0)
    c = [zt] + [min(tilt - p, zt) for p in PROF[1:]]
    c.append(min(tilt - PROF[-1] - ESP_ITARARE, zt))
    return c


def loc(x, y, z):
    return (x - CENTRO_X, y - CENTRO_Y, fz(z))


def construir_bloco(grade, mats):
    n = len(grade)
    todos = [p for r in grade for p in r]
    chao = min(contatos(*p)[-1] for p in todos) - ESP_EMBAS
    lados = {"sul": None, "norte": None, "oeste": None}
    xs0 = min(p[0] for p in todos)
    linhas = [grade[i] for i in range(n)]
    # bordas da grade, identificadas pela geografia (independe da ordem de linhas/colunas do .obj)
    bordas = [linhas[0], linhas[-1], [r[0] for r in linhas], [r[-1] for r in linhas]]
    ys0, ys1 = min(p[1] for p in todos), max(p[1] for p in todos)
    for b in bordas:
        mx, my = sum(p[0] for p in b) / len(b), sum(p[1] for p in b) / len(b)
        if abs(my - ys0) < 500: lados["sul"] = b
        elif abs(my - ys1) < 500: lados["norte"] = b
        elif abs(mx - xs0) < 500: lados["oeste"] = b
    assert all(lados.values()), "bordas nao identificadas"
    for k, nome in enumerate(CAMADAS):
        verts, faces = [], []
        for b in lados.values():
            base = len(verts)
            for p in b:
                c = contatos(*p)
                topo, fundo = c[k], (c[k + 1] if k + 1 < len(c) else chao)
                verts += [loc(p[0], p[1], topo), loc(p[0], p[1], fundo)]
            for i in range(len(b) - 1):
                a = base + 2 * i
                if verts[a][2] - verts[a + 1][2] > 1 or verts[a + 2][2] - verts[a + 3][2] > 1:
                    faces.append((a, a + 1, a + 3, a + 2))
        novo_obj(f"parede_{nome}", verts, faces, mats[nome])
    # chao
    verts = [loc(p[0], p[1], chao) for p in todos]
    faces = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
    novo_obj("chao", verts, faces, mats["embasamento"])
    return chao, (xs0, max(p[0] for p in todos), ys0, ys1)


def construir_relevo(grade, idx, ext):
    xs0, xs1, ys0, ys1 = ext
    n = len(grade)

    def limite(y):   # borda ondulada do corte do relevo
        t = (y - ys0) / (ys1 - ys0)
        return xs0 + (xs1 - xs0) * (RELEVO_ATE + 0.06 * math.sin(t * 7.1) + 0.04 * math.sin(t * 17.3))

    verts = [loc(*p) for r in grade for p in r]
    uvs = [(idx[j] / (N - 1), idx[i] / (N - 1)) for i in range(n) for j in range(n)]
    faces = []
    for i in range(n - 1):
        for j in range(n - 1):
            p = grade[i][j]
            if p[0] <= limite(p[1]):
                faces.append((i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j))
    m = bpy.data.materials.new("mat_relevo"); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(str(MESHES / "topografia_textura.png"))
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.95
    ob = novo_obj("topografia", verts, faces, m)
    uv = ob.data.uv_layers.new(name="UVMap")
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            uv.data[li].uv = uvs[ob.data.loops[li].vertex_index]


def importar(nome_obj, mat):
    bpy.ops.wm.obj_import(filepath=str(MESHES / f"{nome_obj}.obj"), forward_axis="Y", up_axis="Z")
    ob = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
    ob.name = nome_obj
    for v in ob.data.vertices:
        w = ob.matrix_world @ v.co
        v.co = loc(w.x, w.y, w.z)
    ob.matrix_world.identity()
    ob.data.materials.clear(); ob.data.materials.append(mat)
    return ob


def partes(ob):
    """Pedacos soltos da malha: (qtde, centro, z minimo), do maior (em planta) para o menor."""
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    vistos, saida = set(), []
    for v0 in bm.verts:
        if v0.index in vistos:
            continue
        pilha, comp = [v0], []
        vistos.add(v0.index)
        while pilha:
            v = pilha.pop(); comp.append(v.co.copy())
            for e in v.link_edges:
                o = e.other_vert(v)
                if o.index not in vistos:
                    vistos.add(o.index); pilha.append(o)
        c = sum(comp, Vector()) / len(comp)
        area = (max(p.x for p in comp) - min(p.x for p in comp)) * (max(p.y for p in comp) - min(p.y for p in comp))
        perto = min(comp, key=lambda p: (p.x - c.x) ** 2 + (p.y - c.y) ** 2)
        saida.append((area, perto, min(p.z for p in comp), len(comp)))
    bm.free()
    return sorted(saida, key=lambda s: -s[0])


def lente(nome, centro, rx, ry, rz, mat, col, rugas=0.35):
    """Corpo lenticular irregular (soleira/reservatorio esquematico)."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    for v in bm.verts:
        d = v.co.normalized()
        k = 1 + rugas * noise.noise(d * 2.3 + Vector(centro) * 0.0001)
        h = math.hypot(d.x, d.y)
        v.co = Vector((d.x * rx * k, d.y * ry * k, d.z * rz * k * (1.15 - 0.6 * h)))
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(nome, me); ob.location = centro; col.objects.link(ob)
    return ob


def conduto(nome, a, b, r, mat, col):
    """Tubo sinuoso, mais largo nas pontas (junta com os corpos)."""
    a, b = Vector(a), Vector(b)
    cu = bpy.data.curves.new(nome, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 6; cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER"); pts = 7
    sp.bezier_points.add(pts - 1)
    for i, bp in enumerate(sp.bezier_points):
        t = i / (pts - 1)
        p = a.lerp(b, t)
        w = math.sin(math.pi * t) * r * 1.4
        p += Vector((random.uniform(-w, w), random.uniform(-w, w), 0))
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = 0.62 + 1.5 * (abs(t - 0.5) * 2) ** 3
    cu.materials.append(mat)
    ob = bpy.data.objects.new(nome, cu); col.objects.link(ob)


def construir_hipotese(chao, sill, dique, mats_hip):
    col = bpy.data.collections.new("hipotese"); bpy.context.scene.collection.children.link(col)
    corpo, tubo = mats_hip
    z = fz
    zc = fz(chao)
    eixo = Vector((2500.0, -2500.0))
    z_res = zc + 800
    lente("reservatorio", (eixo.x, eixo.y, z_res), 5600, 11500, 650, corpo, col, 0.40)
    niveis = [(z(-290), 2500, 5600, 210, (500, 1300)), (z(-20), 2100, 4200, 180, (-200, -2300)), (z(230), 1600, 3100, 150, (600, 700))]
    ant = (eixo.x, eixo.y, z_res + 200)
    nos = []
    for i, (h, rx, ry, rz, (dx, dy)) in enumerate(niveis):
        c = (eixo.x + dx, eixo.y + dy, h)
        lente(f"soleira_esquematica_{i + 1}", c, rx, ry, rz, corpo, col, 0.28)
        conduto(f"tronco_{i + 1}", ant, c, 700 - 130 * i, tubo, col)
        ant = c; nos.append(Vector(c))
    for i, (_, p, zmin, _n) in enumerate(partes(sill)[:3]):
        if math.hypot(p.x - ant[0], p.y - ant[1]) < 9000:
            conduto(f"ligacao_soleira_{i + 1}", ant, (p.x, p.y, zmin + 120), 260, tubo, col)
    feitos = 0
    for _, p, zmin, _n in partes(dique):
        alvo = Vector((p.x, p.y, max(zmin, z(300)) + 100))
        origem = Vector((p.x + (eixo.x - p.x) * 0.18, p.y + (eixo.y - p.y) * 0.18, z_res + 150))
        if math.hypot(origem.x - eixo.x, (origem.y - eixo.y) / 2) < 5400:
            conduto(f"ligacao_dique_{feitos + 1}", origem, alvo, 150, tubo, col); feitos += 1
        if feitos == 7:
            break
    return col


def camera_e_luz(chao, ext):
    sc = bpy.context.scene
    zc = fz(chao)
    alvo = bpy.data.objects.new("alvo", None); sc.collection.objects.link(alvo); alvo.location = (0, -500, (zc + 4200) / 2)
    cam = bpy.data.cameras.new("cam"); cam.lens = 90; cam.clip_start = 100; cam.clip_end = 500000
    co = bpy.data.objects.new("camera", cam); sc.collection.objects.link(co)
    az, el, dist = math.radians(-17), math.radians(12), 106000     # a partir do leste, um pouco ao sul
    co.location = (alvo.location.x + dist * math.cos(el) * math.cos(az), alvo.location.y + dist * math.cos(el) * math.sin(az),
                   alvo.location.z + dist * math.sin(el))
    c = co.constraints.new("TRACK_TO"); c.target = alvo; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    sc.camera = co
    for nome, forca, rot in (("sol", 3.0, (46, 0, 55)), ("frontal", 2.0, (82, 0, 80)), ("recorte", 0.8, (60, 0, -40))):
        l = bpy.data.lights.new(nome, "SUN"); l.energy = forca; l.angle = math.radians(12)
        o = bpy.data.objects.new(nome, l); sc.collection.objects.link(o); o.rotation_euler = tuple(map(math.radians, rot))
    w = bpy.data.worlds.new("fundo"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.75, 0.78, 0.82, 1); bg.inputs["Strength"].default_value = 0.45


def main():
    limpar()
    grade, idx = ler_grade()
    mats = {
        "teresina": mat_rocha("m_teresina", "teresina", 3600, 0.9, faixas=0.30),
        "serra_alta": mat_rocha("m_serra_alta", "serra_alta", 3600, 0.85, faixas=0.22),
        "irati": mat_rocha("m_irati", "irati", 2600, 0.75, faixas=0.30),
        "palermo": mat_rocha("m_palermo", "palermo", 3000, 0.9, faixas=0.25),
        "rio_bonito": mat_rocha("m_rio_bonito", "rio_bonito", 3400, 0.92, faixas=0.28),
        "itarare": mat_rocha("m_itarare", "itarare", 4600, 0.9, faixas=0.22),
        "embasamento": mat_rocha("m_embasamento", "embasamento", 5200, 0.8, relevo=0.9),
    }
    chao, ext = construir_bloco(grade, mats)
    construir_relevo(grade, idx, ext)
    escuro = (mat_rocha("m_soleira", "diabasio_a", 3200, 0.5, relevo=0.8), mat_rocha("m_dique", "diabasio_b", 3600, 0.55, relevo=0.8, esmaecer=(fz(-150), fz(430), 0.10)))
    vermelho = ((0.16, 0.008, 0.003, 1), (1.0, 0.18, 0.025, 1))
    magma = (mat_rocha("m_soleira_magma", "diabasio_a", 3200, 0.45, relevo=0.8, tinta=vermelho, brilho=0.22),
             mat_rocha("m_dique_magma", "diabasio_b", 3600, 0.5, relevo=0.8, tinta=vermelho, brilho=0.22, esmaecer=(fz(-150), fz(430), 0.10)))
    sill = importar("sill_diabasio_estilizado", escuro[0])
    dique = importar("dique_estilizado", escuro[1])
    hip_escuro = (mat_hipotese("hip_corpo_escuro", (0.16, 0.20, 0.28, 1), 0.50, 0.10), mat_hipotese("hip_tubo_escuro", (0.16, 0.20, 0.28, 1), 0.55, 0.10))
    hip_magma = (mat_hipotese("hip_corpo_magma", (0.95, 0.12, 0.012, 1), 0.46, 0.38), mat_hipotese("hip_tubo_magma", (1.0, 0.17, 0.02, 1), 0.60, 0.50))
    col = construir_hipotese(chao, sill, dique, hip_escuro)
    camera_e_luz(chao, ext)

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    sc.cycles.transparent_max_bounces = 24
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    for versao in ("diabasio", "magma"):
        if versao == "magma":
            sill.data.materials[0], dique.data.materials[0] = magma
            for o in col.objects:
                novo = hip_magma[1] if o.type == "CURVE" else hip_magma[0]
                o.data.materials[0] = novo
        sc.render.filepath = str(OUT / "previews" / f"preview_{versao}.png")
        bpy.ops.render.render(write_still=True)
        print("render:", sc.render.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "bloco_fotorealista.blend"))


main()
