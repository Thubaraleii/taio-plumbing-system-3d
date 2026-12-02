"""Gera web/bloco_3d_v5.html (autonomo, exceto o three.js via CDN) a partir de web/bloco.glb e das texturas. Rodar com o venv."""
import base64
import io
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
TEX, WEB = RAIZ / "texturas", RAIZ / "web"


def uri(caminho, lado, formato="JPEG", q=86):
    im = Image.open(caminho).convert("RGB" if formato == "JPEG" else "L")
    if im.width > lado:
        im = im.resize((lado, lado), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, formato, quality=q)
    return f"data:image/{formato.lower()};base64," + base64.b64encode(b.getvalue()).decode()


nomes = ["teresina", "serra_alta", "irati", "palermo", "rio_bonito", "itarare", "embasamento", "diabasio_a", "diabasio_b"]
imgs = {n: uri(TEX / f"{n}.png", 768) for n in nomes}
imgs["superficie"] = uri(TEX / "cobertura_geologia.png", 2048, q=90)
imgs["satelite"] = uri(TEX / "cobertura_satelite.png", 2048)
imgs["mascara"] = uri(TEX / "cobertura_mascara.png", 2048, "PNG")

HTML = r"""<!DOCTYPE html>
<html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bloco 3D Taió</title>
<style>
 :root { --bg:#071729; --painel:#0C2945; --txt:#F1F5F9; --ac:#13BBE6; --cinza:#71869A; }
 * { box-sizing:border-box; }
 html,body { margin:0; height:100%; overflow:hidden; background:var(--bg); color:var(--txt); font:13px/1.4 Inter,Segoe UI,Arial,sans-serif; }
 #barra { display:flex; flex-wrap:wrap; gap:8px 18px; align-items:center; padding:9px 14px; background:var(--painel); border-bottom:2px solid var(--ac); }
 h1 { font:700 15px Montserrat,Inter,Arial,sans-serif; margin:0; } h1 b { color:var(--ac); }
 .g { display:flex; flex-wrap:wrap; gap:5px; align-items:center; }
 .g span { font-size:10px; letter-spacing:.07em; text-transform:uppercase; color:var(--cinza); margin-right:2px; }
 button { background:var(--bg); color:var(--txt); border:1px solid var(--ac); border-radius:6px; padding:5px 11px; font:inherit; font-size:12px; cursor:pointer; }
 button.on { background:var(--ac); color:var(--bg); font-weight:600; }
 #cena { position:relative; background:radial-gradient(ellipse at 50% 35%, #f6f8fb 0%, #cfd8e3 100%); }
 canvas { display:block; touch-action:none; }
 #legenda { position:absolute; left:12px; bottom:12px; background:rgba(7,23,41,.92); border:1px solid var(--ac); border-radius:8px; padding:10px 12px; max-width:min(330px, calc(100% - 24px)); }
 #legenda h2 { font-size:11px; letter-spacing:.07em; text-transform:uppercase; color:var(--ac); margin:0 0 5px; }
 .i { display:flex; gap:8px; align-items:flex-start; margin:3px 0; font-size:12px; } .i i { flex:0 0 14px; height:14px; margin-top:1px; border-radius:3px; }
 .camadas { display:grid; grid-template-columns:1fr 1fr; gap:0 12px; margin-top:6px; }
 #aviso { font-size:11px; color:#c3d0dd; margin-top:7px; border-top:1px solid #24486b; padding-top:6px; }
 #carregando { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; color:var(--bg); font-weight:600; text-align:center; padding:20px; }
 @media (max-width:700px) { .camadas, #aviso { display:none; } }
</style></head><body>
<div id="barra"><h1><b>Bloco 3D</b> — sistema intrusivo de Taió (piloto)</h1>
 <div class="g" id="estados"><span>Passo</span><button data-e="mapa">1 · Mapa</button><button data-e="baixo">2 · Baixo-Ti (1º)</button><button data-e="corta">3 · Alto-Ti corta</button></div>
 <div class="g" id="camadas"><span>Grupo</span><button data-c="alto">Alto-Ti</button><button data-c="baixo">Baixo-Ti</button><span style="margin-left:8px">Nível</span><button data-c="mapeado">Mapeado</button><button data-c="inferido">Inferido</button><button data-c="hipotese">Hipótese</button><button data-c="relevo">Relevo</button><button data-c="faces">Rochas</button></div>
 <div class="g" id="topos"><span>Topo</span><button data-t="superficie" class="on">Geologia</button><button data-t="satelite">Satélite</button></div>
 <div class="g" id="vistas"><span>Vista</span><button data-v="obliqua">Oblíqua</button><button data-v="oposta">Lado oposto</button><button data-v="lado">Perfil</button><button data-v="topo">Planta</button><button id="girar">Girar</button><button id="bleg" class="on">Legenda</button></div>
</div>
<div id="cena"><div id="carregando">Carregando o bloco…</div>
 <div id="legenda"><h2>Como ler</h2>
  <div class="i"><i style="background:#ec6c14"></i><div><b>Alto-Ti</b> · <i style="display:inline-block;width:12px;height:12px;background:#1e68c8;vertical-align:-2px"></i> <b>Baixo-Ti</b> (fontes diferentes, interpretação do autor)</div></div>
  <div class="i"><i style="background:#1e68c8;border:2px solid #fff"></i><div><b>Contorno branco:</b> corpo com amostra. Sem contorno, a classe é por associação</div></div>
  <div class="i"><i style="background:#fff;border-radius:50%;border:3px solid #222"></i><div>Amostra de geoquímica</div></div>
  <div class="i"><i style="background:#8a8f99"></i><div><b>Mapeado</b> = opaco · <b>Inferido</b> = diques rasos mais escuros · <b>Hipótese</b> = translúcido e liso</div></div>
  <div class="i"><i style="background:transparent;border:3px solid #ff2fb4;border-radius:50%"></i><div><b>Anel magenta:</b> contato de mapa entre as classes, a verificar em campo</div></div>
  <div class="camadas">
   <div class="i"><i style="background:#9ea08a"></i>Teresina</div><div class="i"><i style="background:#706e6c"></i>Serra Alta</div>
   <div class="i"><i style="background:#4a443e"></i>Irati</div><div class="i"><i style="background:#b09c70"></i>Palermo</div>
   <div class="i"><i style="background:#ccb48a"></i>Rio Bonito</div><div class="i"><i style="background:#7e766a"></i>Itararé*</div>
   <div class="i"><i style="background:#524e4c"></i>Embasamento*</div></div>
  <div id="aviso"><b>A ordem (Alto-Ti corta Baixo-Ti) é uma hipótese de trabalho, ainda sem observação que a confirme.</b> Os cortes em profundidade ocorrem entre formas esquemáticas. Modelo esquemático: a forma e a profundidade abaixo da superfície não são medidas, e a figura não serve para medir espessuras. *Esquemáticos. Texturas geradas por IA, ilustrativas.</div>
 </div></div>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.169.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const IMGS = __IMGS__, GLB = "__GLB__";
const cena = document.getElementById('cena');
const renderer = new THREE.WebGLRenderer({antialias: true, alpha: true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); cena.appendChild(renderer.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(17, 1, 2, 2000);
const ctr = new OrbitControls(camera, renderer.domElement); ctr.enableDamping = true; ctr.maxPolarAngle = Math.PI * 0.52; ctr.autoRotateSpeed = 0.9;
scene.add(new THREE.HemisphereLight(0xf4f8ff, 0x8a7e72, 2.1));
const sol = new THREE.DirectionalLight(0xfff4e6, 2.1); scene.add(sol, sol.target);
const loader = new THREE.TextureLoader();
function tex(nome, cor = true) { const t = loader.load(IMGS[nome], () => precisa = true); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (cor) t.colorSpace = THREE.SRGBColorSpace; return t; }
let precisa = true;

// material triplanar (coordenadas em km): mesmo principio do Blender, para nao esticar a textura nas malhas irregulares
function triplanar(nome, ladrilho, {faixas = 0, rampa = null, brilho = 0} = {}) {
  const m = new THREE.MeshStandardMaterial({color: 0xffffff, roughness: 0.9, side: THREE.DoubleSide});
  const u = {mapaT: {value: tex(nome)}, ladrilho: {value: ladrilho}, faixas: {value: faixas}, escuro: {value: new THREE.Color()}, claro: {value: new THREE.Color()}, brilho: {value: brilho}};
  if (rampa) { u.escuro.value.setRGB(...rampa[0]); u.claro.value.setRGB(...rampa[1]); }
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = 'varying vec3 vP; varying vec3 vN;\n' + s.vertexShader.replace('#include <fog_vertex>', '#include <fog_vertex>\n vP = (modelMatrix * vec4(transformed, 1.0)).xyz; vN = normalize(mat3(modelMatrix) * objectNormal);');
    s.fragmentShader = `varying vec3 vP; varying vec3 vN; uniform sampler2D mapaT; uniform float ladrilho, faixas, brilho; uniform vec3 escuro, claro;
      float h1(float n){ return fract(sin(n*91.17)*43758.5453); }
      float r1(float x){ float i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f); return mix(h1(i),h1(i+1.0),f); }
      vec3 corRocha(){ vec3 w = pow(abs(normalize(vN)), vec3(5.0)); w /= (w.x+w.y+w.z);
        vec3 p = vP / ladrilho;
        vec3 c = texture2D(mapaT, p.zy).rgb*w.x + texture2D(mapaT, p.xz).rgb*w.y + texture2D(mapaT, p.xy).rgb*w.z;
        ${rampa ? 'float l = dot(c, vec3(0.2126,0.7152,0.0722)); c = mix(escuro, claro, smoothstep(0.005, 0.16, l));' : ''}
        if (faixas > 0.0) c *= 1.0 + faixas*2.0*(r1(vP.y/0.17)*0.6 + r1(vP.y/0.06)*0.4 - 0.5);
        return c; }\n` + s.fragmentShader
      .replace('#include <map_fragment>', 'vec3 cr = corRocha(); diffuseColor.rgb *= cr;')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += cr * brilho;');
  };
  m.customProgramCacheKey = () => 'tri' + (rampa ? 'r' : 'n');
  return m;
}
const ROCHAS = {teresina: [2.8, .30], serra_alta: [2.8, .22], irati: [2.2, .32], palermo: [2.6, .26], rio_bonito: [3.0, .26], itarare: [4.2, .18], embasamento: [4.8, 0]};
const rocha = {}; for (const [n, [l, f]] of Object.entries(ROCHAS)) rocha[n] = triplanar(n, l, {faixas: f * 0.55});
const TINTA = {alto: [[0.22, 0.028, 0.001], [1.0, 0.30, 0.010]], baixo: [[0.002, 0.016, 0.085], [0.025, 0.25, 0.85]]};
const TINTA_INF = {alto: [[0.11, 0.012, 0.001], [0.62, 0.15, 0.006]], baixo: [[0.001, 0.008, 0.045], [0.015, 0.12, 0.46]]};
const MAT = {};
for (const ti of ['alto', 'baixo']) {
  const map = triplanar('diabasio_a', 2.1, {rampa: TINTA[ti], brilho: 0.30});
  const inf = triplanar('diabasio_b', 2.4, {rampa: TINTA_INF[ti], brilho: 0.22});
  // cada material precisa do proprio programa (a rampa muda por uniform, o codigo e o mesmo)
  const fraco = inf.clone(); fraco.onBeforeCompile = inf.onBeforeCompile; fraco.customProgramCacheKey = inf.customProgramCacheKey; fraco.transparent = true; fraco.opacity = 0.55; fraco.depthWrite = false;
  const hip = new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.45, transparent: true, opacity: 0.74, depthWrite: true});
  hip.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += vColor.rgb * 0.45;'); };
  MAT[ti] = {map, inf, fraco, hip};
}
const mContato = new THREE.MeshBasicMaterial({color: 0x140d08, side: THREE.DoubleSide});
const tSup = tex('superficie'), tSat = tex('satelite'), tMask = tex('mascara', false);
tSat.wrapS = tSat.wrapT = THREE.ClampToEdgeWrapping; tSat.flipY = false;
tSup.wrapS = tSup.wrapT = tMask.wrapS = tMask.wrapT = THREE.ClampToEdgeWrapping; tSup.flipY = tMask.flipY = false;
const relevoU = {mascara: {value: tMask}, raiox: {value: 0}};
const mRelevo = new THREE.MeshStandardMaterial({map: tSup, roughness: 0.95, side: THREE.DoubleSide});
mRelevo.onBeforeCompile = s => { Object.assign(s.uniforms, relevoU);
  s.fragmentShader = 'uniform sampler2D mascara; uniform float raiox;\n' + s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n if (raiox > 0.5) diffuseColor.a = mix(0.12, 0.93, texture2D(mascara, vMapUv).r);'); };
function copia(m) { const c = m.clone(); c.onBeforeCompile = m.onBeforeCompile; c.customProgramCacheKey = m.customProgramCacheKey; return c; }

const grupos = {mapeado: [], inferido: [], hipotese: [], relevo: [], faces: [], contatos: []};
const mAnel = new THREE.MeshBasicMaterial({color: 0xff2fb4});
const FACES = {leste: new THREE.Vector3(1,0,0), oeste: new THREE.Vector3(-1,0,0), sul: new THREE.Vector3(0,0,1), norte: new THREE.Vector3(0,0,-1)};
const malhasFace = []; let relevo = null;
const caixa = new THREE.Box3(), centro = new THREE.Vector3(), meia = new THREE.Vector3();
function classificar(o) {
  const n = o.name;
  const face = Object.keys(FACES).find(f => n.startsWith(f + '_'));
  if (face) {
    const contato = n.includes('_contato_');
    const chave = Object.keys(ROCHAS).find(k => n.startsWith(face + '_' + k));
    const base = contato ? mContato : rocha[chave];
    const fant = copia(base); fant.transparent = true; fant.opacity = contato ? 0.38 : 0.05; fant.depthWrite = false;
    o.material = base; malhasFace.push({o, face, base, fant}); grupos.faces.push(o);
  } else if (n.startsWith('topografia')) { o.material = mRelevo; relevo = o; grupos.relevo.push(o); }
  else if (n.startsWith('contato_verificar')) { o.material = mAnel; grupos.contatos.push(o); }
  else if (n.startsWith('chao')) { o.material = rocha.embasamento; grupos.faces.push(o); }
  else {
    const ti = n.includes('_alto') ? 'alto' : (n.includes('_baixo') ? 'baixo' : null);
    if (!ti) { o.visible = false; return; }
    o.userData.ti = ti;
    if (ti === 'baixo' && !n.startsWith('soleira_mapeada')) o.userData.corte = n.endsWith('_cortado') ? 'cortado' : 'inteiro';
    if (n.startsWith('soleira_mapeada')) { o.material = MAT[ti].map; grupos.mapeado.push(o); }
    else if (n.startsWith('dique_inferido')) { const nm = (o.material && o.material.name) || ''; o.material = nm.includes('secundario') ? MAT[ti].fraco : MAT[ti].inf; grupos.inferido.push(o); }
    else if (n.startsWith('sistema_hipotese')) { o.material = MAT[ti].hip; o.renderOrder = 1; grupos.hipotese.push(o); }
    else o.visible = false;
  }
}
const visivel = {alto: true, baixo: true, mapeado: true, inferido: true, hipotese: true, relevo: true, faces: true};
let raioX = true;
function aplicar() {
  const corta = visivel.alto && visivel.baixo;
  for (const [g, lista] of Object.entries(grupos)) lista.forEach(o => {
    if (g === 'contatos') { o.visible = raioX && visivel.alto; return; }
    o.visible = visivel[g] && (!o.userData.ti || visivel[o.userData.ti]) && (!o.userData.corte || (o.userData.corte === 'cortado') === corta);
  });
  relevoU.raiox.value = raioX ? 1 : 0;
  if (mRelevo.transparent !== raioX) { mRelevo.transparent = raioX; mRelevo.depthWrite = !raioX; mRelevo.needsUpdate = true; }
  if (relevo) relevo.renderOrder = raioX ? 2 : 0;
  document.querySelectorAll('#camadas button').forEach(b => b.classList.toggle('on', visivel[b.dataset.c]));
  precisa = true;
}
function estado(e) {
  raioX = e !== 'mapa';
  Object.assign(visivel, {alto: e !== 'baixo', baixo: true, mapeado: raioX, inferido: raioX, hipotese: raioX, relevo: true, faces: true});
  document.querySelectorAll('#estados button').forEach(b => b.classList.toggle('on', b.dataset.e === e));
  aplicar();
}
// no raio-x, ficam transparentes as faces voltadas para a camera; as de tras continuam servindo de fundo
const v = new THREE.Vector3();
function faces() {
  const ext = {leste: meia.x, oeste: meia.x, sul: meia.z, norte: meia.z};
  for (const f of malhasFace) {
    v.copy(centro).addScaledVector(FACES[f.face], ext[f.face]);
    const deFrente = v.subVectors(camera.position, v).dot(FACES[f.face]) > 0;
    const m = (raioX && deFrente) ? f.fant : f.base;
    if (f.o.material !== m) { f.o.material = m; f.o.renderOrder = m === f.fant ? 3 : 0; }
  }
}
function vista(nome) {
  const [az, el] = {obliqua: [-32, 21], oposta: [148, 21], lado: [0, 3], topo: [-90, 89]}[nome];
  const a = az * Math.PI / 180, e = el * Math.PI / 180, aspecto = Math.max(camera.aspect, 0.4);
  const d = meia.length() * 2 / (2 * Math.tan(camera.fov * Math.PI / 360)) * Math.max(1, 1.45 / aspecto) * 0.82;
  // azimute no referencial do mapa (0 = leste, -90 = sul); no three: x = leste, -z = norte
  camera.position.set(centro.x + d * Math.cos(e) * Math.cos(a), centro.y + d * Math.sin(e), centro.z - d * Math.cos(e) * Math.sin(a));
  ctr.target.copy(centro); ctr.update(); precisa = true;
}
function tamanho() {
  const h = innerHeight - document.getElementById('barra').offsetHeight;
  cena.style.height = h + 'px'; renderer.setSize(cena.clientWidth, h); camera.aspect = cena.clientWidth / h; camera.updateProjectionMatrix(); precisa = true;
}
addEventListener('resize', tamanho); tamanho();
const bin = Uint8Array.from(atob(GLB), c => c.charCodeAt(0));
new GLTFLoader().parse(bin.buffer, '', g => {
  const modelo = g.scene; modelo.scale.setScalar(0.001); scene.add(modelo); modelo.updateMatrixWorld(true);
  const malhas = []; modelo.traverse(o => { if (o.isMesh) malhas.push(o); });
  for (const o of malhas) {
    if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
    if (o.name.startsWith('chao')) caixa.expandByObject(o);
    classificar(o);
  }
  grupos.faces.forEach(o => caixa.expandByObject(o));
  caixa.getCenter(centro); caixa.getSize(meia).multiplyScalar(0.5);
  document.getElementById('carregando').remove();
  estado('corta'); vista('obliqua');
  window.__bloco = {grupos, malhasFace, estado, vista};
}, err => { document.getElementById('carregando').textContent = 'Falha ao carregar o modelo: ' + err; });
document.querySelectorAll('#estados button').forEach(b => b.onclick = () => estado(b.dataset.e));
document.querySelectorAll('#camadas button').forEach(b => b.onclick = () => { visivel[b.dataset.c] = !visivel[b.dataset.c]; aplicar(); });
document.querySelectorAll('#vistas button[data-v]').forEach(b => b.onclick = () => vista(b.dataset.v));
document.querySelectorAll('#topos button').forEach(b => b.onclick = () => { mRelevo.map = b.dataset.t === 'satelite' ? tSat : tSup; mRelevo.needsUpdate = true; document.querySelectorAll('#topos button').forEach(x => x.classList.toggle('on', x === b)); precisa = true; });
const bg = document.getElementById('girar'); bg.onclick = () => { ctr.autoRotate = !ctr.autoRotate; bg.classList.toggle('on', ctr.autoRotate); precisa = true; };
const bl = document.getElementById('bleg'), lg = document.getElementById('legenda'); const verLeg = v => { lg.style.display = v ? '' : 'none'; bl.classList.toggle('on', v); }; bl.onclick = () => verLeg(lg.style.display === 'none'); if (innerWidth < 900) verLeg(false);
ctr.addEventListener('change', () => precisa = true);
renderer.setAnimationLoop(() => {
  ctr.update();
  if (!precisa && !ctr.autoRotate) return;
  precisa = false; faces();
  sol.position.copy(camera.position).applyAxisAngle(new THREE.Vector3(0,1,0), -0.6); sol.position.y += 60; sol.target.position.copy(centro);
  renderer.render(scene, camera);
});
</script></body></html>
"""

import json
pagina = HTML.replace("__IMGS__", json.dumps(imgs)).replace("__GLB__", base64.b64encode((WEB / "bloco5.glb").read_bytes()).decode())
(WEB / "bloco_3d_v5.html").write_text(pagina, encoding="utf-8")
print("web/bloco_3d_v5.html", round((WEB / "bloco_3d_v5.html").stat().st_size / 1e6, 1), "MB")
