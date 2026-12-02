"""Mede nas malhas quais corpos de superficie (soleiras e diques) chegam ao sistema em profundidade da MESMA classe.
Dois corpos estao ligados se as superficies se cruzam ou se um tem vertice dentro do outro.
  blender.exe --background ../bloco_piloto6.blend --python checar_ligacoes.py
Usa os corpos inteiros (sem o corte hipotetico, que interrompe o Baixo-Ti de proposito)."""
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def ilhas(o, dg):
    """Pedacos soltos de um objeto, ja avaliados (curvas e modificadores incluidos)."""
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    me.transform(o.matrix_world)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    visto, saida = set(), []
    for semente in bm.verts:
        if semente.index in visto:
            continue
        pilha, grupo = [semente], []
        visto.add(semente.index)
        while pilha:
            v = pilha.pop(); grupo.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in visto:
                    visto.add(w.index); pilha.append(w)
        pos = {v.index: i for i, v in enumerate(grupo)}
        faces = {f for v in grupo for f in v.link_faces}
        co = [v.co.copy() for v in grupo]
        if faces:
            saida.append(dict(co=co, bvh=BVHTree.FromPolygons(co, [[pos[v.index] for v in f.verts] for f in faces]),
                              mn=Vector([min(c[i] for c in co) for i in range(3)]), mx=Vector([max(c[i] for c in co) for i in range(3)])))
    bm.free(); bpy.data.meshes.remove(me)
    return saida


def dentro(p, bvh):
    """Paridade de cruzamentos de um raio (vale para malha fechada)."""
    d = Vector((0.5774, 0.5771, 0.5775)); n = 0; q = p.copy()
    for _ in range(200):
        hit = bvh.ray_cast(q, d)
        if hit[0] is None:
            break
        n += 1; q = hit[0] + d * 0.05
    return n % 2 == 1


def ligados(a, b):
    if any(a["mn"][i] > b["mx"][i] or b["mn"][i] > a["mx"][i] for i in range(3)):
        return False
    return bool(a["bvh"].overlap(b["bvh"])) or dentro(a["co"][0], b["bvh"]) or dentro(b["co"][0], a["bvh"])


def medir(ti):
    dg = bpy.context.evaluated_depsgraph_get()
    pecas = []
    for o in bpy.data.objects:
        if o.type not in ("MESH", "CURVE") or o.name.endswith("_cortado"):
            continue
        if o.name.startswith((f"soleira_mapeada_{ti}_", f"dique_inferido_{ti}_")) or o.name == f"sistema_hipotese_{ti}":
            for p in ilhas(o, dg):
                p["nome"] = o.name; pecas.append(p)
    pai = list(range(len(pecas)))

    def raiz(i):
        while pai[i] != i:
            pai[i] = pai[pai[i]]; i = pai[i]
        return i

    for i in range(len(pecas)):
        for j in range(i + 1, len(pecas)):
            if raiz(i) != raiz(j) and ligados(pecas[i], pecas[j]):
                pai[raiz(i)] = raiz(j)
    fundo = min(range(len(pecas)), key=lambda i: pecas[i]["mn"].z)             # a raiz e o ponto mais profundo
    tronco = raiz(fundo)
    superficie = sorted({p["nome"] for p in pecas if not p["nome"].startswith("sistema_")})
    soltos = [n for n in superficie if not any(raiz(i) == tronco for i, p in enumerate(pecas) if p["nome"] == n)]
    ilhas_hip = [i for i, p in enumerate(pecas) if p["nome"].startswith("sistema_") and raiz(i) != tronco]
    for tipo in ("soleira_mapeada", "dique_inferido"):
        total = [n for n in superficie if n.startswith(tipo)]
        s = [n for n in soltos if n.startswith(tipo)]
        print(f"LIGACAO {ti} {tipo}: {len(s)} de {len(total)} sem ligacao", [int(n.rsplit('_', 1)[1]) for n in s])
    print(f"LIGACAO {ti} pedacos soltos do sistema em profundidade: {len(ilhas_hip)}")
    return len(soltos)


print("LIGACAO total sem ligacao:", sum(medir(t) for t in ("alto", "baixo")))
