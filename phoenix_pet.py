# -*- coding: utf-8 -*-
"""Transparent animated 3D phoenix desktop pet for Cantaloupe App.

The imported Sketchfab rig is fitted through a dedicated root transform so
its visual bounds stay centered and large enough inside the desktop pet window.
"""
import base64
import random
import tempfile
import math
import time
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QPoint, QUrl, QEvent
from PySide6.QtWidgets import QWidget, QVBoxLayout
from PySide6.QtGui import QGuiApplication
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings, QWebEnginePage


def _spring_damper(value, velocity, target, tau, dt):
    """Critically damped spring step adapted from the App-4 flight controller."""
    tau = max(0.001, float(tau))
    dt = max(0.0, float(dt))
    omega = 2.0 / tau
    x = omega * dt
    decay = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
    offset = value - target
    motion = (velocity + omega * offset) * dt
    velocity = (velocity - omega * motion) * decay
    value = target + (offset + motion) * decay
    return value, velocity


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
        # Flight state is continuous: angular velocity and speed are eased,
        # rather than moving the window by independent pixel jumps.
        self._heading = 0.0
        self._turn_rate = 0.0
        self._turn_accel = 0.0
        self._speed = 0.0
        self._speed_accel = 0.0
        self._last_step = time.monotonic()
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

    let bird = null, mixer = null, bones = {}, chains = [];
    // Pivot riêng: xoay hướng bay và nghiêng thân mà không làm thay đổi
    // tư thế gốc/scale đã fit của mô hình GLB.
    const pivot = new THREE.Group();
    pivot.rotation.order = "ZXY";
    scene.add(pivot);
    const clock = new THREE.Clock();

    // Hạt bụi phép thuật đa sắc: pool cố định để không tạo/rò rỉ hàng nghìn object.
    const particleCount = 260;
    const particlePositions = new Float32Array(particleCount * 3);
    const particleColors = new Float32Array(particleCount * 3);
    const particleSizes = new Float32Array(particleCount);
    const particleBaseSizes = new Float32Array(particleCount);
    const particleAlphas = new Float32Array(particleCount);
    const particleVelocity = Array.from({length:particleCount},()=>new THREE.Vector3());
    const particleLife = new Float32Array(particleCount);
    const particleMaxLife = new Float32Array(particleCount);
    let particleCursor = 0, emitCarry = 0;
    const particleGeometry = new THREE.BufferGeometry();
    particleGeometry.setAttribute("position",new THREE.BufferAttribute(particlePositions,3).setUsage(THREE.DynamicDrawUsage));
    particleGeometry.setAttribute("pColor",new THREE.BufferAttribute(particleColors,3).setUsage(THREE.DynamicDrawUsage));
    particleGeometry.setAttribute("pSize",new THREE.BufferAttribute(particleSizes,1).setUsage(THREE.DynamicDrawUsage));
    particleGeometry.setAttribute("pAlpha",new THREE.BufferAttribute(particleAlphas,1).setUsage(THREE.DynamicDrawUsage));
    const particleMaterial = new THREE.ShaderMaterial({
      transparent:true, depthWrite:false, blending:THREE.AdditiveBlending,
      vertexShader:`attribute vec3 pColor; attribute float pSize; attribute float pAlpha;
        varying vec3 vColor; varying float vAlpha;
        void main(){ vColor=pColor; vAlpha=pAlpha;
          vec4 mv=modelViewMatrix*vec4(position,1.0);
          gl_PointSize=clamp(pSize*(150.0/max(1.0,-mv.z)),1.0,15.0);
          gl_Position=projectionMatrix*mv; }`,
      fragmentShader:`varying vec3 vColor; varying float vAlpha;
        void main(){ vec2 q=gl_PointCoord-vec2(0.5); float r=length(q);
          if(r>0.5) discard;
          float glow=exp(-r*r*24.0)*(1.0-smoothstep(0.25,0.5,r));
          gl_FragColor=vec4(vColor, vAlpha*glow); }`
    });
    const particleSystem = new THREE.Points(particleGeometry,particleMaterial);
    particleSystem.frustumCulled=false; scene.add(particleSystem);
    const magicPalette = [
      new THREE.Color(0xffd34e), new THREE.Color(0xff7a32),
      new THREE.Color(0xff3f68), new THREE.Color(0x9b6bff),
      new THREE.Color(0x42d9ff), new THREE.Color(0x8dffcf),
      new THREE.Color(0xfff4d6)
    ];
    function emitMagicParticle(){
      if(!bird) return;
      const i=particleCursor++ % particleCount;
      const p=pivot.localToWorld(new THREE.Vector3(-0.88+(Math.random()-.5)*.22,
        (Math.random()-.5)*.42, (Math.random()-.5)*.30));
      particlePositions[i*3]=p.x; particlePositions[i*3+1]=p.y; particlePositions[i*3+2]=p.z;
      const c=magicPalette[Math.floor(Math.random()*magicPalette.length)];
      particleColors[i*3]=c.r; particleColors[i*3+1]=c.g; particleColors[i*3+2]=c.b;
      particleBaseSizes[i]=2.0+Math.random()*3.8; particleSizes[i]=particleBaseSizes[i]; particleAlphas[i]=.9;
      particleLife[i]=particleMaxLife[i]=1.0+Math.random()*1.5;
      particleVelocity[i].set((- .12-Math.random()*.38)*pivot.scale.x, -.28-Math.random()*.62,
        (Math.random()-.5)*.55);
    }
    function updateMagicParticles(dt){
      if(bird){
        emitCarry+=dt*34;
        const n=Math.floor(emitCarry); emitCarry-=n;
        for(let k=0;k<n;k++) emitMagicParticle();
      }
      for(let i=0;i<particleCount;i++){
        if(particleLife[i]<=0) continue;
        particleLife[i]-=dt;
        const v=particleVelocity[i];
        v.y-=.18*dt; v.x+=(Math.random()-.5)*.10*dt;
        particlePositions[i*3]+=v.x*dt;
        particlePositions[i*3+1]+=v.y*dt;
        particlePositions[i*3+2]+=v.z*dt;
        const t=Math.max(0,particleLife[i]/particleMaxLife[i]);
        particleAlphas[i]=Math.min(1,t*2.2)*.82;
        particleSizes[i]=(2.0+Math.random()*0.4)*(0.55+0.45*t);
      }
      particleGeometry.attributes.position.needsUpdate=true;
      particleGeometry.attributes.pAlpha.needsUpdate=true;
      particleGeometry.attributes.pSize.needsUpdate=true;
    }
    const st = {om:{v:0,vel:0}, roll:{v:0,vel:0}, head:{v:0,vel:0}, hroll:{v:0,vel:0}, t:0};
    let desiredHeading = 0;
    let currentHeading = 0;
    let desiredFacing = 1;

    const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
    const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
    const ease = (dt, tau) => 1 - Math.exp(-dt / tau);
    // App-4 critically damped spring: smooth acceleration without overshoot.
    function sd(state, target, tau, dt) {
      const w = 2 / tau;
      const x = w * dt;
      const decay = 1 / (1 + x + .48*x*x + .235*x*x*x);
      const c = state.v - target;
      const motion = (state.vel + w*c) * dt;
      state.vel = (state.vel - w*motion) * decay;
      state.v = target + (c + motion) * decay;
      return state.v;
    }
    const byNum = (re, lo, hi) => Object.keys(bones)
      .filter(name => { const m=name.match(re); return m && +m[1]>=lo && +m[1]<=hi; })
      .sort((a,b) => +a.match(re)[1] - +b.match(re)[1])
      .map(name => bones[name]);
    function mkChain(list, gain, tau) {
      if (list.length) chains.push({b:list, g:gain, tau, s:list.map(()=>({v:0,vel:0}))});
    }

    // Nhận vector chuyển động thực trên desktop. Khi bay sang trái, lật
    // ngang mô hình thay vì xoay vòng 180 độ khiến phượng lộn bụng.
    window.__phoenixSetHeading = function(dx, dy) {
      if (Math.abs(dx) + Math.abs(dy) < 0.01) return;
      const rawHeading = Math.atan2(-dy, dx);
      desiredFacing = Math.cos(rawHeading) < 0 ? -1 : 1;
      desiredHeading = desiredFacing < 0
        ? (rawHeading > 0 ? rawHeading - Math.PI : rawHeading + Math.PI)
        : rawHeading;
    };

    // Áp delta trong không gian xương, theo thứ tự từ gốc tới ngọn.
    const Y = new THREE.Vector3(0,1,0);
    const X = new THREE.Vector3(1,0,0);
    const dq = (yaw, roll) => new THREE.Quaternion()
      .setFromAxisAngle(Y, yaw)
      .multiply(new THREE.Quaternion().setFromAxisAngle(X, roll));
    function applyDeltas(deltas) {
      const root = bones.b_Root_01;
      if (!root || !root.parent || !bird) return;
      bird.updateMatrixWorld(true);
      const parentWorld = new THREE.Quaternion();
      root.parent.getWorldQuaternion(parentWorld);
      const birdWorld = new THREE.Quaternion();
      bird.getWorldQuaternion(birdWorld);
      parentWorld.premultiply(birdWorld.invert());

      (function walk(bone, parentRotation) {
        const delta = deltas.get(bone);
        if (delta) {
          const localDelta = parentRotation.clone().invert()
            .multiply(delta)
            .multiply(parentRotation)
            .multiply(bone.quaternion);
          bone.quaternion.copy(localDelta);
        }
        const worldRotation = parentRotation.clone().multiply(bone.quaternion);
        bone.children.forEach(child => {
          if (child.isBone) walk(child, worldRotation);
        });
      })(root, parentWorld);
    }

    const binary = atob("__GLB_BASE64__");
    const buffer = new ArrayBuffer(binary.length);
    const bytes = new Uint8Array(buffer);
    for (let i=0; i<binary.length; i++) bytes[i] = binary.charCodeAt(i);
    window.__phoenixStatus = "loading-model";
    const loader = new THREE.GLTFLoader();
    loader.parse(buffer, "", function(gltf){
      bird = gltf.scene;
      // Cache đúng rig của GLB: cổ/đầu dẫn hướng, đuôi và các dải lông
      // được điều khiển theo chuỗi có độ trễ như bản thử nghiệm app-3.
      bird.traverse(node => {
        if (node.isBone) bones[node.name] = node;
        if (node.isSkinnedMesh || node.isMesh) node.frustumCulled = false;
      });
      bones.neck = ["b_Neck_0_03", "b_Neck_1_04", "b_Neck_2_05", "b_Head_06"]
        .map(name => bones[name]).filter(Boolean);
      mkChain(byNum(/^B_Tail_(\d+)_/, 0, 5), .13, .22);
      [[22,27],[28,33],[34,38],[39,43]].forEach((range, i) => {
        mkChain(byNum(/^B_Hair_(\d+)_/, range[0], range[1]), .07, .20 + i*.03);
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
      const dt = Math.min(clock.getDelta(), .05);
      st.t += dt;
      if (mixer) mixer.update(dt);
      if (bird) {
        // Nội suy góc theo đường ngắn nhất và giới hạn gia tốc quay.
        const angleDelta = wrap(desiredHeading - currentHeading);
        const desiredOmega = clamp(angleDelta * 1.8, -1.6, 1.6);
        sd(st.om, desiredOmega, .55, dt);
        currentHeading += st.om.v * dt;
        if (Math.abs(angleDelta) < .002 && Math.abs(st.om.v) < .01) {
          currentHeading = desiredHeading;
          st.om.v = st.om.vel = 0;
        }

        // Nghiêng thân theo tốc độ cua; biên độ nhỏ để không thể lộn/ngửa bụng.
        const rollTarget = -Math.atan(st.om.v / 5) * 1.2;
        sd(st.roll, rollTarget, .30, dt);
        pivot.rotation.set(st.roll.v, 0, currentHeading);
        pivot.scale.x = desiredFacing;

        // Đầu/cổ đón hướng trước thân một nhịp, sau đó tự cân bằng.
        const headTarget = clamp(angleDelta, -1, 1) * .75;
        sd(st.head, headTarget, .14, dt);
        sd(st.hroll, -st.roll.v * .55, .15, dt);
        const deltas = new Map();
        const neckWeights = [.20,.25,.25,.30];
        bones.neck.forEach((bone, i) => {
          deltas.set(bone, dq(st.head.v * neckWeights[i], st.hroll.v * neckWeights[i]));
        });

        // Mỗi đốt đuôi/lông nhận tín hiệu trễ bằng lò xo giảm chấn.
        chains.forEach((chain, k) => {
          const drive = -st.om.v * chain.g + Math.sin(st.t * 2.6 + k) * .012;
          chain.b.forEach((bone, i) => {
            const previous = i ? chain.s[i-1].v : drive;
            sd(chain.s[i], previous, chain.tau, dt);
            deltas.set(bone, dq(chain.s[i].v, 0));
          });
        });
        applyDeltas(deltas);
      }
      updateMagicParticles(dt);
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
        self._last_step = time.monotonic()
        self._turn_accel = 0.0
        self._speed_accel = 0.0
        self._choose_target()
        if not self._motion.isActive():
            self._motion.start()
        self.refresh_render_status()

    def stop_flying(self):
        self._motion.stop()
        self._speed = 0.0
        self._turn_rate = 0.0
        self._turn_accel = 0.0
        self._speed_accel = 0.0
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

        now = time.monotonic()
        dt = max(0.01, min(0.08, now - self._last_step))
        self._last_step = now

        position = self.pos()
        dx = self._target.x() - position.x()
        dy = self._target.y() - position.y()
        distance = math.hypot(dx, dy)

        # Đổi waypoint trước khi chạm đích để không có pha dừng/giật.
        if distance < max(90, self.size_px * 0.8):
            self._choose_target()
            dx = self._target.x() - position.x()
            dy = self._target.y() - position.y()
            distance = math.hypot(dx, dy)
        if distance < 1:
            return

        desired_heading = math.atan2(dy, dx)
        heading_error = math.atan2(
            math.sin(desired_heading - self._heading),
            math.cos(desired_heading - self._heading),
        )
        desired_turn_rate = max(-1.6, min(1.6, heading_error * 2.1))
        self._turn_rate, self._turn_accel = _spring_damper(
            self._turn_rate, self._turn_accel, desired_turn_rate, 0.55, dt
        )
        self._heading += self._turn_rate * dt

        # Giữ tốc độ nền ổn định, giảm nhẹ khi sắp tới waypoint.
        speed_target = 235.0 * max(0.62, min(1.0, distance / max(240.0, self.size_px * 1.8)))
        self._speed, self._speed_accel = _spring_damper(
            self._speed, self._speed_accel, speed_target, 0.42, dt
        )

        vx = math.cos(self._heading) * self._speed
        vy = math.sin(self._heading) * self._speed
        move_x = int(round(vx * dt))
        move_y = int(round(vy * dt))
        if move_x == 0 and abs(vx) > 1:
            move_x = 1 if vx > 0 else -1
        if move_y == 0 and abs(vy) > 1:
            move_y = 1 if vy > 0 else -1

        if move_x or move_y:
            self.move(position.x() + move_x, position.y() + move_y)
            self._sync_flight_heading(vx, vy)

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
                self._heading = math.atan2(delta.y(), delta.x())
                self._turn_rate = 0.0
                self._turn_accel = 0.0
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
