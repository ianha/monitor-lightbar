#!/usr/bin/env python3
"""Build lightbar_viewer.html: a self-contained 3D viewer (three.js from CDN,
STL geometry embedded as base64)."""

import base64
import json

MON_FRONT_Y = 26.0  # monitor front face y (from lightbar.py)
HINGE_Y, HINGE_Z = 36.0, 14.0
ARM_FACE = 8.0
YOKE_CR, YOKE_CY, YOKE_RR = 67.5, 3.5, 3.5


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


fixed_b64 = b64("output/lightbar_fixed.stl")
arm_b64 = b64("output/arm.stl")
axle_b64 = b64("output/axle.stl")
yoke_b64 = b64("output/yoke.stl")
lights_b64 = b64("output/lights.stl")

html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Monitor Light Bar &mdash; 3D Preview</title>
<style>
  :root { color-scheme: dark; }
  html, body { margin: 0; height: 100%; background: #14161a; overflow: hidden;
    font-family: -apple-system, "SF Pro Text", "Segoe UI", Roboto, sans-serif; }
  #app { position: fixed; inset: 0; }
  .panel { position: fixed; top: 16px; left: 16px; z-index: 2;
    background: rgba(20,22,26,.82); backdrop-filter: blur(10px);
    border: 1px solid rgba(255,255,255,.09); border-radius: 12px;
    padding: 14px 16px; color: #e8eaed; max-width: 310px; }
  .panel h1 { font-size: 14px; margin: 0 0 2px; font-weight: 600; }
  .panel p  { font-size: 11.5px; margin: 6px 0 0; color: #9aa0a6; line-height: 1.45; }
  .btns { margin-top: 10px; display: flex; flex-wrap: wrap; gap: 6px; }
  button { font: 11.5px inherit; color: #e8eaed; background: rgba(255,255,255,.07);
    border: 1px solid rgba(255,255,255,.14); border-radius: 7px;
    padding: 5px 10px; cursor: pointer; }
  button:hover { background: rgba(255,255,255,.14); }
  button.on { background: #2b5cad; border-color: #3d74cf; }
  .thick { margin-top: 12px; font-size: 11.5px; color: #c7cbd1; }
  .thick input { width: 100%; margin-top: 4px; accent-color: #3d74cf; }
  .hint { position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%);
    color: #6b7178; font-size: 11px; z-index: 2; }
</style>
<script type="importmap">
{ "imports": {
    "three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
    "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"
} }
</script>
</head>
<body>
<div class="panel">
  <h1>Monitor Light Bar</h1>
  <p>BenQ Halo 2&ndash;style bar (no backlight) holding two MCGOR 10&Prime;
     magnetic lights in a 20&deg; forward-tilted channel. Two articulated
     arms share the rear hinge: a thumbscrew-locking arm that clamps the
     monitor rigid, and a weighted counterweight yoke whose ballast-filled
     crossbar gravity-presses against the back panel. Fits ~10&ndash;60&nbsp;mm
     monitors.</p>
  <div class="thick">
    Monitor thickness: <b id="tVal">25</b> mm
    <input id="tRange" type="range" min="10" max="60" step="0.5" value="25">
  </div>
  <div class="btns">
    <button id="bMon" class="on">Monitor</button>
    <button id="bLights" class="on">MCGOR lights</button>
    <button id="bGlow" class="on">Light on</button>
    <button id="bSpin">Spin</button>
  </div>
  <div class="btns">
    <button data-view="front">Front</button>
    <button data-view="side">Side</button>
    <button data-view="back">Back</button>
    <button data-view="clamp">Clamp detail</button>
    <button data-view="channel">Light channel</button>
  </div>
</div>
<div class="hint">drag to orbit &middot; scroll to zoom &middot; right-drag to pan</div>
<div id="app"></div>
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';

const FIXED_B64 = "__FIXED_B64__";
const ARM_B64 = "__ARM_B64__";
const AXLE_B64 = "__AXLE_B64__";
const YOKE_B64 = "__YOKE_B64__";
const LIGHTS_B64 = "__LIGHTS_B64__";
const MON_FRONT_Y = __MON_FRONT_Y__;
const HINGE_Y = __HINGE_Y__, HINGE_Z = __HINGE_Z__, ARM_FACE = __ARM_FACE__;
const YOKE_CR = __YOKE_CR__, YOKE_CY = __YOKE_CY__, YOKE_RR = __YOKE_RR__;

function b64ToBuf(b64) {
  const s = atob(b64), buf = new ArrayBuffer(s.length), v = new Uint8Array(buf);
  for (let i = 0; i < s.length; i++) v[i] = s.charCodeAt(i);
  return buf;
}

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x14161a);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.getElementById('app').appendChild(renderer.domElement);

const camera = new THREE.PerspectiveCamera(45, innerWidth/innerHeight, 1, 8000);
camera.position.set(-420, -620, 320);
camera.up.set(0, 0, 1);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 40, -60);
controls.enableDamping = true;

// ---- model space: X along bar, Y toward monitor back, Z up (monitor top = 0)
const loader = new STLLoader();
function stlMesh(b64, mat) {
  const g = loader.parse(b64ToBuf(b64));
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, mat);
  m.castShadow = m.receiveShadow = true;
  return m;
}

const fixed = stlMesh(FIXED_B64, new THREE.MeshStandardMaterial({
  color: 0x8f9499, metalness: 0.75, roughness: 0.38 }));
scene.add(fixed);

const arm = stlMesh(ARM_B64, new THREE.MeshStandardMaterial({
  color: 0x6b7075, metalness: 0.7, roughness: 0.45 }));
arm.position.set(0, HINGE_Y, HINGE_Z);
scene.add(arm);

const axle = stlMesh(AXLE_B64, new THREE.MeshStandardMaterial({
  color: 0x4a4e53, metalness: 0.6, roughness: 0.5 }));
scene.add(axle);

const yoke = stlMesh(YOKE_B64, new THREE.MeshStandardMaterial({
  color: 0x585d63, metalness: 0.65, roughness: 0.5 }));
yoke.position.set(0, HINGE_Y, HINGE_Z);
scene.add(yoke);

const mcgor = stlMesh(LIGHTS_B64, new THREE.MeshStandardMaterial({
  color: 0xf4f1e8, emissive: 0xfff3d6, emissiveIntensity: 0.9,
  metalness: 0.1, roughness: 0.6 }));
scene.add(mcgor);

// ---- ghost monitor (rebuilt when thickness changes)
const MON_W = 620, MON_H = 360;
const monGroup = new THREE.Group();
const monMat = new THREE.MeshStandardMaterial({ color: 0x23262c,
  transparent: true, opacity: 0.55, roughness: 0.7, metalness: 0.2 });
const standMat = new THREE.MeshStandardMaterial({ color: 0x2a2d33,
  transparent: true, opacity: 0.55 });
const body = new THREE.Mesh(new THREE.BoxGeometry(MON_W, 24, MON_H), monMat);
monGroup.add(body);
const screen = new THREE.Mesh(new THREE.PlaneGeometry(MON_W - 14, MON_H - 16),
  new THREE.MeshStandardMaterial({ color: 0x0e2438, roughness: 0.25,
    metalness: 0.4, transparent: true, opacity: 0.85,
    emissive: 0x0a1a2a, emissiveIntensity: 0.6 }));
screen.rotation.x = Math.PI / 2;
screen.rotation.y = Math.PI;
screen.position.set(0, MON_FRONT_Y - 0.6, -MON_H/2 - 4);
monGroup.add(screen);
const post = new THREE.Mesh(new THREE.BoxGeometry(60, 22, 160), standMat);
monGroup.add(post);
const foot = new THREE.Mesh(new THREE.CylinderGeometry(90, 100, 8, 40), standMat);
foot.rotation.x = Math.PI / 2;
scene.add(monGroup);
monGroup.add(foot);

function setThickness(T) {
  document.getElementById('tVal').textContent = T;
  document.getElementById('tRange').value = T;
  body.geometry.dispose();
  body.geometry = new THREE.BoxGeometry(MON_W, T, MON_H);
  body.position.set(0, MON_FRONT_Y + T/2, -MON_H/2);
  post.position.set(0, MON_FRONT_Y + T + 12, -MON_H + 60);
  foot.position.set(0, MON_FRONT_Y + T + 16, -MON_H - 26);
  // rest the locking arm's face on the monitor's back top edge
  const dy = (MON_FRONT_Y + T) - HINGE_Y;
  const d = Math.hypot(dy, HINGE_Z);
  arm.rotation.x = Math.atan2(dy, HINGE_Z) + Math.asin(ARM_FACE / d);
  // rest the weighted yoke's rounded crossbar curve on the back panel
  const r = Math.hypot(YOKE_CR, YOKE_CY);
  yoke.rotation.x = Math.atan2(YOKE_CY, YOKE_CR) + Math.asin((dy - YOKE_RR) / r);
}
setThickness(25);
document.getElementById('tRange').oninput = e => setThickness(+e.target.value);

// ---- desk
const DESK_Z = -MON_H - 30;
const desk = new THREE.Mesh(new THREE.PlaneGeometry(2400, 1400),
  new THREE.MeshStandardMaterial({ color: 0x3a3126, roughness: 0.9 }));
desk.position.set(0, 100, DESK_Z);
desk.receiveShadow = true;
scene.add(desk);

// ---- lighting
scene.add(new THREE.AmbientLight(0xffffff, 0.55));
const key = new THREE.DirectionalLight(0xffffff, 1.4);
key.position.set(-500, -700, 700);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
const d = 700;
key.shadow.camera.left = -d; key.shadow.camera.right = d;
key.shadow.camera.top = d; key.shadow.camera.bottom = -d;
key.shadow.camera.far = 3000;
scene.add(key);
const fill = new THREE.DirectionalLight(0x88aaff, 0.35);
fill.position.set(600, -300, 200);
scene.add(fill);

// warm task-light glow from the bar onto the desk
const glow = new THREE.SpotLight(0xffe3b0, 900000, 1400,
  THREE.MathUtils.degToRad(52), 0.55, 1.6);
glow.position.set(0, -12, 8);
glow.target.position.set(0, -160, DESK_Z);
scene.add(glow, glow.target);

// ---- UI
const toggles = [
  ['bMon',   v => monGroup.visible = v],
  ['bLights',v => mcgor.visible = v],
  ['bGlow',  v => { glow.visible = v;
                    mcgor.material.emissiveIntensity = v ? 0.9 : 0.05; }],
];
for (const [id, fn] of toggles) {
  const el = document.getElementById(id);
  el.onclick = () => { el.classList.toggle('on'); fn(el.classList.contains('on')); };
}
const views = {
  front:   { pos: [0, -900, 60],  tgt: [0, 20, -80] },
  side:    { pos: [-700, 30, 20], tgt: [0, 30, -20] },
  back:    { pos: [120, 900, 180], tgt: [0, 30, -60] },
  clamp:   { pos: [-180, 210, 220], tgt: [0, 60, 0] },
  channel: { pos: [-160, -260, -160], tgt: [0, -6, 8] },
};
document.querySelectorAll('[data-view]').forEach(el => {
  el.onclick = () => {
    const v = views[el.dataset.view];
    camera.position.set(...v.pos);
    controls.target.set(...v.tgt);
  };
});
let spin = false;
document.getElementById('bSpin').onclick = e => {
  spin = !spin; e.target.classList.toggle('on', spin); controls.autoRotate = spin;
  controls.autoRotateSpeed = 1.2;
};

addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});

renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
window.viewer = { camera, controls, scene, setThickness, arm };
</script>
</body>
</html>
"""

html = (html
        .replace("__FIXED_B64__", fixed_b64)
        .replace("__ARM_B64__", arm_b64)
        .replace("__AXLE_B64__", axle_b64)
        .replace("__YOKE_B64__", yoke_b64)
        .replace("__LIGHTS_B64__", lights_b64)
        .replace("__MON_FRONT_Y__", json.dumps(MON_FRONT_Y))
        .replace("__HINGE_Y__", json.dumps(HINGE_Y))
        .replace("__HINGE_Z__", json.dumps(HINGE_Z))
        .replace("__ARM_FACE__", json.dumps(ARM_FACE))
        .replace("__YOKE_CR__", json.dumps(YOKE_CR))
        .replace("__YOKE_CY__", json.dumps(YOKE_CY))
        .replace("__YOKE_RR__", json.dumps(YOKE_RR)))

with open("lightbar_viewer.html", "w") as f:
    f.write(html)
print(f"wrote lightbar_viewer.html ({len(html)/1e6:.2f} MB)")
