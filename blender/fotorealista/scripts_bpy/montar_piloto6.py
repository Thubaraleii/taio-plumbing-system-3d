"""PILOTO 5: piloto 4 + ORDEM HIPOTETICA (Alto-Ti corta Baixo-Ti). E hipotese de trabalho do autor,
ainda sem observacao de campo que a confirme. O Baixo-Ti aparece inteiro no passo 2 e interrompido no passo 3.
Os cortes em profundidade ocorrem onde as formas ESQUEMATICAS se cruzam: mostram a regra, nao um local medido.
Aneis magenta = 6 contatos de mapa entre as classes (texturas/contatos_ti.json), a verificar.
PILOTO 6: todo corpo de superficie passa a ter um caminho ate o sistema da PROPRIA classe. Os que estavam soltos ganham um
conduto fino ate o ponto ligado mais proximo e mais fundo. Esses condutos sao esquematicos (camada Hipotese).
Gerado a partir de montar_piloto5.py."""
import json
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, noise

AQUI = Path(__file__).resolve().parent
exec(compile((AQUI / "montar_piloto3.py").read_text(encoding="utf-8").rsplit("\nmain()", 1)[0], "montar_piloto3.py", "exec"))

TINTA = {"alto": ((0.22, 0.028, 0.001, 1), (1.0, 0.30, 0.010, 1)), "baixo": ((0.002, 0.016, 0.085, 1), (0.025, 0.25, 0.85, 1))}
TINTA_INF = {"alto": ((0.11, 0.012, 0.001, 1), (0.62, 0.15, 0.006, 1)), "baixo": ((0.001, 0.008, 0.045, 1), (0.015, 0.12, 0.46, 1))}
HIP = {"alto": [(0.78, 0.17, 0.006, 1), (1.0, 0.36, 0.015, 1), (1.0, 0.66, 0.14, 1)],
       "baixo": [(0.006, 0.055, 0.30, 1), (0.022, 0.20, 0.72, 1), (0.22, 0.55, 1.0, 1)]}
PASSOS_RENDER = [("1_mapa", -32, set()), ("2_baixo", -32, {"baixo"}), ("3_alto_corta", -32, {"alto", "baixo"}),
                 ("4_oposto", 148, {"alto", "baixo"})]
FOLGA = 230.0                      # metros: largura da interrupcao (exagerada para ser legivel na escala do bloco)
ESCALA = {"alto": 1.0, "baixo": 0.82}
NIVEIS = [("reservatorio", 6, 0, -300, 4700, 6600, 470), ("itarare", 5, -500, 500, 3500, 4600, 270),
          ("rio_bonito", 4, 600, -700, 2800, 3600, 240), ("irati", 2, -200, 400, 2100, 2700, 190)]


def na_camada(k, extra=0.0):
    return lambda x, y: meio_camada(k, x, y) + extra


exec(compile((AQUI / "checar_ligacoes.py").read_text(encoding="utf-8").split("\ndef medir(")[0], "checar_ligacoes.py", "exec"))


def ligar_soltos(ti, H, m_h):
    """Acrescenta um conduto para cada grupo de corpos que nao chega a raiz; cada conduto novo pode receber os seguintes."""
    dg = bpy.context.evaluated_depsgraph_get()
    pecas = []

    def juntar(o, hip):
        primeiro = len(pecas)
        for p in ilhas(o, dg):
            p["nome"] = o.name; p["hip"] = hip; p["pai"] = len(pecas); pecas.append(p)
            i = len(pecas) - 1
            if o.type == "CURVE" and i > primeiro:           # tubo e tampas de um conduto sao um corpo so
                unir(i, primeiro)
            for j in range(i):
                if ligados(pecas[i], pecas[j]):
                    unir(i, j)

    def unir(i, j):
        if raiz(i) != raiz(j):
            pecas[raiz(i)]["pai"] = raiz(j)

    def raiz(i):
        while pecas[i]["pai"] != i:
            pecas[i]["pai"] = pecas[pecas[i]["pai"]]["pai"]; i = pecas[i]["pai"]
        return i

    for o in bpy.data.objects:
        if o.name.startswith((f"soleira_mapeada_{ti}_", f"dique_inferido_{ti}_")):
            juntar(o, False)
    for o in list(H.objects):
        juntar(o, True)
    novos = 0
    while True:
        tronco = raiz(min(range(len(pecas)), key=lambda i: pecas[i]["mn"].z))
        soltos = [i for i, p in enumerate(pecas) if not p["hip"] and raiz(i) != tronco]
        if not soltos:
            break
        alvos = np.array([c for i, p in enumerate(pecas) if p["hip"] and raiz(i) == tronco for c in p["co"]])[::3]
        melhor = None
        for i in soltos:
            co = np.array(pecas[i]["co"])
            base = co[co[:, 2] <= np.median(co[:, 2])]
            base = base[::max(len(base) // 150, 1)]
            for s in base:
                fundo = alvos[alvos[:, 2] < s[2] - 300]
                if not len(fundo):
                    continue
                d = fundo - s
                custo = np.hypot(d[:, 0], d[:, 1]) + 0.35 * np.abs(d[:, 2])       # prefere subir a andar de lado
                k = int(custo.argmin())
                if melhor is None or custo[k] < melhor[0]:
                    melhor = (custo[k], i, Vector(fundo[k]), Vector(s))
        assert melhor, f"sem ponto de ligacao para {[pecas[i]['nome'] for i in soltos]}"
        _, i, a, b = melhor
        novos += 1
        ob = corpo_conduto(f"ligacao_{ti}_{novos}", a, b + Vector((0, 0, 90)), 135, 105, m_h, H, 0.6, (1.5, 1.9))
        dg = bpy.context.evaluated_depsgraph_get()
        antes = len(pecas)
        juntar(ob, True)
        # por construcao o conduto vai de um ponto do sistema ate o corpo; checar_ligacoes.py confere na malha final
        unir(antes, tronco)
        unir(i, tronco)
        print(f"ligacao {ti} {novos}: {pecas[i]['nome']} | extensao {(b - a).length:.0f} m")
    print(f"sistema {ti}: {novos} condutos de ligacao acrescentados")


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

    # ---------------- rochas e quatro faces ----------------
    par = {"teresina": (2800, 0.9, 1.0, 0.42), "serra_alta": (2800, 0.85, 1.0, 0.32), "irati": (2200, 0.75, 1.0, 0.45),
           "palermo": (2600, 0.9, 1.0, 0.36), "rio_bonito": (3000, 0.92, 1.0, 0.36), "itarare": (4200, 0.9, 1.0, 0.26), "embasamento": (4800, 0.82, 1.2, 0.0)}
    mats = {nm: mat_rocha("m_" + nm, nm, a, b, relevo=c, faixas=d) for nm, (a, b, c, d) in par.items()}
    contato = bpy.data.materials.new("contato"); contato.use_nodes = True
    b_ = contato.node_tree.nodes["Principled BSDF"]; b_.inputs["Base Color"].default_value = (0.018, 0.012, 0.008, 1); b_.inputs["Roughness"].default_value = 1.0
    perfis = {
        "leste": ([(grade[i][-1][1] - CENTRO_Y, tz(grade[i][-1][2])) for i in range(n)], lambda s: (xs1, s), (1, 0)),
        "oeste": ([(grade[i][0][1] - CENTRO_Y, tz(grade[i][0][2])) for i in range(n)], lambda s: (xs0, s), (-1, 0)),
        "sul": ([(grade[0][j][0] - CENTRO_X, tz(grade[0][j][2])) for j in range(n)], lambda s: (s, ys0), (0, -1)),
        "norte": ([(grade[-1][j][0] - CENTRO_X, tz(grade[-1][j][2])) for j in range(n)], lambda s: (s, ys1), (0, 1)),
    }
    cols_face = {}
    for nome in FACES:
        c = bpy.data.collections.new(f"face_{nome}"); sc.collection.children.link(c); cols_face[nome] = c
        perfil, xy, nor = perfis[nome]
        face4(nome, perfil, xy, nor, mats, contato, c)
    fantasmas = {m.name: fantasma(m, m.name + "_fantasma", 0.045) for m in mats.values()}
    fantasmas[contato.name] = fantasma(contato, "contato_fantasma", 0.40)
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

    # ---------------- topo = cobertura do projeto ----------------
    verts = [(p[0] - CENTRO_X, p[1] - CENTRO_Y, tz(p[2])) for r in grade for p in r]
    uvs = [(idx[j] / (N - 1), idx[i] / (N - 1)) for i in range(n) for j in range(n)]
    fcs = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
    mr = bpy.data.materials.new("relevo"); mr.use_nodes = True
    nt = mr.node_tree; bs = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(str(TEX / "cobertura_geologia.png")); tx.extension = "EXTEND"
    mk = nt.nodes.new("ShaderNodeTexImage"); mk.image = bpy.data.images.load(str(TEX / "cobertura_mascara.png")); mk.extension = "EXTEND"
    mk.image.colorspace_settings.name = "Non-Color"
    rg = nt.nodes.new("ShaderNodeMapRange"); rg.inputs["To Min"].default_value = 1.0; rg.inputs["To Max"].default_value = 1.0
    nt.links.new(mk.outputs["Color"], rg.inputs["Value"]); nt.links.new(rg.outputs["Result"], bs.inputs["Alpha"])
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.95
    topo = novo_obj("topografia_mapeada", verts, fcs, mr, suave=True)
    uv = topo.data.uv_layers.new(name="UVMap")
    for poly in topo.data.polygons:
        for li in poly.loop_indices:
            uv.data[li].uv = uvs[topo.data.loops[li].vertex_index]

    mats_ti, cols = {}, {}
    for ti in ("alto", "baixo"):
        m_map = mat_rocha(f"magma_mapeado_{ti}", "diabasio_a", 2100, 0.42, relevo=1.0, tinta=TINTA[ti], brilho=0.30)
        m_inf = mat_rocha(f"magma_inferido_{ti}", "diabasio_b", 2400, 0.55, relevo=0.9, tinta=TINTA_INF[ti], brilho=0.20)
        m_fraco = fantasma(m_inf, f"magma_inferido_{ti}_secundario", 0.55)
        m_h = mat_hip(); m_h.name = f"hipotese_{ti}"
        elementos = next(nd for nd in m_h.node_tree.nodes if nd.type == "VALTORGB").color_ramp.elements
        for el, c in zip(elementos, HIP[ti]):
            el.color = c
        mats_ti[ti] = (m_map, m_inf, m_fraco, m_h)
        for nivel in ("mapeado", "inferido", "hipotese"):
            c = bpy.data.collections.new(f"{nivel}_{ti}"); sc.collection.children.link(c); cols[(nivel, ti)] = c

    dados = json.loads((TEX / "corpos_planta4.json").read_text(encoding="utf-8"))

    # ================= um sistema por classe, sem nenhuma ligacao entre eles =================
    def sistema(ti):
        m_map, m_inf, m_fraco, m_h = mats_ti[ti]
        escala = ESCALA[ti]
        H = cols[("hipotese", ti)]
        classe = {"alto": "Alto", "baixo": "Baixo"}[ti]
        resumo = []
        for k, s in enumerate([s for s in dados["soleiras"] if s["ti"] == classe]):
            pts = [(p[0] - CENTRO_X, p[1] - CENTRO_Y, p[2]) for p in s["v"]]
            nv_ = len(pts)
            topo_v = [(x, y, terreno(x, y) - 14) for x, y, _ in pts]
            base_v = []
            for (x, y, d), (_, _, zt) in zip(pts, topo_v):
                esp = 60 + 430 * d ** 0.6 * (1 + 0.25 * noise.noise(Vector((x / 1500.0, y / 1500.0, k))))
                base_v.append((x, y, max(zt - esp, min(contato_z(0, x, y) + 25, zt - 60))))
            arestas, faces_ = {}, []
            for a, b, c in s["t"]:
                faces_.append((a, b, c)); faces_.append((a + nv_, c + nv_, b + nv_))
                for e in ((a, b), (b, c), (c, a)):
                    arestas[tuple(sorted(e))] = arestas.get(tuple(sorted(e)), 0) + 1
            faces_ += [(a, b, b + nv_, a + nv_) for (a, b), q in arestas.items() if q == 1]
            novo_obj(f"soleira_mapeada_{ti}_{k + 1}", topo_v + base_v, faces_, m_map, cols[("mapeado", ti)])
            cx, cy = s["cx"] - CENTRO_X, s["cy"] - CENTRO_Y
            i_ = min(range(nv_), key=lambda i: (pts[i][0] - cx) ** 2 + (pts[i][1] - cy) ** 2 - 4e5 * pts[i][2])
            resumo.append(dict(area=s["area"], x=pts[i_][0], y=pts[i_][1], z=base_v[i_][2]))
        soma = sum(r["area"] for r in resumo)
        xa = sum(r["x"] * r["area"] for r in resumo) / soma          # eixo = centro de area das soleiras da classe
        ya = sum(r["y"] * r["area"] for r in resumo) / soma
        print(f"sistema {ti}: eixo em E {xa + CENTRO_X:.0f} N {ya + CENTRO_Y:.0f}")

        N_ = {}
        for nome, k, dx, dy, ax, ay, esp in NIVEIS:
            zf = na_camada(k, -150 if k == 6 else 0)
            disco(f"hip_{ti}_{nome}", xa + dx * escala, ya + dy * escala, ax * escala, ay * escala, esp, zf, m_h, H, giro=random.uniform(-0.25, 0.25))
            N_[nome] = dict(x=xa + dx * escala, y=ya + dy * escala, ax=ax * escala, ay=ay * escala, z=zf)

        def no(nivel, fx=0.0, fy=0.0, dz=0.0):
            L_ = N_[nivel]
            x = min(max(L_["x"] + fx * L_["ax"], xs0 + 600), xs1 - 600); y = min(max(L_["y"] + fy * L_["ay"], ys0 + 600), ys1 - 600)
            return (x, y, L_["z"](x, y) + dz)

        def dentro_de(nivel, x, y):
            L_ = N_[nivel]
            return math.hypot((x - L_["x"]) / L_["ax"], (y - L_["y"]) / L_["ay"])

        corpo_conduto(f"raiz_{ti}", (xa, ya - 400, FUNDOS[-1] + 300), no("reservatorio"), 300 * escala, 480 * escala, m_h, H, 0.6, (1.0, 2.0))
        cadeia = ["reservatorio", "itarare", "rio_bonito", "irati"]
        desvio = [(0.05, -0.04), (-0.12, 0.10), (0.10, -0.08), (-0.04, 0.05)]
        for i in range(3):
            corpo_conduto(f"tronco_{ti}_{i + 1}", no(cadeia[i], *desvio[i], 90), no(cadeia[i + 1], *desvio[i + 1]),
                          (470 - 80 * i) * escala, (390 - 80 * i) * escala, m_h, H, 1.5, (1.8, 2.2))
            for fx, fy in ((0.55, 0.40), (-0.45, -0.55)):
                corpo_conduto(f"ramo_{ti}", no(cadeia[i], fx * 0.8, fy * 0.8, 70), no(cadeia[i + 1], fx * 0.75, fy * 0.75), 160, 125, m_h, H, 1.3, (2.3, 2.5))

        def alimentar_de_baixo(x, y, camada, raio, nome_disco):
            """Soleira lateral esquematica sob (x, y), ligada ao nivel mais profundo do MESMO sistema."""
            zl = na_camada(camada)
            disco(nome_disco, x, y, raio, raio * 1.3, 150, zl, m_h, H, giro=random.uniform(-0.8, 0.8))
            base_no = "itarare" if camada == 4 else ("rio_bonito" if camada == 3 else "reservatorio")
            L_ = N_[base_no]
            ang = math.atan2((y - L_["y"]) / L_["ay"], (x - L_["x"]) / L_["ax"])
            corpo_conduto(f"alim_lateral_{ti}", no(base_no, 0.7 * math.cos(ang), 0.7 * math.sin(ang), 60), (x, y, zl(x, y)), 200, 150, m_h, H, 1.4, (2.2, 2.2))
            return zl

        for k, r in enumerate(sorted(resumo, key=lambda r: -r["area"])[:3]):
            if dentro_de("irati", r["x"], r["y"]) <= 0.9:
                zf = N_["irati"]["z"]
            else:
                zf = alimentar_de_baixo(r["x"], r["y"], 3, 1500, f"hip_{ti}_lateral_soleira_{k}")
            corpo_conduto(f"alim_soleira_{ti}", (r["x"], r["y"], zf(r["x"], r["y"]) + 50), (r["x"], r["y"], r["z"] - 20), 165, 120, m_h, H, 1.3, (2.3, 2.3))

        laterais = 0
        for k, d in enumerate([d for d in dados["diques"] if d["ti"] == classe]):
            linha = [(p[0] - CENTRO_X, p[1] - CENTRO_Y) for p in d["linha"]]
            topo_l = [(x, y, terreno(x, y) - 18) for x, y in linha]
            forte = k < 6
            if forte:
                base_l = [(x, y, max(min(contato_z(1, x, y) + 250, zt - 450), zt - 1250)) for x, y, zt in topo_l]
            else:
                base_l = [(x, y, zt - 480) for x, y, zt in topo_l]
            cortina(f"dique_inferido_{ti}_{k + 1}", topo_l, base_l, 62 if forte else 34, m_inf if forte else m_fraco, cols[("inferido", ti)])
            if not forte:
                continue
            mx, my = d["cx"] - CENTRO_X, d["cy"] - CENTRO_Y
            fonte = next((nm for nm in ("irati", "rio_bonito", "itarare", "reservatorio") if dentro_de(nm, mx, my) < 0.84), None)
            if fonte:
                zf = N_[fonte]["z"]
            else:
                laterais += 1
                zf = alimentar_de_baixo(mx, my, 4 if laterais % 2 else 5, 1300, f"hip_{ti}_lateral_dique_{k}")
            np_ = len(base_l)
            for q in ([0.5] if d["comp"] < 3500 else [0.22, 0.78]):
                bx, by, bz = base_l[min(int(q * np_), np_ - 1)]
                xf, yf = mx + (bx - mx) * 0.45, my + (by - my) * 0.45
                corpo_conduto(f"alim_pe_{ti}", (xf, yf, min(zf(xf, yf), bz - 300)), (bx, by, bz + 160), 170, 112, m_h, H, 0.9, (2.0, 2.8))

    sistema("alto")
    sistema("baixo")

    # ---------------- liga os corpos soltos (so depois dos dois sistemas, para nao mudar o resto da geometria) ----------------
    for ti in ("alto", "baixo"):
        m_h = mats_ti[ti][3]; H = cols[("hipotese", ti)]
        ligar_soltos(ti, H, m_h)
        fundir(H, f"sistema_hipotese_{ti}", m_h, 74.0)

    # ---------------- corte hipotetico: o Alto-Ti interrompe o Baixo-Ti ----------------
    def ativar(o):
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o

    def aplicar_mods(o):
        ativar(o)
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)

    def copia(o, nome, col):
        c = o.copy(); c.data = o.data.copy(); c.name = nome; col.objects.link(c); return c

    tmp = bpy.data.collections.new("cortador"); sc.collection.children.link(tmp)
    pecas = []
    for nivel in ("hipotese", "inferido"):
        for o in list(cols[(nivel, "alto")].objects):
            c = copia(o, "c_" + o.name, tmp); aplicar_mods(c); pecas.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in pecas:
        c.select_set(True)
    bpy.context.view_layer.objects.active = pecas[0]; bpy.ops.object.join()
    cortador = bpy.context.view_layer.objects.active; cortador.name = "cortador_alto"
    d = cortador.modifiers.new("engorda", "DISPLACE"); d.mid_level = 0.0; d.strength = FOLGA
    r = cortador.modifiers.new("solido", "REMESH"); r.mode = "VOXEL"; r.voxel_size = 80.0
    aplicar_mods(cortador)

    for nivel in ("hipotese", "inferido"):
        col_c = bpy.data.collections.new(f"{nivel}_baixo_cortado"); sc.collection.children.link(col_c); cols[(nivel, "cortado")] = col_c
        mudou = vazios = 0
        for o in list(cols[(nivel, "baixo")].objects):
            c = copia(o, o.name + "_cortado", col_c); aplicar_mods(c)
            antes = len(c.data.polygons)
            m = c.modifiers.new("corte", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = cortador; m.solver = "EXACT"
            aplicar_mods(c)
            mudou += len(c.data.polygons) != antes
            vazios += len(c.data.polygons) == 0
        print(f"corte {nivel}: {mudou} de {len(col_c.objects)} objetos alterados | {vazios} ficaram vazios")
    bpy.data.objects.remove(cortador)

    # aneis nos contatos de mapa entre as classes (a verificar em campo)
    anel = bpy.data.materials.new("contato_a_verificar"); anel.use_nodes = True
    ab = anel.node_tree.nodes["Principled BSDF"]
    ab.inputs["Base Color"].default_value = (0.85, 0.0, 0.45, 1)
    ab.inputs["Emission Color"].default_value = (0.85, 0.0, 0.45, 1); ab.inputs["Emission Strength"].default_value = 1.0
    aneis = bpy.data.collections.new("contatos"); sc.collection.children.link(aneis)
    for c in json.loads((TEX / "contatos_ti.json").read_text(encoding="utf-8")):
        x, y = c["e"] - CENTRO_X, c["n"] - CENTRO_Y
        bpy.ops.mesh.primitive_torus_add(major_radius=620, minor_radius=95, location=(x, y, terreno(x, y) + 160))
        o = bpy.context.object; o.name = f"contato_verificar_{c['id']}"; o.data.materials.append(anel)
        for dono in list(o.users_collection):
            dono.objects.unlink(o)
        aneis.objects.link(o)

    # ---------------- camera, luz e passos ----------------
    alvo = bpy.data.objects.new("alvo", None); sc.collection.objects.link(alvo); alvo.location = (0, 0, -3000)
    cam = bpy.data.cameras.new("cam"); cam.lens = 120; cam.clip_start = 500; cam.clip_end = 600000
    co = bpy.data.objects.new("camera", cam); sc.collection.objects.link(co)
    t = co.constraints.new("TRACK_TO"); t.target = alvo; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
    sc.camera = co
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

    so = AQUI / "so_um_render.txt"
    lista = [PASSOS_RENDER[2]] if so.exists() else PASSOS_RENDER + [PASSOS_RENDER[2]]    # termina no estado completo
    for nome, az, ativos in lista:
        for o, rot in luzes:
            o.rotation_euler = (math.radians(rot[0]), 0, math.radians(rot[2] + az + 24))
        a_, e_ = math.radians(az), math.radians(24)
        co.location = Vector(alvo.location) + Vector((166000 * math.cos(e_) * math.cos(a_), 166000 * math.cos(e_) * math.sin(a_), 166000 * math.sin(e_)))
        raio_x = bool(ativos)
        modo_faces(({"leste", "sul"} if -90 <= az <= 0 else {"oeste", "norte"}) if raio_x else set())
        rg.inputs["To Min"].default_value = 0.13 if raio_x else 1.0
        rg.inputs["To Max"].default_value = 0.92 if raio_x else 1.0
        corta = {"alto", "baixo"} <= ativos
        for (nivel, ti), c in cols.items():
            if ti == "cortado":
                ver = corta
            elif ti == "baixo" and nivel != "mapeado":
                ver = "baixo" in ativos and not corta
            else:
                ver = raio_x and ti in ativos
            for o in c.objects:
                o.hide_render = not ver
        for o in aneis.objects:
            o.hide_render = "alto" not in ativos
        sc.render.filepath = str(OUT / "previews" / f"piloto6_{nome}.png")
        bpy.ops.render.render(write_still=True)
    if not so.exists():
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "bloco_piloto6.blend"))


main()
