/* Original iPhone-style model and animation. Rendering uses Three.js (MIT). */
import * as THREE from './vendor/three.module.js';
const canvas=document.getElementById('phone'),state=document.getElementById('state'),pauseButton=document.getElementById('pause');
let renderer;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'low-power'});}catch(error){state.hidden=false;state.textContent='3D unavailable on this graphics driver';document.body.dataset.renderer='unavailable';pauseButton.hidden=true;throw error;}
renderer.setClearColor(0x000000);renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.25;
const scene=new THREE.Scene();const camera=new THREE.PerspectiveCamera(35,1,.1,50);camera.position.set(0,.12,4.8);
scene.add(new THREE.HemisphereLight(0xffffff,0x222222,3));
for(const [x,y,z,intensity] of [[3,4,5,6],[-4,2,1,4],[1,-2,-4,5]]){const light=new THREE.DirectionalLight(0xffffff,intensity);light.position.set(x,y,z);scene.add(light);}
const phone=new THREE.Group();scene.add(phone);phone.rotation.z=-.10;phone.rotation.y=Math.PI+.4;
function roundedShape(w,h,r){const s=new THREE.Shape(),x=-w/2,y=-h/2;s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);return s;}
function slab(w,h,d,r,material,z=0){const geo=new THREE.ExtrudeGeometry(roundedShape(w,h,r),{depth:d,steps:1,bevelEnabled:true,bevelSegments:3,bevelSize:.009,bevelThickness:.009,curveSegments:18});geo.center();const m=new THREE.Mesh(geo,material);m.position.z=z;phone.add(m);return m;}
const steel=new THREE.MeshPhysicalMaterial({color:0x9b9b9b,metalness:.92,roughness:.24});const black=new THREE.MeshPhysicalMaterial({color:0x090909,metalness:.15,roughness:.16,clearcoat:1,clearcoatRoughness:.1});const screenMat=new THREE.MeshPhysicalMaterial({color:0x020202,metalness:.16,roughness:.18,clearcoat:1});
slab(1.18,2.30,.16,.13,steel);slab(1.155,2.28,.025,.12,black,.105);slab(1.155,2.28,.025,.12,black,-.105);slab(1.055,1.70,.006,.018,screenMat,.126);
function disk(radius,x,y,z,material,back=false){const m=new THREE.Mesh(new THREE.CircleGeometry(radius,48),material);m.position.set(x,y,z);if(back)m.rotation.y=Math.PI;phone.add(m);return m;}
const darkSteel=new THREE.MeshStandardMaterial({color:0x505050,metalness:.75,roughness:.28});disk(.105,0,-.99,.126,darkSteel);disk(.088,0,-.99,.127,black);
const home=new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints([[-.027,-.027,0],[.027,-.027,0],[.027,.027,0],[-.027,.027,0]].map(v=>new THREE.Vector3(...v))),new THREE.LineBasicMaterial({color:0x777777}));home.position.set(0,-.99,.129);phone.add(home);
const speaker=slab(.22,.028,.004,.013,darkSteel,.129);speaker.position.y=1.015;disk(.023,-.235,1.015,.132,darkSteel);
// Rear camera and flash, correctly located on the top-left when viewing the back.
disk(.065,.43,.98,-.127,steel,true);disk(.045,.43,.98,-.129,new THREE.MeshPhysicalMaterial({color:0x020202,metalness:.2,roughness:.08}),true);disk(.021,.28,.98,-.13,new THREE.MeshStandardMaterial({color:0xeeeecc,emissive:0x444433}),true);
const loader=new THREE.TextureLoader();loader.load('./apple.svg',texture=>{texture.colorSpace=THREE.SRGBColorSpace;const logo=new THREE.Mesh(new THREE.PlaneGeometry(.31,.37),new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false}));logo.position.set(0,.46,-.15);logo.rotation.y=Math.PI;phone.add(logo);renderer.render(scene,camera);document.body.dataset.logo='loaded';},undefined,()=>{document.body.dataset.logo='unavailable';});
function textTexture(text){const c=document.createElement('canvas');c.width=512;c.height=128;const p=c.getContext('2d');p.fillStyle='#999';p.textAlign='center';p.font='50px Arial';p.fillText(text,256,80);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t;}
const name=new THREE.Mesh(new THREE.PlaneGeometry(.45,.112),new THREE.MeshBasicMaterial({map:textTexture('iPhone'),transparent:true,depthWrite:false}));name.position.set(0,-.75,-.132);name.rotation.y=Math.PI;phone.add(name);
// Side hardware and antenna divisions give the model real depth during rotation.
for(const y of [.55,.22]){const m=new THREE.Mesh(new THREE.CylinderGeometry(.039,.039,.024,28),steel);m.rotation.z=Math.PI/2;m.position.set(-.609,y,0);phone.add(m);}
const power=new THREE.Mesh(new THREE.BoxGeometry(.16,.025,.075),steel);power.position.set(.29,1.164,0);phone.add(power);
const seamMat=new THREE.MeshBasicMaterial({color:0x101010});for(const x of [-.596,.596])for(const y of [-.78,.73]){const seam=new THREE.Mesh(new THREE.BoxGeometry(.012,.018,.165),seamMat);seam.position.set(x,y,0);phone.add(seam);}
let paused=matchMedia('(prefers-reduced-motion: reduce)').matches,active=true,dragging=false,lastX=0,lastY=0,dragUntil=0,previous=0;
function pause(value){paused=value;pauseButton.textContent=paused?'Play':'Pause';pauseButton.setAttribute('aria-pressed',String(paused));pauseButton.setAttribute('aria-label',(paused?'Resume':'Pause')+' phone animation');document.body.dataset.paused=String(paused);}
pause(paused);pauseButton.addEventListener('click',()=>pause(!paused));canvas.addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();pause(!paused);}});
canvas.addEventListener('pointerdown',e=>{dragging=true;lastX=e.clientX;lastY=e.clientY;canvas.setPointerCapture(e.pointerId);});canvas.addEventListener('pointermove',e=>{if(!dragging)return;phone.rotation.y+=(e.clientX-lastX)*.012;phone.rotation.x=THREE.MathUtils.clamp(phone.rotation.x+(e.clientY-lastY)*.006,-.4,.4);lastX=e.clientX;lastY=e.clientY;dragUntil=performance.now()+2500;});for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,()=>dragging=false);
window.setPhoneActive=value=>{active=Boolean(value);previous=0;};
const resize=()=>{const r=canvas.getBoundingClientRect();if(!r.width||!r.height)return;renderer.setSize(r.width,r.height,false);camera.aspect=r.width/r.height;camera.updateProjectionMatrix();};new ResizeObserver(resize).observe(canvas);resize();
renderer.setAnimationLoop(now=>{const dt=previous?Math.min((now-previous)/1000,.06):0;previous=now;if(!active||document.hidden)return;if(!paused&&!dragging&&now>dragUntil)phone.rotation.y+=dt*Math.PI/9;renderer.render(scene,camera);document.body.dataset.rotation=phone.rotation.y.toFixed(3);});
document.body.dataset.renderer='three-webgl';document.body.dataset.meshes=String(phone.children.length);state.textContent='3D iPhone ready';
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();pause(true);document.body.dataset.renderer='context-lost';state.hidden=false;state.textContent='Graphics context paused';});
