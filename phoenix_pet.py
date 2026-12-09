# -*- coding: utf-8 -*-
"""Transparent animated 3D phoenix desktop pet for Cantaloupe App."""
import json, math, random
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
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setWindowTitle("Cantaloupe Phoenix")
        self.view = QWebEngineView(self)
        self.view.setAttribute(Qt.WA_TranslucentBackground, True)
        self.view.page().setBackgroundColor(Qt.transparent)
        self.view.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        self.view.settings().setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        self.resize(self.size_px, self.size_px)
        self._load_scene()
        self._target = QPoint(300, 180)
        self._motion = QTimer(self)
        self._motion.timeout.connect(self._fly_step)
        self._motion.setInterval(35)

    def _load_scene(self):
        model_uri = self.model_path.resolve().as_uri()
        html = r'''<!doctype html><html><head><meta charset="utf-8">
<style>html,body{margin:0;width:100%;height:100%;overflow:hidden;background:transparent}
canvas{display:block;width:100%;height:100%}</style>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
</head><body><script type="module">
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const scene=new THREE.Scene();
const camera=new THREE.PerspectiveCamera(34,1,0.1,100);
camera.position.set(0,0,5.5);
const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.setClearColor(0x000000,0);
renderer.outputColorSpace=THREE.SRGBColorSpace;
renderer.toneMapping=THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.25;
document.body.appendChild(renderer.domElement);
scene.add(new THREE.HemisphereLight(0xffe9c5,0x54220d,2.1));
const key=new THREE.DirectionalLight(0xffd08a,3.2);key.position.set(3,4,5);scene.add(key);
const rim=new THREE.PointLight(0xff4b12,2.2,12);rim.position.set(-3,1,2);scene.add(rim);
let mixer=null, bird=null;
const loader=new GLTFLoader();
loader.load(MODEL_URL,g=>{
 bird=g.scene;
 const box=new THREE.Box3().setFromObject(bird), center=box.getCenter(new THREE.Vector3()), size=box.getSize(new THREE.Vector3());
 bird.position.sub(center);
 const scale=3.25/Math.max(size.x,size.y,size.z);
 bird.scale.setScalar(scale);
 scene.add(bird);
 if(g.animations&&g.animations.length){mixer=new THREE.AnimationMixer(bird);g.animations.forEach(c=>mixer.clipAction(c).play());}
},undefined,e=>{document.body.dataset.error=String(e)});
const clock=new THREE.Clock();
function resize(){const w=innerWidth,h=innerHeight;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();}
addEventListener('resize',resize);resize();
function frame(){requestAnimationFrame(frame);const dt=clock.getDelta();if(mixer)mixer.update(dt);
 if(bird){bird.rotation.y+=0.003;bird.rotation.z=Math.sin(performance.now()*0.0008)*0.035;}
 renderer.render(scene,camera);}
frame();
</script></body></html>'''.replace("MODEL_URL", json.dumps(model_uri))
        self.view.setHtml(html, QUrl.fromLocalFile(str(self.model_path.parent) + "/"))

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

    def stop_flying(self):
        self._motion.stop()
        self.hide()

    def _choose_target(self):
        screen = self.screen().availableGeometry() if self.screen() else self.frameGeometry()
        margin = max(8, self.size_px//2)
        self._target = QPoint(random.randint(screen.left()+margin, max(screen.left()+margin,screen.right()-margin)),
                              random.randint(screen.top()+margin, max(screen.top()+margin,screen.bottom()-margin)))

    def _fly_step(self):
        p=self.pos()
        dx=self._target.x()-p.x(); dy=self._target.y()-p.y()
        if abs(dx)+abs(dy)<max(18,self.size_px//3):
            self._choose_target()
            return
        self.move(p.x()+max(-8,min(8,int(dx*0.035))),p.y()+max(-8,min(8,int(dy*0.035))))
