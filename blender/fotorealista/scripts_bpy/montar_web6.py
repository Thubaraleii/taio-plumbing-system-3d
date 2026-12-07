"""Gera web/bloco_3d_v6.html (autonomo, exceto o three.js via CDN) a partir de web/bloco6.glb e das texturas. Rodar com o venv."""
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
imgs["base_geo"] = uri(TEX / "cobertura_base_geologia.png", 2048, q=90)
imgs["base_sat"] = uri(TEX / "cobertura_base_satelite.png", 2048)
_c = Image.open(TEX / "cobertura_classes.png").resize((2048, 2048), Image.LANCZOS); _b = io.BytesIO(); _c.save(_b, "PNG", optimize=True)
imgs["classes"] = "data:image/png;base64," + base64.b64encode(_b.getvalue()).decode()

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
 #pos { width:130px; accent-color:var(--ac); } input:disabled, button:disabled { opacity:.4; cursor:default; }
 #avisocorte { display:none; position:absolute; right:12px; bottom:12px; max-width:min(300px, calc(100% - 24px)); background:rgba(7,23,41,.92); border:1px solid var(--ac); border-radius:8px; padding:8px 11px; font-size:11px; color:#c3d0dd; }
 #carregando { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; color:var(--bg); font-weight:600; text-align:center; padding:20px; }
 @media (max-width:700px) { .camadas, #aviso { display:none; } }
</style></head><body>
<div id="barra"><h1><b>Bloco 3D</b> — sistema intrusivo de Taió (piloto)</h1>
 <div class="g" id="estados"><span>Passo</span><button data-e="mapa">1 · Mapa</button><button data-e="baixo">2 · Baixo-Ti (1º)</button><button data-e="corta">3 · Alto-Ti corta</button></div>
 <div class="g" id="camadas"><span>Grupo</span><button data-c="alto">Alto-Ti</button><button data-c="baixo">Baixo-Ti</button><span style="margin-left:8px">Nível</span><button data-c="mapeado">Mapeado</button><button data-c="inferido">Inferido</button><button data-c="hipotese">Hipótese</button><button data-c="relevo">Relevo</button><button data-c="faces">Rochas</button></div>
 <div class="g" id="topos"><span>Topo</span><button data-t="superficie" class="on">Geologia</button><button data-t="satelite">Satélite</button></div>
 <div class="g" id="cortes"><span>Corte</span><button data-k="off" class="on">Sem corte</button><button data-k="centros">Pelos dois centros</button><button data-k="ns">Norte–Sul</button><button data-k="lo">Leste–Oeste</button><input id="pos" type="range" min="2" max="98" value="50" aria-label="Posição do corte" disabled><button id="inverter" disabled>Inverter lado</button></div>
 <div class="g" id="lats"><span>Laterais</span><button id="proj" class="on">Corpos nas laterais</button></div>
 <div class="g" id="vistas"><span>Vista</span><button data-v="obliqua">Oblíqua</button><button data-v="oposta">Lado oposto</button><button data-v="lado">Perfil</button><button data-v="topo">Planta</button><button id="girar">Girar</button><button id="bleg" class="on">Legenda</button></div>
</div>
<div id="cena"><div id="carregando">Carregando o bloco…</div>
 <div id="avisocorte">Face de corte do modelo <b>esquemático</b>: as camadas e os corpos em profundidade não são medidos. Não é uma seção geológica obtida de dados de subsuperfície.</div>
 <div id="legenda"><h2>Como ler</h2>
  <div class="i"><i style="background:#ec6c14"></i><div><b>Alto-Ti</b> · <i style="display:inline-block;width:12px;height:12px;background:#1e68c8;vertical-align:-2px"></i> <b>Baixo-Ti</b> (fontes diferentes, interpretação do autor)</div></div>
  <div class="i"><i style="background:#fff;border-radius:50%;border:3px solid #222"></i><div><b>Amostra de geoquímica.</b> A maioria dos corpos não tem amostra: a classe deles é por associação</div></div>
  <div class="i"><i style="background:#8a8f99"></i><div><b>Mapeado</b> = opaco · <b>Inferido</b> = diques rasos mais escuros · <b>Hipótese</b> = translúcido e liso</div></div>
  <div class="i"><i style="background:transparent;border:3px solid #ff2fb4;border-radius:50%"></i><div><b>Anel magenta:</b> contato de mapa entre as classes, a verificar em campo</div></div>
  <div class="i"><i style="background:#ec6c14"></i><div><b>Corpos saindo das laterais:</b> extrapolação esquemática dos corpos a menos de 7 km de cada face (5 km atrás do plano de corte). Não são afloramento nem interseção com a face</div></div>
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
const GRADE = __GRADE__;
const cena = document.getElementById('cena');
const renderer = new THREE.WebGLRenderer({antialias: true, alpha: true, stencil: true});
renderer.localClippingEnabled = true;
const plano = new THREE.Plane(new THREE.Vector3(1, 0, 0), 1e6), RECORTE = [plano];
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
const tSup = tex('superficie'), tSat = tex('satelite'), tBaseGeo = tex('base_geo'), tBaseSat = tex('base_sat'), tCls = tex('classes', false);
for (const t of [tSup, tSat, tBaseGeo, tBaseSat, tCls]) { t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.flipY = false; }
const relevoU = {classes: {value: tCls}, base: {value: tBaseGeo}, vAlto: {value: 1}, vBaixo: {value: 1}, raiox: {value: 0}};
const mRelevo = new THREE.MeshStandardMaterial({map: tSup, roughness: 0.95, side: THREE.DoubleSide});
mRelevo.onBeforeCompile = s => { Object.assign(s.uniforms, relevoU);
  s.fragmentShader = 'uniform sampler2D classes, base; uniform float vAlto, vBaixo, raiox;\n' + s.fragmentShader.replace('#include <map_fragment>',
    `#include <map_fragment>
     vec2 cl = texture2D(classes, vMapUv).rg;
     float ligado = max(cl.r * vAlto, cl.g * vBaixo), presente = max(cl.r, cl.g);
     vec3 corBase = texture2D(base, vMapUv).rgb;
     diffuseColor.rgb = mix(diffuseColor.rgb, corBase, clamp(presente - ligado, 0.0, 1.0));
     if (raiox > 0.5) diffuseColor.a = mix(0.12, 0.93, ligado);`); };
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
let raioX = true, passo = 'corta', corte = 'off', lado = 1, comProj = true;
function aplicar() {
  const corta = visivel.alto && visivel.baixo;
  for (const [g, lista] of Object.entries(grupos)) lista.forEach(o => {
    if (g === 'contatos') { o.visible = (raioX || corte !== 'off') && passo !== 'mapa' && visivel.alto; return; }
    o.userData.ativo = visivel[g] && (!o.userData.ti || visivel[o.userData.ti]) && (!o.userData.corte || (o.userData.corte === 'cortado') === corta);
    o.visible = o.userData.ativo && (raioX || !o.userData.ti);
  });
  raioX = passo !== 'mapa' && corte === 'off';
  relevoU.raiox.value = raioX ? 1 : 0; relevoU.vAlto.value = visivel.alto ? 1 : 0; relevoU.vBaixo.value = visivel.baixo ? 1 : 0;
  if (mRelevo.transparent !== raioX) { mRelevo.transparent = raioX; mRelevo.depthWrite = !raioX; mRelevo.needsUpdate = true; }
  if (relevo) relevo.renderOrder = raioX ? 2 : 0;
  document.querySelectorAll('#camadas button').forEach(b => b.classList.toggle('on', visivel[b.dataset.c]));
  precisa = true;
}
function estado(e) {
  passo = e; raioX = e !== 'mapa' && corte === 'off';
  Object.assign(visivel, {alto: e !== 'baixo', baixo: true, mapeado: true, inferido: true, hipotese: true, relevo: true, faces: true});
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
const GR = GRADE, LX0 = GR.lim[0] / 1000, LX1 = GR.lim[1] / 1000, LZ0 = -GR.lim[3] / 1000, LZ1 = -GR.lim[2] / 1000;
function texturaGrade(camadas) {                         // 4 valores por ponto, em km, meia precisao (filtro linear)
  const d = new Uint16Array(GR.g * GR.g * 4);
  for (let i = 0; i < GR.g * GR.g; i++) for (let c = 0; c < 4; c++) d[i * 4 + c] = THREE.DataUtils.toHalfFloat(camadas[c] ? camadas[c][i] / 1000 : -99);
  const t = new THREE.DataTexture(d, GR.g, GR.g, THREE.RGBAFormat, THREE.HalfFloatType);
  t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
const gA = texturaGrade(GR.contatos.slice(0, 4)), gB = texturaGrade([GR.contatos[4], GR.contatos[5], GR.relevo]);
const uGrade = {gA: {value: gA}, gB: {value: gB}, lim: {value: new THREE.Vector4(LX0, LX1, LZ0, LZ1)}, fundo: {value: GR.fundos[6] / 1000}};
const GLSL_GRADE = `uniform sampler2D gA, gB; uniform vec4 lim; uniform float fundo;
  vec2 uvG(vec3 p){ vec2 f = vec2((p.x - lim.x) / (lim.y - lim.x), (lim.w - p.z) / (lim.w - lim.z)); return (clamp(f, 0.0, 1.0) * ${(GR.g - 1).toFixed(1)} + 0.5) / ${GR.g.toFixed(1)}; }`;
const VERT = `varying vec3 vP;
  #include <clipping_planes_pars_vertex>
  void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vec4 mvPosition = viewMatrix * w; gl_Position = projectionMatrix * mvPosition;
  #include <clipping_planes_vertex>
  }`;

// face de corte das camadas: mesma sequencia e mesmas texturas das quatro faces
const NOMES = ['teresina', 'serra_alta', 'irati', 'palermo', 'rio_bonito', 'itarare', 'embasamento'];
const uCam = {...uGrade, nrm: {value: new THREE.Vector3(1, 0, 0)}};
NOMES.forEach((n, i) => uCam['r' + i] = {value: tex(n)});
const matCorte = new THREE.ShaderMaterial({uniforms: uCam, side: THREE.DoubleSide, vertexShader: VERT, fragmentShader: `
  varying vec3 vP; uniform vec3 nrm; ${NOMES.map((n, i) => 'uniform sampler2D r' + i + ';').join(' ')}
  ${GLSL_GRADE}
  vec3 tri(sampler2D t, float l){ vec3 p = vP / l; vec3 w = pow(abs(nrm), vec3(5.0)); w /= (w.x + w.y + w.z);
    return texture2D(t, p.zy).rgb * w.x + texture2D(t, p.xz).rgb * w.y + texture2D(t, p.xy).rgb * w.z; }
  void main(){
    if (vP.x < lim.x || vP.x > lim.y || vP.z < lim.z || vP.z > lim.w || vP.y < fundo) discard;
    vec4 a = texture2D(gA, uvG(vP)), b = texture2D(gB, uvG(vP));
    if (vP.y > b.z) discard;
    float k[6]; k[0] = a.x; k[1] = a.y; k[2] = a.z; k[3] = a.w; k[4] = b.x; k[5] = b.y;
    int cam = 6; for (int i = 5; i >= 0; i--) if (vP.y > k[i]) cam = i;
    vec3 t0 = tri(r0, 2.8), t1 = tri(r1, 2.8), t2 = tri(r2, 2.2), t3 = tri(r3, 2.6), t4 = tri(r4, 3.0), t5 = tri(r5, 4.2), t6 = tri(r6, 4.8);
    vec3 c = cam == 0 ? t0 : cam == 1 ? t1 : cam == 2 ? t2 : cam == 3 ? t3 : cam == 4 ? t4 : cam == 5 ? t5 : t6;
    for (int i = 0; i < 6; i++) if (abs(vP.y - k[i]) < 0.026 && k[i] < b.z) c = vec3(0.012, 0.008, 0.005);
    gl_FragColor = vec4(c * 1.12, 1.0);
    #include <colorspace_fragment>
  }`});

// preenchimento dos corpos na face de corte, por paridade no stencil (vale para malha fechada em qualquer orientacao)
const FLAT = {alto: {hipotese: 0xffa032, inferido: 0x9c3606, mapeado: 0xe85c0c}, baixo: {hipotese: 0x4f9cff, inferido: 0x0c2f6e, mapeado: 0x1c5cc0}};
const matCapa = {};
for (const ti of ['alto', 'baixo']) for (const nivel of ['hipotese', 'inferido', 'mapeado']) {
  const liso = nivel === 'hipotese';
  matCapa[ti + nivel] = new THREE.ShaderMaterial({side: THREE.DoubleSide, vertexShader: VERT,
    uniforms: {cor: {value: new THREE.Color(FLAT[ti][nivel])}, grao: {value: tex('diabasio_a')}, forca: {value: liso ? 0.0 : 1.0}, nrm: uCam.nrm},
    fragmentShader: `varying vec3 vP; uniform vec3 cor, nrm; uniform sampler2D grao; uniform float forca;
      void main(){ vec3 p = vP / 2.1; vec3 w = pow(abs(nrm), vec3(5.0)); w /= (w.x + w.y + w.z);
        vec3 g = texture2D(grao, p.zy).rgb * w.x + texture2D(grao, p.xz).rgb * w.y + texture2D(grao, p.xy).rgb * w.z;
        float l = dot(g, vec3(0.2126, 0.7152, 0.0722));
        gl_FragColor = vec4(cor * mix(1.0, 0.45 + 9.0 * l, forca), 1.0);
        #include <colorspace_fragment>
      }`,
    stencilWrite: true, stencilFunc: THREE.NotEqualStencilFunc, stencilRef: 0, stencilFail: THREE.KeepStencilOp, stencilZFail: THREE.ZeroStencilOp, stencilZPass: THREE.ZeroStencilOp});
}
const matParidade = new THREE.MeshBasicMaterial({side: THREE.DoubleSide, colorWrite: false, depthWrite: false, depthTest: false, clippingPlanes: RECORTE,
  stencilWrite: true, stencilFunc: THREE.AlwaysStencilFunc, stencilFail: THREE.InvertStencilOp, stencilZFail: THREE.InvertStencilOp, stencilZPass: THREE.InvertStencilOp});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), matCorte); quad.frustumCulled = false;
const cenaCapa = new THREE.Scene(); cenaCapa.add(quad);
const cenaPar = new THREE.Scene();
const corpos = [];                                       // {o, ti, nivel, par, proj: []}
const uPlano = {nc: {value: new THREE.Vector3(1, 0, 0)}, sc: {value: 0}};   // plano de corte visto pelo lado mantido
function prepararCorpos() {
  for (const nivel of ['mapeado', 'inferido', 'hipotese']) for (const o of grupos[nivel]) {
    const par = new THREE.Mesh(o.geometry, matParidade); par.matrixAutoUpdate = false; par.matrix.copy(o.matrixWorld); par.frustumCulled = false;
    corpos.push({o, nivel, ti: o.userData.ti, par, proj: []});
  }
  // ordem de desenho na face: hipotese, inferido, mapeado; Baixo-Ti antes, Alto-Ti por cima (ordem de corte hipotetica)
  const ordem = c => (c.ti === 'alto' ? 3 : 0) + {hipotese: 0, inferido: 1, mapeado: 2}[c.nivel];
  corpos.sort((a, b) => ordem(a) - ordem(b));
  // laterais: os corpos a menos de 7 km de cada face atravessam a parede com volume (extrapolacao esquematica)
  const caixaFace = {};
  for (const f of malhasFace) { const bx = new THREE.Box3().setFromObject(f.o); (caixaFace[f.face] ||= new THREE.Box3()).union(bx); }
  for (const face of Object.keys(FACES)) {
    const eixo = (face === 'leste' || face === 'oeste') ? 'x' : 'z', sinal = (face === 'leste' || face === 'sul') ? 1 : -1;
    const borda = sinal > 0 ? caixaFace[face].max[eixo] : caixaFace[face].min[eixo];
    const dentro = {leste: LX1, oeste: LX0, sul: LZ1, norte: LZ0}[face];
    for (const c of corpos) {
      const nivel = {hipotese: 0, inferido: 1, mapeado: 2}[c.nivel] + (c.ti === 'alto' ? 3 : 0);
      const m = new THREE.ShaderMaterial({side: THREE.DoubleSide, clippingPlanes: RECORTE, clipping: true,
        uniforms: {...uGrade, cor: {value: new THREE.Color(FLAT[c.ti][c.nivel])}, grao: {value: tex('diabasio_a')}, dentro: {value: dentro},
          eixoX: {value: eixo === 'x' ? 1 : 0}, sinal: {value: sinal}, borda: {value: borda}, prof: {value: 7.0}, alt: {value: 0.12}},
        vertexShader: `uniform float dentro, eixoX, sinal, borda, prof, alt; varying vec3 vP, vQ; varying float vD;
          #include <clipping_planes_pars_vertex>
          void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vQ = w.xyz;
            vD = (dentro - (eixoX > 0.5 ? w.x : w.z)) * sinal;                    // distancia para dentro da face
            float fora = borda + sinal * (0.008 + alt * (1.0 - vD / prof));      // colado na face; os mais proximos por cima
            if (eixoX > 0.5) w.x = fora; else w.z = fora;
            vP = w.xyz; vec4 mvPosition = viewMatrix * w; gl_Position = projectionMatrix * mvPosition;
          #include <clipping_planes_vertex>
          }`,
        fragmentShader: `varying vec3 vP, vQ; varying float vD; uniform vec3 cor; uniform sampler2D grao; uniform float dentro, eixoX, prof; ${GLSL_GRADE}
          #include <clipping_planes_pars_fragment>
          void main(){
            #include <clipping_planes_fragment>
            if (vD > prof) discard;
            vec3 q = vP; if (eixoX > 0.5) q.x = dentro; else q.z = dentro;
            if (vP.y > texture2D(gB, uvG(q)).z - 0.12 || vP.y < fundo) discard;
            vec3 n = normalize(cross(dFdx(vQ), dFdy(vQ)));
            vec3 w = pow(abs(n), vec3(4.0)); w /= (w.x + w.y + w.z);
            vec3 t = vQ / 1.4;
            vec3 g = texture2D(grao, t.zy).rgb * w.x + texture2D(grao, t.xz).rgb * w.y + texture2D(grao, t.xy).rgb * w.z;
            float l = dot(g, vec3(0.2126, 0.7152, 0.0722));
            float luz = 0.45 + 0.75 * abs(dot(n, normalize(vec3(0.35, 0.85, 0.4))));
            float saida = mix(1.0, 0.5, clamp(vD / prof, 0.0, 1.0));              // base escurecida onde fura a rocha
            gl_FragColor = vec4(cor * (0.5 + 7.0 * l) * luz * saida, 1.0);
            #include <colorspace_fragment>
          }`});
      const p = new THREE.Mesh(c.o.geometry, m);
      p.matrixAutoUpdate = false; p.matrix.copy(c.o.matrixWorld); p.frustumCulled = false; p.userData.face = face;
      scene.add(p); c.proj.push(p);
    }
  }
  // face de corte: os corpos logo atras do plano aparecem nela com o mesmo desenho das laterais
  for (const c of corpos) {
    const m = new THREE.ShaderMaterial({side: THREE.DoubleSide,
      uniforms: {...uGrade, ...uPlano, cor: {value: new THREE.Color(FLAT[c.ti][c.nivel])}, grao: {value: tex('diabasio_a')}, prof: {value: 5.0}, alt: {value: 0.12}},
      vertexShader: `uniform float sc, prof, alt; uniform vec3 nc; varying vec3 vP, vQ; varying float vD;
        void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vQ = w.xyz;
          vD = sc - dot(nc, w.xyz);                                          // distancia para tras do plano de corte
          w.xyz += nc * (vD + 0.008 + alt * (1.0 - clamp(vD / prof, 0.0, 1.0)));
          vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
        fragmentShader: `varying vec3 vP, vQ; varying float vD; uniform vec3 cor; uniform sampler2D grao; uniform float prof, sc; uniform vec3 nc; ${GLSL_GRADE}
          void main(){
            if (vD < 0.0 || vD > prof) discard;
            vec3 q = vQ + nc * vD;                                              // ponto sobre o plano de corte
            if (q.x < lim.x || q.x > lim.y || q.z < lim.z || q.z > lim.w) discard;
            if (vP.y > texture2D(gB, uvG(q)).z - 0.12 || vP.y < fundo) discard;
            vec3 n = normalize(cross(dFdx(vQ), dFdy(vQ)));
            vec3 w = pow(abs(n), vec3(4.0)); w /= (w.x + w.y + w.z);
            vec3 t = vQ / 1.4;
            vec3 g = texture2D(grao, t.zy).rgb * w.x + texture2D(grao, t.xz).rgb * w.y + texture2D(grao, t.xy).rgb * w.z;
            float l = dot(g, vec3(0.2126, 0.7152, 0.0722));
            float luz = 0.45 + 0.75 * abs(dot(n, normalize(vec3(0.35, 0.85, 0.4))));
            float saida = mix(1.0, 0.5, clamp(vD / prof, 0.0, 1.0));              // base escurecida onde fura a rocha
            gl_FragColor = vec4(cor * (0.5 + 7.0 * l) * luz * saida, 1.0);
            #include <colorspace_fragment>
          }`});
    const p = new THREE.Mesh(c.o.geometry, m);
    p.matrixAutoUpdate = false; p.matrix.copy(c.o.matrixWorld); p.frustumCulled = false; p.visible = false; scene.add(p); c.corteProj = p;
  }
  // todas as pecas do bloco passam a respeitar o plano de corte
  const mats = new Set(); scene.traverse(o => { if (o.isMesh) mats.add(o.material); });
  for (const f of malhasFace) { mats.add(f.base); mats.add(f.fant); }
  [mRelevo, mAnel].forEach(m => mats.add(m));
  for (const c of corpos) mats.delete(c.corteProj.material);   // ficam sobre o plano: nao podem ser recortados
  mats.forEach(m => m.clippingPlanes = RECORTE);
}
function atualizarProjecao() {
  const mostra = comProj && !raioX && visivel.faces;
  for (const c of corpos) {
    for (const p of c.proj) p.visible = mostra && c.o.userData.ativo;
    c.corteProj.visible = mostra && corte !== 'off' && c.o.userData.ativo;
  }
}
// plano de corte (referencial three: x = leste, z = sul)
const EIXOS = [new THREE.Vector3(-5.696, 0, 3.097), new THREE.Vector3(5.319, 0, -11.158)];   // centros dos sistemas Alto-Ti e Baixo-Ti (km)
function normalDoCorte() {
  if (corte === 'ns') return new THREE.Vector3(1, 0, 0);
  if (corte === 'lo') return new THREE.Vector3(0, 0, 1);
  const d = new THREE.Vector3().subVectors(EIXOS[1], EIXOS[0]).normalize();        // direcao do traco
  return new THREE.Vector3(-d.z, 0, d.x);                                         // normal: aponta para sudeste (SO fica a esquerda)
}
function posicionarCorte() {
  if (corte === 'off') { plano.set(new THREE.Vector3(1, 0, 0), 1e6); precisa = true; return; }
  const n = normalDoCorte();                                  // mantem o lado -n e olha a face a partir de +n (se nao invertido)
  const cantos = [[LX0, LZ0], [LX1, LZ0], [LX0, LZ1], [LX1, LZ1]].map(c => n.x * c[0] + n.z * c[1]);
  const meio = corte === 'centros' ? n.dot(EIXOS[0]) : (Math.min(...cantos) + Math.max(...cantos)) / 2;
  const f = (+document.getElementById('pos').value - 50) / 50;
  const s = meio + f * (f > 0 ? Math.max(...cantos) - meio : meio - Math.min(...cantos));
  plano.set(n.clone().multiplyScalar(-lado), lado * s);      // visivel: lado*(s - n.p) >= 0
  uCam.nrm.value.copy(n);
  uPlano.nc.value.copy(n).multiplyScalar(lado); uPlano.sc.value = lado * s;
  quad.position.copy(n).multiplyScalar(s); quad.position.y = centro.y; quad.lookAt(quad.position.clone().add(n));
  precisa = true;
}
function olharCorte() {
  const n = normalDoCorte().multiplyScalar(lado).applyAxisAngle(new THREE.Vector3(0, 1, 0), -0.22);
  const d = meia.length() * 2 / (2 * Math.tan(camera.fov * Math.PI / 360)) * Math.max(1, 1.45 / Math.max(camera.aspect, 0.4)) * 0.78, el = 13 * Math.PI / 180;
  camera.position.set(centro.x + d * Math.cos(el) * n.x, centro.y + d * Math.sin(el), centro.z + d * Math.cos(el) * n.z);
  ctr.target.copy(centro); ctr.update(); precisa = true;
}
function escolherCorte(k) {
  corte = k; lado = 1; document.getElementById('pos').value = 50;
  document.querySelectorAll('#cortes button[data-k]').forEach(b => b.classList.toggle('on', b.dataset.k === k));
  document.getElementById('pos').disabled = document.getElementById('inverter').disabled = k === 'off';
  document.getElementById('avisocorte').style.display = k === 'off' ? 'none' : 'block';
  aplicar(); posicionarCorte(); if (k === 'off') vista('obliqua'); else olharCorte();
}
function desenhar() {
  atualizarProjecao();
  renderer.autoClear = true; renderer.render(scene, camera);
  if (corte === 'off') return;
  renderer.autoClear = false;
  if (visivel.faces) { quad.material = matCorte; renderer.render(cenaCapa, camera); }
  for (const c of corpos) {
    if (!c.o.userData.ativo) continue;
    renderer.clearStencil(); cenaPar.add(c.par); renderer.render(cenaPar, camera); cenaPar.remove(c.par);
    quad.material = matCapa[c.ti + c.nivel]; renderer.render(cenaCapa, camera);
  }
  renderer.autoClear = true;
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
  prepararCorpos(); estado('corta'); vista('obliqua');
  window.__bloco = {grupos, malhasFace, corpos, estado, vista, escolherCorte};
}, err => { document.getElementById('carregando').textContent = 'Falha ao carregar o modelo: ' + err; });
document.querySelectorAll('#estados button').forEach(b => b.onclick = () => estado(b.dataset.e));
document.querySelectorAll('#camadas button').forEach(b => b.onclick = () => { visivel[b.dataset.c] = !visivel[b.dataset.c]; aplicar(); });
document.querySelectorAll('#vistas button[data-v]').forEach(b => b.onclick = () => vista(b.dataset.v));
document.querySelectorAll('#topos button').forEach(b => b.onclick = () => { mRelevo.map = b.dataset.t === 'satelite' ? tSat : tSup; relevoU.base.value = b.dataset.t === 'satelite' ? tBaseSat : tBaseGeo; mRelevo.needsUpdate = true; document.querySelectorAll('#topos button').forEach(x => x.classList.toggle('on', x === b)); precisa = true; });
const bg = document.getElementById('girar'); bg.onclick = () => { ctr.autoRotate = !ctr.autoRotate; bg.classList.toggle('on', ctr.autoRotate); precisa = true; };
const bl = document.getElementById('bleg'), lg = document.getElementById('legenda'); const verLeg = v => { lg.style.display = v ? '' : 'none'; bl.classList.toggle('on', v); }; bl.onclick = () => verLeg(lg.style.display === 'none'); if (innerWidth < 900) verLeg(false);
ctr.addEventListener('change', () => precisa = true);
renderer.setAnimationLoop(() => {
  ctr.update();
  if (!precisa && !ctr.autoRotate) return;
  precisa = false; faces();
  sol.position.copy(camera.position).applyAxisAngle(new THREE.Vector3(0,1,0), -0.6); sol.position.y += 60; sol.target.position.copy(centro);
  desenhar();
});
document.querySelectorAll('#cortes button[data-k]').forEach(b => b.onclick = () => escolherCorte(b.dataset.k));
document.getElementById('pos').oninput = posicionarCorte;
document.getElementById('inverter').onclick = () => { lado = -lado; posicionarCorte(); olharCorte(); };
document.getElementById('proj').onclick = e => { comProj = !comProj; e.target.classList.toggle('on', comProj); precisa = true; };
</script></body></html>
"""

import json
pagina = HTML.replace("__IMGS__", json.dumps(imgs)).replace("__GLB__", base64.b64encode((WEB / "bloco6.glb").read_bytes()).decode()).replace("__GRADE__", (WEB / "grade.json").read_text(encoding="utf-8"))
(WEB / "bloco_3d_v6.html").write_text(pagina, encoding="utf-8")
print("web/bloco_3d_v6.html", round((WEB / "bloco_3d_v6.html").stat().st_size / 1e6, 1), "MB")
