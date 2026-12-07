"""Monta o produto publicavel do bloco (card "Modelo Plumbing System") nas duas linhas, a partir de web/bloco_3d_v6.html.
  python montar_publicacao.py   (depois de montar_web6.py)
Saidas: 4_GIT_TPS/plumb3d/ (linha TPS) e 4_GIT_TPS/_publicar_original/plumbing3d/ (linha original). Nao faz commit nem push."""
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MESTRADO = AQUI.parents[3]
TPS = MESTRADO / "4_GIT_TPS"
I18N = TPS / "_i18n"
sys.path.insert(0, str(I18N))
import tps_i18n  # noqa: E402

ARQ = "modelo_plumbing_system.html"
LINHAS = {
    "tps": dict(pasta=TPS / "plumb3d", hub=tps_i18n.HUB_TPS, acc="#13BBE6", cores={}, assets=TPS / "mod3d" / "assets"),
    "original": dict(pasta=TPS / "_publicar_original" / "plumbing3d", hub=tps_i18n.HUB_ORIGINAL, acc="#9B6BFF",
                     cores={"#071729": "#1B1F2E", "#0C2945": "#262B3D", "#13BBE6": "#9B6BFF", "rgba(7,23,41,.92)": "rgba(27,31,46,.92)",
                            "#24486b": "#3d4260"}, assets=None),
}


def trocar(s, a, b):
    assert s.count(a) == 1, (a[:80], s.count(a))
    return s.replace(a, b)


base = (AQUI.parent / "web" / "bloco_3d_v6.html").read_text(encoding="utf-8")
for nome, cfg in LINHAS.items():
    s = trocar(base, "<title>Bloco 3D Taió</title>",
               "<title>Modelo Plumbing System — Taió</title>\n" + ('<link rel="icon" type="image/png" href="assets/favicon.png">\n' if cfg["assets"] else ""))
    s = trocar(s, "<h1><b>Bloco 3D</b> — sistema intrusivo de Taió (piloto)</h1>", "<h1><b>Modelo Plumbing System</b> — Taió</h1>")
    s = trocar(s, ' <div class="g" id="estados">', ' <div id="tps-slot"></div>\n <div class="g" id="estados">')
    s = trocar(s, " #carregando {", " #tps-slot { order:9; margin-left:auto; }\n #carregando {")
    for a, b in cfg["cores"].items():
        s = s.replace(a, b)
    # a barra muda de altura com os botoes e com o idioma: reajusta a cena
    s = trocar(s, "</body>", "<script>(function(){function r(){window.dispatchEvent(new Event('resize'));}"
               "window.addEventListener('tps-lang',function(){setTimeout(r,60);});window.addEventListener('load',function(){setTimeout(r,300);});})();</script></body>")
    pasta = cfg["pasta"]
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / ARQ
    destino.write_text(s, encoding="utf-8")
    tps_i18n.injetar(destino, hub=cfg["hub"], acc=cfg["acc"], anchor="#tps-slot")
    (pasta / "index.html").write_text('<!doctype html>\n<html lang="pt-BR"><head><meta charset="utf-8"><title>Modelo Plumbing System</title>\n'
                                      f'<meta http-equiv="refresh" content="0; url={ARQ}"></head>\n<body><a href="{ARQ}">Abrir o modelo</a></body></html>\n', encoding="utf-8")
    shutil.copy2(TPS / "mod3d" / "LICENSE", pasta / "LICENSE")
    if cfg["assets"]:
        shutil.copytree(cfg["assets"], pasta / "assets", dirs_exist_ok=True)
    print(f"{nome}: {destino} ({destino.stat().st_size / 1e6:.1f} MB)")
