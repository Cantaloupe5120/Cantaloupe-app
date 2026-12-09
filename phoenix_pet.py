# -*- coding: utf-8 -*-
"""Transparent animated 3D phoenix desktop pet for Cantaloupe App.

The imported Sketchfab rig is fitted through a dedicated root transform so
its visual bounds stay centered and large enough inside the desktop pet window.
"""
import base64
import random
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QPoint, QUrl, QEvent
from PySide6.QtWidgets import QWidget, QVBoxLayout
from PySide6.QtGui import QGuiApplication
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
        # Let the top-level pet receive mouse events so it can be dragged.
        self.view.setAttribute(Qt.WA_TransparentForMouseEvents, True)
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
        self._dragging = False
        self._drag_offset = QPoint()
        self.setCursor(Qt.OpenHandCursor)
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
    // Pivot is the only object moved/rotated for flight. The imported GLB
    // keeps its own fitted scale and centered local position.
    const pivot = new THREE.Group();
    scene.add(pivot);
    const clock = new THREE.Clock();
    // The imported phoenix faces +X in its authored pose. Keep its nose
    // aligned with the actual desktop flight vector, using a smooth turn.
    let desiredHeading = 0;
    let currentHeading = 0;
    let desiredFacing = 1;
    let neckBones = [];
    window.__phoenixSetHeading = function(dx, dy) {
      if (Math.abs(dx) + Math.abs(dy) < 0.01) return;
      // Qt screen Y grows downward; Three.js world Y grows upward.
      const rawHeading = Math.atan2(-dy, dx);
      // Never rotate the bird through an upside-down half-turn. For leftward
      // travel, mirror it horizontally and keep its pitch within +/- 90 deg.
      desiredFacing = Math.cos(rawHeading) < 0 ? -1 : 1;
      desiredHeading = desiredFacing < 0
        ? (rawHeading > 0 ? rawHeading - Math.PI : rawHeading + Math.PI)
        : rawHeading;
    };
    const binary = atob("__GLB_BASE64__");
    const buffer = new ArrayBuffer(binary.length);
    const bytes = new Uint8Array(buffer);
    for (let i=0; i<binary.length; i++) bytes[i] = binary.charCodeAt(i);
    window.__phoenixStatus = "loading-model";
    const loader = new THREE.GLTFLoader();
    loader.parse(buffer, "", function(gltf){
      bird = gltf.scene;
      // Cache the neck chain for a subtle anticipatory head turn layered
      // over the GLB's own wing/body animation.
      ["b_Neck_0_03", "b_Neck_1_04", "b_Neck_2_05", "b_Head_06"].forEach(name => {
        const bone = bird.getObjectByName(name);
        if (bone) neckBones.push(bone);
      });
      // 1) Normalize the GLB itself first (not the flight pivot).
      const targetSize = 2.0;
      let box = new THREE.Box3().setFromObject(bird);
      const sourceSize = box.getSize(new THREE.Vector3());
      const maxDim = Math.max(sourceSize.x, sourceSize.y, sourceSize.z) || 1;
      const fitScale = targetSize / maxDim;
      bird.scale.multiplyScalar(fitScale);

      // 2) Update matrices and measure the actual bounds again after scaling.
      bird.updateMatrixWorld(true);
      box = new THREE.Box3().setFromObject(bird);
      const center = box.getCenter(new THREE.Vector3());
      const fittedSize = box.getSize(new THREE.Vector3());

      // 3) Move the model's local root so its measured center is at origin.
      // Flight/rotation is kept separate on pivot, never on the GLB root.
      bird.position.sub(center);
      bird.updateMatrixWorld(true);
      pivot.add(bird);

      // A 5-unit camera distance leaves margin around a 2-unit model while
      // keeping it visually prominent in the square desktop-pet viewport.
      camera.position.set(0, 0, 5);
      camera.lookAt(0, 0, 0);
      camera.near = 0.01;
      camera.far = 100;
      camera.updateProjectionMatrix();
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
        sourceSize: sourceSize.toArray(),
        maxDimension: maxDim,
        targetSize: targetSize,
        fitScale: fitScale,
        fittedSize: fittedSize.toArray(),
        centeredPosition: bird.position.toArray(),
        cameraDistance: camera.position.z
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
        // Shortest-path angular interpolation prevents sudden flips at +/-PI.
        const angleDelta = Math.atan2(
          Math.sin(desiredHeading - currentHeading),
          Math.cos(desiredHeading - currentHeading)
        );
        currentHeading += angleDelta * Math.min(1, dt * 5.5);
        turnAmount = Math.max(-1, Math.min(1, angleDelta * 2.2));
        pivot.rotation.z = currentHeading;
        pivot.scale.x = desiredFacing;
        // A tiny neck/head lead makes the phoenix look where it is going
        // just before the body completes its turn, without replacing its rig.
        if (neckBones.length) {
          const headLead = Math.max(-0.16, Math.min(0.16, turnAmount * 0.16));
          neckBones.forEach((bone, index) => {
            const influence = index === neckBones.length - 1 ? 1.0 : 0.55;
            bone.quaternion.multiply(
              new THREE.Quaternion().setFromAxisAngle(
                new THREE.Vector3(0, 0, 1), headLead * influence
              )
            );
          });
        }
        // Keep the model upright: do not roll around its longitudinal X axis.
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

    def _screen_geometries(self):
        # Use every connected display, not QWidget.screen() (which only
        # returns the monitor currently containing this window).
        return [screen.availableGeometry() for screen in QGuiApplication.screens()
                if screen and screen.availableGeometry().isValid()]

    def start_flying(self):
        screens = self._screen_geometries()
        if not self.isVisible():
            if screens:
                area = screens[0]
                self.move(area.left() + max(0, (area.width()-self.width())//3),
                          area.top() + max(0, (area.height()-self.height())//3))
            else:
                self.move(100, 100)
        self.show()
        self.raise_()
        self._choose_target()
        if not self._motion.isActive():
            self._motion.start()
        self.refresh_render_status()

    def stop_flying(self):
        self._motion.stop()
        self.hide()

    def _choose_target(self):
        screens = self._screen_geometries()
        if not screens:
            screens = [self.frameGeometry()]
        current_center = self.frameGeometry().center()
        current_screen = next((i for i, area in enumerate(screens)
                               if area.contains(current_center)), None)

        # Prefer the other monitor so the phoenix regularly crosses displays.
        if len(screens) > 1 and current_screen is not None and random.random() < 0.72:
            choices = [i for i in range(len(screens)) if i != current_screen]
            area = screens[random.choice(choices)]
        else:
            area = random.choice(screens)

        margin = 6
        min_x = area.left() + margin
        min_y = area.top() + margin
        max_x = area.right() - self.width() + 1 - margin
        max_y = area.bottom() - self.height() + 1 - margin
        if max_x < min_x:
            min_x = max_x = area.left() + max(0, (area.width()-self.width())//2)
        if max_y < min_y:
            min_y = max_y = area.top() + max(0, (area.height()-self.height())//2)

        candidate = QPoint(random.randint(min_x, max_x), random.randint(min_y, max_y))
        # Avoid choosing a point almost on top of the current one; otherwise
        # short hops can look like the bird has stopped.
        for _ in range(8):
            dx = candidate.x() - self.x()
            dy = candidate.y() - self.y()
            if (dx*dx + dy*dy) >= max(220, self.size_px*1.4)**2:
                break
            candidate = QPoint(random.randint(min_x, max_x), random.randint(min_y, max_y))
        self._target = candidate

    def _fly_step(self):
        if self._dragging or not self.isVisible():
            return
        p = self.pos()
        dx = self._target.x() - p.x()
        dy = self._target.y() - p.y()
        distance = (dx*dx + dy*dy) ** 0.5

        if distance <= 2:
            self.move(self._target)
            self._choose_target()
            return

        # Constant non-zero movement prevents integer rounding from freezing
        # the pet near a waypoint. Reaching one waypoint immediately creates
        # another, so flight never enters a permanent idle state.
        step = min(distance, max(3.0, min(12.0, distance * 0.075)))
        move_x = int(round(dx / distance * step))
        move_y = int(round(dy / distance * step))
        if move_x == 0 and dx:
            move_x = 1 if dx > 0 else -1
        if move_y == 0 and dy:
            move_y = 1 if dy > 0 else -1
        self.move(p.x() + move_x, p.y() + move_y)
        self._sync_flight_heading(dx, dy)

    def _sync_flight_heading(self, dx, dy):
        # Pass the real desktop movement vector to the WebGL scene. The
        # viewer eases the turn so the phoenix's head never points backward.
        self.view.page().runJavaScript(
            "window.__phoenixSetHeading && window.__phoenixSetHeading(%s,%s)" %
            (float(dx), float(dy))
        )

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._motion.stop()
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging and (event.buttons() & Qt.LeftButton):
            next_pos = event.globalPosition().toPoint() - self._drag_offset
            delta = next_pos - self.pos()
            self.move(next_pos)
            if delta.x() or delta.y():
                self._sync_flight_heading(delta.x(), delta.y())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self.setCursor(Qt.OpenHandCursor)
            self._choose_target()
            if self.isVisible():
                self._motion.start()
            event.accept()
            return
        super().mouseReleaseEvent(event)
