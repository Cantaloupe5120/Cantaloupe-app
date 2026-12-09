# -*- coding: utf-8 -*-
"""Transparent animated 3D phoenix desktop pet for Cantaloupe App."""
import json
import random
import shutil
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QPoint, QUrl
from PySide6.QtWidgets import QWidget, QVBoxLayout
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings


class PhoenixPet(QWidget):
    def __init__(self, model_path, size=160, parent=None):
        super().__init__(parent)
        self.model_path = Path(model_path)
        self.size_px = max(10, min(500, int(size)))
        self._runtime_dir = Path(tempfile.gettempdir()) / "CantaloupePhoenix"
        self._runtime_dir.mkdir(parents=True, exist_ok=True)
        self._runtime_model = self._runtime_dir / "phoenix_bird.glb"
        self._runtime_html = self._runtime_dir / "phoenix_viewer.html"
        self.load_error = None

        self.setWindowFlags(
            Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setWindowTitle("Cantaloupe Phoenix")

        self.view = QWebEngineView(self)
        self.view.setAttribute(Qt.WA_TranslucentBackground, True)
        self.view.page().setBackgroundColor(Qt.transparent)
        settings = self.view.settings()
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
        )
        settings.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        self.resize(self.size_px, self.size_px)

        self._target = QPoint(300, 180)
        self._motion = QTimer(self)
        self._motion.timeout.connect(self._fly_step)
        self._motion.setInterval(35)
        self._load_scene()

    def _load_scene(self):
        """Load a real local HTML page so Chromium can read the local GLB.

        QWebEngineView.setHtml() uses a data: document. Loading a file:// GLB
        from that document can be blocked by Chromium's local-file origin
        restrictions, leaving a visible button but an empty transparent pet.
        Keep the HTML and a runtime copy of the model side-by-side instead.
        """
        if not self.model_path.is_file():
            self.load_error = f"Không tìm thấy mô hình phượng: {self.model_path}"
            return

        try:
            if (
                not self._runtime_model.exists()
                or self._runtime_model.stat().st_size != self.model_path.stat().st_size
                or self._runtime_model.stat().st_mtime < self.model_path.stat().st_mtime
            ):
                shutil.copy2(self.model_path, self._runtime_model)

            model_uri = self._runtime_model.as_uri()
            html = r'''<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
html,body{margin:0;width:100%;height:100%;overflow:hidden;background:transparent}
canvas{display:block;width:100%;height:100%}
</style>
<script type="importmap">
{"imports":{
 "three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
 "three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"
}}
</script>
</head>
<body>
<script type="module">
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100);
camera.position.set(0, 0, 5.5);

const renderer = new THREE.WebGLRenderer({alpha:true, antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setClearColor(0x000000, 0);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.25;
document.body.appendChild(renderer.domElement);

scene.add(new THREE.HemisphereLight(0xffe9c5, 0x54220d, 2.1));
const key = new THREE.DirectionalLight(0xffd08a, 3.2);
key.position.set(3, 4, 5);
scene.add(key);
const rim = new THREE.PointLight(0xff4b12, 2.2, 12);
rim.position.set(-3, 1, 2);
scene.add(rim);

let mixer = null;
let bird = null;
const loader = new GLTFLoader();
loader.load(MODEL_URL, gltf => {
  bird = gltf.scene;
  const bounds = new THREE.Box3().setFromObject(bird);
  const center = bounds.getCenter(new THREE.Vector3());
  const dimensions = bounds.getSize(new THREE.Vector3());
  bird.position.sub(center);
  const largest = Math.max(dimensions.x, dimensions.y, dimensions.z);
  if (largest > 0) bird.scale.setScalar(3.25 / largest);
  scene.add(bird);

  if (gltf.animations && gltf.animations.length) {
    mixer = new THREE.AnimationMixer(bird);
    gltf.animations.forEach(clip => mixer.clipAction(clip).play());
  }
}, undefined, error => {
  document.body.dataset.error = String(error);
  console.error('Phoenix GLB load failed:', error);
});

const clock = new THREE.Clock();
function resize() {
  const width = Math.max(1, innerWidth);
  const height = Math.max(1, innerHeight);
  renderer.setSize(width, height, false);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

function frame() {
  requestAnimationFrame(frame);
  const dt = clock.getDelta();
  if (mixer) mixer.update(dt);
  if (bird) {
    bird.rotation.y += 0.003;
    bird.rotation.z = Math.sin(performance.now() * 0.0008) * 0.035;
  }
  renderer.render(scene, camera);
}
frame();
</script>
</body>
</html>'''.replace("MODEL_URL", json.dumps(model_uri))

            self._runtime_html.write_text(html, encoding="utf-8")
            self.view.load(QUrl.fromLocalFile(str(self._runtime_html)))
        except Exception as exc:
            self.load_error = str(exc)

    def set_size(self, value):
        self.size_px = max(10, min(500, int(value)))
        self.resize(self.size_px, self.size_px)

    def start_flying(self):
        screen = self.screen().availableGeometry() if self.screen() else self.frameGeometry()
        if not self.isVisible():
            self.move(
                screen.left() + screen.width() // 3,
                screen.top() + screen.height() // 3,
            )
        self.show()
        self.raise_()
        self._choose_target()
        self._motion.start()

    def stop_flying(self):
        self._motion.stop()
        self.hide()

    def _choose_target(self):
        screen = self.screen().availableGeometry() if self.screen() else self.frameGeometry()
        margin = max(8, self.size_px // 2)
        self._target = QPoint(
            random.randint(
                screen.left() + margin,
                max(screen.left() + margin, screen.right() - margin),
            ),
            random.randint(
                screen.top() + margin,
                max(screen.top() + margin, screen.bottom() - margin),
            ),
        )

    def _fly_step(self):
        position = self.pos()
        dx = self._target.x() - position.x()
        dy = self._target.y() - position.y()
        if abs(dx) + abs(dy) < max(18, self.size_px // 3):
            self._choose_target()
            return
        self.move(
            position.x() + max(-8, min(8, int(dx * 0.035))),
            position.y() + max(-8, min(8, int(dy * 0.035))),
        )
