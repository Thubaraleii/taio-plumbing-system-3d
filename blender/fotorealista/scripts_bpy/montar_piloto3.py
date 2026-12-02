"""PILOTO 3: UM sistema 3D dentro do bloco, com cada corpo na POSICAO EM PLANTA do mapa; camadas nos quatro lados.

Estados (como no futuro card): 1 bloco fechado | 2 raio-x (mapeado + inferido) | 3 raio-x + hipotese.
  python preparar_superficie.py ; python preparar_planta.py   (venv)
  blender.exe --background --python montar_piloto3.py
Dado: posicao em planta (contorno das soleiras, tracado dos diques) e relevo. Esquema: toda a forma em profundidade.
"""
import json
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector, noise

AQUI = Path(__file__).resolve().parent
exec(compile((AQUI / "montar_piloto2.py").read_text(encoding="utf-8").rsplit("\nmain()", 1)[0], "montar_piloto2.py", "exec"))

FACES = ("leste", "sul", "oeste", "norte")


def contato_z(k, x, y):
    """Base visual da camada k em (x, y): a MESMA funcao nas quatro faces (quinas fecham) e para as soleiras (concordantes)."""
    if k == len(FUNDOS) - 1:
        return FUNDOS[k]
    amp = 90 if k == 0 else 190
    return FUNDOS[k] + amp * (noise.noise(Vector((x / 6500.0, y / 6500.0, k * 7.3))) + 0.35 * noise.noise(Vector((x / 1700.0, y / 1700.0, k * 3.1))))


def meio_camada(k, x, y):
    return (contato_z(k - 1, x, y) + contato_z(k, x, y)) / 2


def face4(nome, perfil, xy, normal, mats, mat_contato, col):
    """perfil [(s, z_topo)]; xy(s) -> (x, y) da face; normal = direcao para fora."""
    s0, s1 = perfil[0][0], perfil[-1][0]

    def ponto(s, z, extra=0.0):
        x, y = xy(s)
        r = rugosidade_face(s, z, s0, s1) + extra
        return (x + normal[0] * r, y + normal[1] * r, z)

    nv = 20
    for k, cam in enumerate(CAMADAS):
        verts, faces = [], []
        for s, zt in perfil:
            x, y = xy(s)
            topo = zt if k == 0 else min(contato_z(k - 1, x, y), zt)
            base = min(contato_z(k, x, y), topo)
            verts += [ponto(s, topo + (base - topo) * j / nv) for j in range(nv + 1)]
        for i in range(len(perfil) - 1):
            for j in range(nv):
                a, b = i * (nv + 1) + j, (i + 1) * (nv + 1) + j
                faces.append((a, a + 1, b + 1, b))
        novo_obj(f"{nome}_{cam}", verts, faces, mats[cam], col)
        if k < len(CAMADAS) - 1:
            cu = bpy.data.curves.new(f"{nome}_contato_{k}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 17; cu.bevel_resolution = 2
            sp = cu.splines.new("POLY"); sp.points.add(len(perfil) - 1)
            for i, (s, zt) in enumerate(perfil):
                x, y = xy(s)
                sp.points[i].co = (*ponto(s, min(contato_z(k, x, y), zt), 10), 1)
            cu.materials.append(mat_contato)
            col.objects.link(bpy.data.objects.new(cu.name, cu))


def fantasma(mat, nome, alfa):
    m = mat.copy(); m.name = nome
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alfa
    return m


def mat_hip():
    """Hipotese: mais clara e translucida que o inferido, para a diferenca ser lida de imediato."""
    m = mat_magma_hipotese(); m.name = "hipotese_3d"
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    e = next(n for n in nt.nodes if n.type == "VALTORGB").color_ramp.elements
    cores = [(0.80, 0.13, 0.012, 1), (1.0, 0.33, 0.035, 1), (1.0, 0.62, 0.14, 1)]
    for el, c in zip(e, cores):
        el.color = c
    b.inputs["Alpha"].default_value = 0.50
    b.inputs["Emission Strength"].default_value = 0.34
    return m


def disco(nome, xc, yc, ax, ay, esp, zfun, mat, col, giro=0.0):
    """Soleira esquematica 3D: contorno irregular, espessa no meio, acompanha a camada (zfun)."""
    na, nr = 110, 20
    fase = random.uniform(0, 60)
    verts, faces = [], []
    for lado in (1, -1):
        ini = len(verts)
        for r in range(nr + 1):
            rr = r / nr
            for a in range(na):
                th = 2 * math.pi * a / na
                irr = 1 + 0.34 * noise.noise(Vector((math.cos(th) * 1.6 + fase, math.sin(th) * 1.6, 0.0))) * rr + 0.12 * noise.noise(Vector((th * 4, fase, 0))) * rr
                dx, dy = math.cos(th) * ax * rr * irr, math.sin(th) * ay * rr * irr
                x = xc + dx * math.cos(giro) - dy * math.sin(giro)
                y = yc + dx * math.sin(giro) + dy * math.cos(giro)
                x = min(max(x, LIM[0] + 350), LIM[1] - 350); y = min(max(y, LIM[2] + 350), LIM[3] - 350)
                t = esp * max(0.0, 1 - rr ** 2.4) ** 0.6 * (1 + 0.5 * noise.noise(Vector((x / 2100.0, y / 2100.0, fase)))) + 48
                verts.append((x, y, zfun(x, y) + lado * t))
        for r in range(nr):
            for a in range(na):
                p, q = ini + r * na + a, ini + r * na + (a + 1) % na
                s, t_ = p + na, q + na
                faces.append((p, s, t_, q) if lado > 0 else (p, q, t_, s))
    base2 = len(verts) // 2
    for a in range(na):
        p, q = nr * na + a, nr * na + (a + 1) % na
        faces.append((p, base2 + p, base2 + q, q))
    return novo_obj(nome, verts, faces, mat, col, suave=True)


def cortina(nome, pts_topo, pts_base, meia, mat, col, nv=14):
    """Lamina vertical com espessura (dique) entre uma linha de topo e uma linha de base de mesmo numero de pontos."""
    n = len(pts_topo)
    verts, faces = [], []
    normais = []
    for i in range(n):
        a, b = Vector(pts_topo[max(i - 1, 0)][:2]), Vector(pts_topo[min(i + 1, n - 1)][:2])
        d = (b - a).normalized() if (b - a).length > 1 else Vector((1, 0))
        normais.append(Vector((-d.y, d.x)))
    for lado in (1, -1):
        ini = len(verts)
        for i in range(n):
            afina = 0.35 + 0.65 * math.sin(math.pi * (i + 0.5) / n) ** 0.5
            for j in range(nv + 1):
                t = j / nv
                p = Vector(pts_topo[i]).lerp(Vector(pts_base[i]), t)
                w = meia * afina * (1 + 0.45 * noise.noise(Vector((p.x / 900.0, p.y / 900.0, p.z / 600.0))))
                ond = 55 * noise.noise(Vector((i * 0.5, t * 4.0, meia))) * math.sin(math.pi * t)
                verts.append((p.x + normais[i].x * (lado * w + ond), p.y + normais[i].y * (lado * w + ond), p.z))
        for i in range(n - 1):
            for j in range(nv):
                a, b = ini + i * (nv + 1) + j, ini + (i + 1) * (nv + 1) + j
                faces.append((a, a + 1, b + 1, b) if lado > 0 else (a, b, b + 1, a + 1))
    m = len(verts) // 2
    for i in range(n - 1):      # fecha topo e base
        for j in (0, nv):
            a, b = i * (nv + 1) + j, (i + 1) * (nv + 1) + j
            faces.append((a, b, m + b, m + a))
    for i in (0, n - 1):        # fecha as pontas
        for j in range(nv):
            a = i * (nv + 1) + j
            faces.append((a, m + a, m + a + 1, a + 1))
    return novo_obj(nome, verts, faces, mat, col)


def main():
    global LIM
    limpar()
    sc = bpy.context.scene
    grade, idx = ler_grade()
    n = len(grade)
    xs0, xs1 = grade[0][0][0] - CENTRO_X, grade[0][-1][0] - CENTRO_X
    ys0, ys1 = grade[0][0][1] - CENTRO_Y, grade[-1][0][1] - CENTRO_Y
    LIM = (xs0, xs1, ys0, ys1)

    def terreno(x, y):
        fx = min(max((x - xs0) / (xs1 - xs0) * (n - 1), 0), n - 1.001); fy = min(max((y - ys0) / (ys1 - ys0) * (n - 1), 0), n - 1.001)
        i, j = int(fy), int(fx); ty, tx = fy - i, fx - j
        z = (grade[i][j][2] * (1 - tx) + grade[i][j + 1][2] * tx) * (1 - ty) + (grade[i + 1][j][2] * (1 - tx) + grade[i + 1][j + 1][2] * tx) * ty
        return tz(z)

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
    b_ = contato.node_tree.nodes["Principled BSDF"]; b_.inputs["Base Color"].default_value = (0.018, 0.012, 0.008, 1); b_.inputs["Roughness"].default_value = 1.0
    contato_f = fantasma(contato, "contato_fantasma", 0.40)

    perfis = {
        "leste": ([(grade[i][-1][1] - CENTRO_Y, tz(grade[i][-1][2])) for i in range(n)], lambda s: (xs1, s), (1, 0)),
        "oeste": ([(grade[i][0][1] - CENTRO_Y, tz(grade[i][0][2])) for i in range(n)], lambda s: (xs0, s), (-1, 0)),
        "sul": ([(grade[0][j][0] - CENTRO_X, tz(grade[0][j][2])) for j in range(n)], lambda s: (s, ys0), (0, -1)),
        "norte": ([(grade[-1][j][0] - CENTRO_X, tz(grade[-1][j][2])) for j in range(n)], lambda s: (s, ys1), (0, 1)),
    }
    cols_face, mats_face = {}, {}
    for nome in FACES:
        c = bpy.data.collections.new(f"face_{nome}"); sc.collection.children.link(c); cols_face[nome] = c
        perfil, xy, nor = perfis[nome]
        face4(nome, perfil, xy, nor, mats, contato, c)
    fantasmas = {m.name: fantasma(m, m.name + "_fantasma", 0.045) for m in mats.values()}
    fantasmas[contato.name] = contato_f
    originais = {v.name: k for k, v in fantasmas.items()}

    def modo_faces(transparentes):
        for nome, c in cols_face.items():
            for o in c.objects:
                atual = o.data.materials[0].name
                if nome in transparentes:
                    if atual in fantasmas:
                        o.data.materials[0] = fantasmas[atual]
                elif atual in originais:
                    o.data.materials[0] = bpy.data.materials[originais[atual]]

    novo_obj("chao", [(xs0, ys0, FUNDOS[-1]), (xs1, ys0, FUNDOS[-1]), (xs1, ys1, FUNDOS[-1]), (xs0, ys1, FUNDOS[-1])], [(0, 1, 2, 3)], mats["embasamento"])

    # ---------------- relevo mapeado (opaco no bloco fechado; no raio-x so os corpos mapeados ficam opacos) ----------------
    verts = [(p[0] - CENTRO_X, p[1] - CENTRO_Y, tz(p[2])) for r in grade for p in r]
    uvs = [(idx[j] / (N - 1), idx[i] / (N - 1)) for i in range(n) for j in range(n)]
    fcs = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
    mr = bpy.data.materials.new("relevo"); mr.use_nodes = True
    nt = mr.node_tree; bs = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(str(TEX / "superficie_mapeada.png")); tx.extension = "EXTEND"
    mk = nt.nodes.new("ShaderNodeTexImage"); mk.image = bpy.data.images.load(str(TEX / "superficie_mascara.png")); mk.extension = "EXTEND"
    mk.image.colorspace_settings.name = "Non-Color"
    rg = nt.nodes.new("ShaderNodeMapRange"); rg.inputs["To Min"].default_value = 1.0; rg.inputs["To Max"].default_value = 1.0
    nt.links.new(mk.outputs["Color"], rg.inputs["Value"]); nt.links.new(rg.outputs["Result"], bs.inputs["Alpha"])
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.95
    topo = novo_obj("topografia_mapeada", verts, fcs, mr, suave=True)
    uv = topo.data.uv_layers.new(name="UVMap")
    for poly in topo.data.polygons:
        for li in poly.loop_indices:
            uv.data[li].uv = uvs[topo.data.loops[li].vertex_index]

    def modo_relevo(raio_x):
        rg.inputs["To Min"].default_value = 0.27 if raio_x else 1.0
        rg.inputs["To Max"].default_value = 0.92 if raio_x else 1.0

    vermelho = ((0.20, 0.008, 0.002, 1), (1.0, 0.17, 0.018, 1))
    m_map = mat_rocha("magma_mapeado", "diabasio_a", 2100, 0.42, relevo=1.0, tinta=vermelho, brilho=0.34)
    m_inf = mat_rocha("magma_inferido", "diabasio_b", 2400, 0.55, relevo=0.9, tinta=((0.11, 0.004, 0.002, 1), (0.66, 0.065, 0.008, 1)), brilho=0.20)
    m_fraco = fantasma(m_inf, "magma_inferido_secundario", 0.55)
    m_h = mat_hip()
    cols = {}
    for nome in ("mapeado", "inferido", "hipotese"):
        cols[nome] = bpy.data.collections.new(nome); sc.collection.children.link(cols[nome])
    H = cols["hipotese"]

    dados = json.loads((TEX / "corpos_planta.json").read_text(encoding="utf-8"))
    # ---------------- 1) soleiras MAPEADAS: contorno real, do relevo ate a base (espessura esquematica) ----------------
    resumo = []
    for k, s in enumerate(dados["soleiras"]):
        pts = [(p[0] - CENTRO_X, p[1] - CENTRO_Y, p[2]) for p in s["v"]]
        nv_ = len(pts)
        topo_v = [(x, y, terreno(x, y) - 14) for x, y, _ in pts]
        base_v = []
        for (x, y, d), (_, _, zt) in zip(pts, topo_v):
            esp = 60 + 430 * d ** 0.6 * (1 + 0.25 * noise.noise(Vector((x / 1500.0, y / 1500.0, k))))
            base_v.append((x, y, max(zt - esp, min(contato_z(0, x, y) + 25, zt - 60))))
        arestas = {}
        faces_ = []
        for a, b, c in s["t"]:
            faces_.append((a, b, c)); faces_.append((a + nv_, c + nv_, b + nv_))
            for e in ((a, b), (b, c), (c, a)):
                arestas[tuple(sorted(e))] = arestas.get(tuple(sorted(e)), 0) + 1
        faces_ += [(a, b, b + nv_, a + nv_) for (a, b), q in arestas.items() if q == 1]
        novo_obj(f"soleira_mapeada_{k + 1}", topo_v + base_v, faces_, m_map, cols["mapeado"])
        cx, cy = s["cx"] - CENTRO_X, s["cy"] - CENTRO_Y
        i_perto = min(range(nv_), key=lambda i: (pts[i][0] - cx) ** 2 + (pts[i][1] - cy) ** 2 - 4e5 * pts[i][2])
        resumo.append(dict(area=s["area"], x=pts[i_perto][0], y=pts[i_perto][1], z=base_v[i_perto][2]))
    soma = sum(r["area"] for r in resumo)
    xa = sum(r["x"] * r["area"] for r in resumo) / soma
    ya = sum(r["y"] * r["area"] for r in resumo) / soma

    # ---------------- 2) HIPOTESE: niveis concordantes com as camadas, sob o centro de area das soleiras ----------------
    niveis = [   # nome, camada, dx, dy, ax, ay, espessura
        ("reservatorio", 6, 200, -900, 6600, 9800, 520),
        ("itarare", 5, -700, 700, 4700, 6200, 300),
        ("rio_bonito", 4, 800, -1100, 3700, 4700, 260),
        ("irati", 2, -300, 500, 2700, 3400, 200),
    ]
    N_ = {}
    for nome, k, dx, dy, ax, ay, esp in niveis:
        zf = (lambda k_: (lambda x, y: meio_camada(k_, x, y) + (-150 if k_ == 6 else 0)))(k)
        disco(f"hip_{nome}", xa + dx, ya + dy, ax, ay, esp, zf, m_h, H, giro=random.uniform(-0.25, 0.25))
        N_[nome] = dict(x=xa + dx, y=ya + dy, ax=ax, ay=ay, z=zf)

    def no(nivel, fx=0.0, fy=0.0, dz=0.0):
        L_ = N_[nivel]
        x = min(max(L_["x"] + fx * L_["ax"], xs0 + 600), xs1 - 600); y = min(max(L_["y"] + fy * L_["ay"], ys0 + 600), ys1 - 600)
        return (x, y, L_["z"](x, y) + dz)

    corpo_conduto("raiz", (xa, ya - 600, FUNDOS[-1] + 300), no("reservatorio"), 330, 520, m_h, H, 0.6, (1.0, 2.0))
    cadeia = ["reservatorio", "itarare", "rio_bonito", "irati"]
    desvio = [(0.05, -0.04), (-0.12, 0.10), (0.10, -0.08), (-0.04, 0.05)]
    for i in range(3):
        corpo_conduto(f"tronco_{i + 1}", no(cadeia[i], *desvio[i], 90), no(cadeia[i + 1], *desvio[i + 1]), 520 - 90 * i, 430 - 90 * i, m_h, H, 1.5, (1.8, 2.2))
        for fx, fy in ((0.55, 0.40), (-0.45, -0.55), (0.05, 0.68)):
            corpo_conduto("ramo", no(cadeia[i], fx * 0.8, fy * 0.8, 70), no(cadeia[i + 1], fx * 0.75, fy * 0.75), 175, 135, m_h, H, 1.3, (2.3, 2.5))
    for k, r in enumerate(resumo[:4]):      # irati (ou soleira lateral) alimenta as quatro maiores soleiras mapeadas
        L_ = N_["irati"]
        q = math.hypot((r["x"] - L_["x"]) / L_["ax"], (r["y"] - L_["y"]) / L_["ay"])
        if q <= 0.9:
            origem = (r["x"], r["y"], L_["z"](r["x"], r["y"]) + 60)
        else:
            zl = (lambda x, y: meio_camada(3, x, y))
            disco(f"hip_lateral_soleira_{k + 1}", r["x"], r["y"], 1800, 2300, 170, zl, m_h, H, giro=random.uniform(-0.6, 0.6))
            origem = (r["x"], r["y"], zl(r["x"], r["y"]) + 40)
            pe = no("rio_bonito", max(-0.7, min(0.7, (r["x"] - N_["rio_bonito"]["x"]) / N_["rio_bonito"]["ax"])),
                    max(-0.7, min(0.7, (r["y"] - N_["rio_bonito"]["y"]) / N_["rio_bonito"]["ay"])), 60)
            corpo_conduto("alim_lateral", pe, origem, 230, 170, m_h, H, 1.4, (2.2, 2.2))
        corpo_conduto("alim_soleira", origem, (r["x"], r["y"], r["z"] - 20), 175, 125, m_h, H, 1.3, (2.3, 2.3))

    # ---------------- 3) DIQUES: tracado real em planta; principais descem ate uma soleira, os demais so no raso ----------------
    principais = 10
    laterais = 0
    for k, d in enumerate(dados["diques"]):
        linha = [(p[0] - CENTRO_X, p[1] - CENTRO_Y) for p in d["linha"]]
        topo_l = [(x, y, terreno(x, y) - 18) for x, y in linha]
        forte = k < principais
        prof = (lambda x, y, zt: max(min(contato_z(1, x, y) + 250, zt - 450), zt - 1250)) if forte else (lambda x, y, zt: zt - 480)
        base_l = [(x, y, prof(x, y, zt)) for x, y, zt in topo_l]
        cortina(f"dique_inferido_{k + 1}", topo_l, base_l, 62 if forte else 34, m_inf if forte else m_fraco, cols["inferido"])
        if not forte:
            continue
        mx, my = d["cx"] - CENTRO_X, d["cy"] - CENTRO_Y
        fonte = next((nm for nm in ("irati", "rio_bonito", "itarare", "reservatorio")
                      if math.hypot((mx - N_[nm]["x"]) / N_[nm]["ax"], (my - N_[nm]["y"]) / N_[nm]["ay"]) < 0.84), None)
        if fonte:
            zf = N_[fonte]["z"]
        else:
            laterais += 1
            camada = 4 if laterais % 2 else 5
            zf = (lambda c_: (lambda x, y: meio_camada(c_, x, y)))(camada)
            disco(f"hip_lateral_dique_{k + 1}", mx, my, 1500, 2100, 150, zf, m_h, H, giro=random.uniform(-0.8, 0.8))
            base_no = "itarare" if camada == 4 else "reservatorio"
            L_ = N_[base_no]
            ang = math.atan2((my - L_["y"]) / L_["ay"], (mx - L_["x"]) / L_["ax"])
            corpo_conduto("alim_dique", no(base_no, 0.7 * math.cos(ang), 0.7 * math.sin(ang), 60), (mx, my, zf(mx, my)), 210, 150, m_h, H, 1.4, (2.2, 2.2))
        # alimentadores: poucos condutos finos da base da lamina ate a fonte (nao uma parede ate o fundo)
        np_ = len(base_l)
        for q in ([0.5] if d["comp"] < 3500 else [0.22, 0.78]):
            bx, by, bz = base_l[min(int(q * np_), np_ - 1)]
            xf, yf = mx + (bx - mx) * 0.45, my + (by - my) * 0.45
            corpo_conduto("alim_pe", (xf, yf, min(zf(xf, yf), bz - 300)), (bx, by, bz + 160), 185, 120, m_h, H, 0.9, (2.0, 2.8))

    fundir(H, "sistema_hipotese", m_h, 72.0)
    hip = bpy.data.objects["sistema_hipotese"]

    # ---------------- camera, luz e os tres estados ----------------
    alvo = bpy.data.objects.new("alvo", None); sc.collection.objects.link(alvo); alvo.location = (0, 0, -3000)
    cam = bpy.data.cameras.new("cam"); cam.lens = 120; cam.clip_start = 500; cam.clip_end = 600000
    co = bpy.data.objects.new("camera", cam); sc.collection.objects.link(co)
    t = co.constraints.new("TRACK_TO"); t.target = alvo; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
    sc.camera = co

    def olhar(az_g, el_g=21, dist=166000):
        az, el = math.radians(az_g), math.radians(el_g)
        co.location = Vector(alvo.location) + Vector((dist * math.cos(el) * math.cos(az), dist * math.cos(el) * math.sin(az), dist * math.sin(el)))

    luzes = []
    for nome, forca, ang, rot in (("principal", 3.2, 8, (50, 0, 52)), ("frontal", 0.9, 30, (76, 0, 112)), ("zenital", 0.8, 20, (18, 0, 10))):
        l = bpy.data.lights.new(nome, "SUN"); l.energy = forca; l.angle = math.radians(ang)
        o = bpy.data.objects.new(nome, l); sc.collection.objects.link(o); o.rotation_euler = tuple(map(math.radians, rot))
        luzes.append((o, rot))
    w = bpy.data.worlds.new("fundo"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.82, 0.85, 0.9, 1); bg.inputs["Strength"].default_value = 0.6
    sc.render.engine = "CYCLES"; sc.cycles.samples = 52; sc.cycles.use_denoising = True
    sc.cycles.transparent_max_bounces = 48
    sc.render.resolution_x, sc.render.resolution_y = 1700, 1150
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"

    def render(nome, az, raio_x, com_hip, inferidos=True):
        # a luz acompanha a camera para o lado oposto nao ficar escuro
        for o, rot in luzes:
            o.rotation_euler = (math.radians(rot[0]), 0, math.radians(rot[2] + az + 24))
        olhar(az)
        frente = {"leste", "sul"} if -90 <= az <= 0 else {"oeste", "norte"}
        modo_faces(frente if raio_x else set())
        modo_relevo(raio_x)
        for o in cols["mapeado"].objects:
            o.hide_render = not raio_x
        for o in cols["inferido"].objects:
            o.hide_render = not (raio_x and inferidos)
        hip.hide_render = not com_hip
        sc.render.filepath = str(OUT / "previews" / f"piloto3_{nome}.png")
        bpy.ops.render.render(write_still=True)

    so = AQUI / "so_um_render.txt"
    if so.exists():
        render("3_hipotese", -32, True, True)
        return
    render("1_fechado", -32, False, False)
    render("2_raio_x", -32, True, False)
    render("3_hipotese", -32, True, True)
    render("4_lado_oposto", 148, True, True)
    render("1b_fechado_oposto", 148, False, False)
    render("3_hipotese", -32, True, True)     # deixa o .blend salvo no estado completo
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "bloco_piloto3.blend"))


main()
