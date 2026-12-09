# -*- coding: utf-8 -*-
"""Transparent animated 3D phoenix desktop pet for Cantaloupe App.

The imported Sketchfab rig is fitted through a dedicated root transform so
its visual bounds stay centered and large enough inside the desktop pet window.
"""
import base64
import random
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QPoint, QUrl
from PySide6.QtWidgets import QWidget, QVBoxLayout
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings, QWebEnginePage


class _PhoenixPage(QWebEnginePage):
    """Keep Chromium/JavaScript failures visible in the app diagnostic log."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.diagnostics = []

    def javaScriptConsoleMessage(self, level, message, line_number, source_id):
        entry = f"JS[{level}] {message} ({source_id}:{line_number})"
        self.diagnostics.append(entry)
        try:
            log_path = Path(tempfile.gettempdir()) / "CantaloupePhoenix" / "phoenix-debug.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as stream:
                stream.write(entry + "\n")
        except OSError:
            pass


class PhoenixPet(QWidget):
    def __init__(self, model_path, size=160, parent=None):
        super().__init__(parent)
        self.model_path = Path(model_path)
        self.size_px = max(10, min(500, int(size)))
        self.load_error = None
        self.render_status = "not-started"

        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setWindowTitle("Cantaloupe Phoenix")

        self.view = QWebEngineView(self)
        self.page = _PhoenixPage(self.view)
        self.view.setPage(self.page)
        self.view.setAttribute(Qt.WA_TranslucentBackground, True)
        self.view.page().setBackgroundColor(Qt.transparent)
        settings = self.view.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, True)
        self.view.loadFinished.connect(self._on_load_finished)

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
        if not self.model_path.is_file():
            self.load_error = f"Không tìm thấy mô hình phượng: {self.model_path}"
            self.render_status = "model-missing"
            return
        try:
            # Embed the GLB bytes in the viewer document. This removes the
            # fragile file:// fetch from Chromium's renderer and avoids
            # local-file origin/CORS differences between source and PyInstaller.
            glb_b64 = base64.b64encode(self.model_path.read_bytes()).decode("ascii")
            html = r"""<!doctype html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
html,body{margin:0;width:100%;height:100%;overflow:hidden;background:transparent}
canvas{display:block;width:100%;height:100%}
</style>
<script src="https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/loaders/GLTFLoader.js"></script>
</head><body><script>
window.__phoenixStatus = "loading-three";
(function(){
  function fail(message){
    window.__phoenixStatus = "error: " + String(message);
    console.error("Phoenix viewer: " + String(message));
  }
  if (!window.THREE || !THREE.GLTFLoader) {
    fail("Không tải được Three.js hoặc GLTFLoader từ CDN");
    return;
  }
  try {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(35, 1, 0.01, 1000);
    camera.position.set(0, 0, 5.5);
    const renderer = new THREE.WebGLRenderer({alpha:true, antialias:true});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0x000000, 0);
    renderer.outputEncoding = THREE.sRGBEncoding;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.2;
    document.body.appendChild(renderer.domElement);
    scene.add(new THREE.HemisphereLight(0xffe9c5, 0x54220d, 2.0));
    const key = new THREE.DirectionalLight(0xffd08a, 3.0);
    key.position.set(3, 4, 5); scene.add(key);
    const rim = new THREE.PointLight(0xff4b12, 2.0, 14);
    rim.position.set(-3, 1, 2); scene.add(rim);

    let bird = null, mixer = null;
    const clock = new THREE.Clock();
    const binary = atob("__GLB_BASE64__");
    const buffer = new ArrayBuffer(binary.length);
    const bytes = new Uint8Array(buffer);
    for (let i=0; i<binary.length; i++) bytes[i] = binary.charCodeAt(i);
    window.__phoenixStatus = "loading-model";
    const loader = new THREE.GLTFLoader();
    loader.parse(buffer, "", function(gltf){
      bird = gltf.scene;
      // Put the complete imported hierarchy under a clean transform root.
      // Recenter from the *post-scale world bounds*; Sketchfab rigs can have
      // very large bone/pivot offsets, so the original root position is not
      // a reliable visual center.
      const sourceBounds = new THREE.Box3().setFromObject(bird);
      const sourceSphere = sourceBounds.getBoundingSphere(new THREE.Sphere());
      const fitScale = sourceSphere.radius > 0 ? 1.55 / sourceSphere.radius : 1;
      const fitRoot = new THREE.Group();
      fitRoot.add(bird);
      fitRoot.scale.setScalar(fitScale);
      fitRoot.updateMatrixWorld(true);
      const fittedBounds = new THREE.Box3().setFromObject(fitRoot);
      const fittedCenter = fittedBounds.getCenter(new THREE.Vector3());
      fitRoot.position.sub(fittedCenter);
      fitRoot.updateMatrixWorld(true);
      const finalBounds = new THREE.Box3().setFromObject(fitRoot);
      const finalCenter = finalBounds.getCenter(new THREE.Vector3());
      const finalSize = finalBounds.getSize(new THREE.Vector3());

      // The previous view left the visible bird too small. Bring the camera
      // closer while keeping a safe margin inside the transparent 160px pet.
      const cameraDistance = Math.max(2.35, (1.55 / Math.sin(THREE.MathUtils.degToRad(camera.fov)/2)) * 0.62);
      camera.position.set(0, 0, cameraDistance);
      camera.lookAt(0, 0, 0);
      camera.near = 0.01;
      camera.far = 100;
      camera.updateProjectionMatrix();

      scene.add(fitRoot);
      if (gltf.animations && gltf.animations.length) {
        mixer = new THREE.AnimationMixer(bird);
        gltf.animations.forEach(clip => mixer.clipAction(clip).play());
      }
      window.__phoenixStatus = "loaded";
      let meshCount = 0;
      bird.traverse(node => { if (node.isMesh) meshCount++; });
      window.__phoenixModelInfo = JSON.stringify({
        meshes: meshCount,
        animations: gltf.animations.length,
        sourceRadius: sourceSphere.radius,
        fitScale: fitScale,
        finalCenter: finalCenter.toArray(),
        finalSize: finalSize.toArray(),
        cameraDistance: cameraDistance
      });
      console.info("Phoenix GLB loaded", window.__phoenixModelInfo);
    }, fail);

    // Expose a real framebuffer inspection hook for CI. "loaded" alone
    // only proves GLTF parsing; it does not prove the model is inside the camera.
    window.__phoenixInspect = function(){
      renderer.render(scene,camera);
      const gl = renderer.getContext();
      const w = renderer.domElement.width, h = renderer.domElement.height;
      const pixels = new Uint8Array(w*h*4);
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
      let visiblePixels = 0;
      for(let i=0;i<pixels.length;i+=4){
        if(pixels[i+3] > 8 && (pixels[i]+pixels[i+1]+pixels[i+2]) > 24) visiblePixels++;
      }
      return JSON.stringify({
        status: window.__phoenixStatus,
        renderCalls: renderer.info.render.calls,
        visiblePixels: visiblePixels,
        width: w, height: h,
        modelInfo: window.__phoenixModelInfo || null
      });
    };
    function resize(){
      const w=Math.max(1,window.innerWidth), h=Math.max(1,window.innerHeight);
      renderer.setSize(w,h,false);
      camera.aspect=w/h;
      camera.updateProjectionMatrix();
    }
    window.addEventListener("resize",resize); resize();
    function frame(){
      requestAnimationFrame(frame);
      const dt=clock.getDelta();
      if(mixer) mixer.update(dt);
      if(bird){
        fitRoot.rotation.y += 0.003;
        fitRoot.rotation.z = Math.sin(performance.now()*0.0008)*0.035;
      }
      renderer.render(scene,camera);
    }
    frame();
  } catch (error) { fail(error && error.stack ? error.stack : error); }
})();
</script></body></html>""".replace("__GLB_BASE64__", glb_b64)
            self.render_status = "page-loading"
            # QWebEngineView.setHtml() encodes HTML into a data URL and has
            # an approximately 2 MB URL limit. The base64 GLB exceeds it.
            # Write the self-contained viewer to disk instead; the model is
            # embedded in the HTML, so Chromium never needs to fetch a local GLB.
            self._viewer_dir = Path(tempfile.gettempdir()) / "CantaloupePhoenix"
            self._viewer_dir.mkdir(parents=True, exist_ok=True)
            self._viewer_html = self._viewer_dir / "phoenix_viewer.html"
            self._viewer_html.write_text(html, encoding="utf-8")
            self.view.load(QUrl.fromLocalFile(str(self._viewer_html.resolve())))
        except Exception as exc:
            self.load_error = str(exc)
            self.render_status = "python-error"

    def _on_load_finished(self, ok):
        if not ok:
            self.render_status = "page-load-failed"
            self.load_error = "Qt WebEngine không tải được trang hiển thị phượng"
            return
        self.view.page().runJavaScript(
            "window.__phoenixStatus || 'viewer-script-not-started'",
            self._set_render_status,
        )

    def _set_render_status(self, value):
        self.render_status = str(value)

    def refresh_render_status(self, callback=None):
        self.view.page().runJavaScript(
            "window.__phoenixStatus || 'viewer-script-not-started'",
            callback or self._set_render_status,
        )

    def set_size(self, value):
        self.size_px = max(10, min(500, int(value)))
        self.resize(self.size_px, self.size_px)

    def start_flying(self):
        screen = self.screen().availableGeometry() if self.screen() else self.frameGeometry()
        if not self.isVisible():
            self.move(screen.left()+screen.width()//3, screen.top()+screen.height()//3)
        self.show()
        self.raise_()
        self._choose_target()
        self._motion.start()
        self.refresh_render_status()

    def stop_flying(self):
        self._motion.stop()
        self.hide()

    def _choose_target(self):
        screen = self.screen().availableGeometry() if self.screen() else self.frameGeometry()
        margin = max(8, self.size_px//2)
        self._target = QPoint(
            random.randint(screen.left()+margin,max(screen.left()+margin,screen.right()-margin)),
            random.randint(screen.top()+margin,max(screen.top()+margin,screen.bottom()-margin)),
        )

    def _fly_step(self):
        p=self.pos()
        dx=self._target.x()-p.x();dy=self._target.y()-p.y()
        if abs(dx)+abs(dy)<max(18,self.size_px//3):
            self._choose_target()
            return
        self.move(
            p.x()+max(-8,min(8,int(dx*0.035))),
            p.y()+max(-8,min(8,int(dy*0.035))),
        )
