/* Original illustrative phone/tablet meshes; rendered using credited Three.js. */
import * as THREE from './vendor/three.module.js';
const canvas=document.getElementById('phone'),state=document.getElementById('state'),pauseButton=document.getElementById('pause');
let renderer;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'low-power'});}catch(error){state.hidden=false;state.textContent='3D unavailable on this graphics driver';document.body.dataset.renderer='unavailable';pauseButton.hidden=true;throw error;}
renderer.setClearColor(0x000000);renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.25;
const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(35,1,.1,50);camera.position.set(0,.12,4.8);scene.add(new THREE.HemisphereLight(0xffffff,0x222222,3));
for(const [x,y,z,intensity] of [[3,4,5,6],[-4,2,1,4],[1,-2,-4,5]]){const light=new THREE.DirectionalLight(0xffffff,intensity);light.position.set(x,y,z);scene.add(light);}
const phone=new THREE.Group();scene.add(phone);phone.rotation.z=-.1;phone.rotation.y=Math.PI+.4;
let current={family:'iPhone',product:'',modern:false},appleTexture=null;
function shape(w,h,r){const s=new THREE.Shape(),x=-w/2,y=-h/2;s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);return s;}
function slab(w,h,d,r,material,z=0){const geometry=new THREE.ExtrudeGeometry(shape(w,h,r),{depth:d,steps:1,bevelEnabled:true,bevelSegments:3,bevelSize:.009,bevelThickness:.009,curveSegments:18});geometry.center();const mesh=new THREE.Mesh(geometry,material);mesh.position.z=z;phone.add(mesh);return mesh;}
function disk(radius,x,y,z,material,back=false){const mesh=new THREE.Mesh(new THREE.CircleGeometry(radius,48),material);mesh.position.set(x,y,z);if(back)mesh.rotation.y=Math.PI;phone.add(mesh);return mesh;}
function textTexture(text){const c=document.createElement('canvas');c.width=512;c.height=128;const p=c.getContext('2d');p.fillStyle='#aaa';p.textAlign='center';p.font='50px Arial';p.fillText(text,256,80);const texture=new THREE.CanvasTexture(c);texture.colorSpace=THREE.SRGBColorSpace;return texture;}
function rebuild(){
 for(const child of [...phone.children]){child.traverse(item=>{if(item.geometry)item.geometry.dispose();if(item.material){for(const material of (Array.isArray(item.material)?item.material:[item.material])){if(material.map&&material.map!==appleTexture)material.map.dispose();material.dispose();}}});phone.remove(child);}
 const tablet=current.family==='iPad',w=tablet?1.68:1.18,h=2.3,depth=tablet ? .10 : .16,front=depth/2+.036,back=-front;
 const metal=new THREE.MeshPhysicalMaterial({color:0x999999,metalness:.9,roughness:.25}),black=new THREE.MeshPhysicalMaterial({color:0x090909,metalness:.15,roughness:.18,clearcoat:1}),screen=new THREE.MeshPhysicalMaterial({color:0x020202,metalness:.12,roughness:.17,clearcoat:1});
 slab(w,h,depth,.13,metal);slab(w-.025,h-.025,.025,.12,black,front-.011);slab(w-.025,h-.025,.025,.12,black,back+.011);
 slab(w-(current.modern ? .11 : .15),h-(current.modern ? .15 : .60),.006,current.modern ? .07 : .02,screen,front+.012);
 const dark=new THREE.MeshStandardMaterial({color:0x505050,metalness:.75,roughness:.3});
 if(!current.modern){disk(.095,0,-.995,front+.015,dark);disk(.078,0,-.995,front+.017,black);const speaker=slab(.22,.026,.004,.012,dark,front+.014);speaker.position.y=1.015;}else if(!tablet){const notch=slab(.35,.07,.008,.025,black,front+.018);notch.position.y=1.06;}
 disk(.022,-.20,1.02,front+.02,dark);
 if(current.modern&&!tablet){const cluster=slab(.35,.39,.03,.08,black,back-.025);cluster.position.set(w/2-.25,.89,back-.025);for(const y of [.81,.99]){disk(.070,w/2-.25,y,back-.048,metal,true);disk(.052,w/2-.25,y,back-.05,black,true);}}else{disk(.065,w/2-.15,.99,back-.017,metal,true);disk(.044,w/2-.15,.99,back-.020,black,true);}
 if(appleTexture){const logo=new THREE.Mesh(new THREE.PlaneGeometry(.31,.37),new THREE.MeshBasicMaterial({map:appleTexture,transparent:true,depthWrite:false}));logo.position.set(0,tablet ? .12 : .45,back-.025);logo.rotation.y=Math.PI;phone.add(logo);}
 const word=new THREE.Mesh(new THREE.PlaneGeometry(.45,.112),new THREE.MeshBasicMaterial({map:textTexture(current.family),transparent:true,depthWrite:false}));word.position.set(0,-.78,back-.02);word.rotation.y=Math.PI;phone.add(word);
 for(const y of [.55,.25]){const button=new THREE.Mesh(new THREE.BoxGeometry(.025,.12,depth*.55),metal);button.position.set(-w/2-.012,y,0);phone.add(button);}
 const power=new THREE.Mesh(new THREE.BoxGeometry(.16,.025,depth*.5),metal);power.position.set(.28,1.16,0);phone.add(power);
 document.body.dataset.deviceFamily=current.family;document.body.dataset.product=current.product;document.body.dataset.meshes=String(phone.children.length);canvas.setAttribute('aria-label','Interactive illustrative 3D '+current.family+' '+current.product+'. Drag to rotate; Space pauses.');renderer.render(scene,camera);
}
window.setDeviceModel=value=>{const family=['iPhone','iPad','iPod'].includes(value?.family)?value.family:'iPhone';current={family,product:String(value?.product||'').slice(0,40),modern:Boolean(value?.modern)};rebuild();};
rebuild();new THREE.TextureLoader().load('./apple.svg',texture=>{texture.colorSpace=THREE.SRGBColorSpace;appleTexture=texture;document.body.dataset.logo='loaded';rebuild();},undefined,()=>document.body.dataset.logo='unavailable');
let paused=matchMedia('(prefers-reduced-motion: reduce)').matches,active=true,dragging=false,lastX=0,lastY=0,dragUntil=0,previous=0;
function pause(value){paused=value;pauseButton.textContent=paused?'Play':'Pause';pauseButton.setAttribute('aria-pressed',String(paused));pauseButton.setAttribute('aria-label',(paused?'Resume':'Pause')+' device animation');document.body.dataset.paused=String(paused);}
pause(paused);pauseButton.addEventListener('click',()=>pause(!paused));canvas.addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();pause(!paused);}});canvas.addEventListener('pointerdown',e=>{dragging=true;lastX=e.clientX;lastY=e.clientY;canvas.setPointerCapture(e.pointerId);});canvas.addEventListener('pointermove',e=>{if(!dragging)return;phone.rotation.y+=(e.clientX-lastX)*.012;phone.rotation.x=THREE.MathUtils.clamp(phone.rotation.x+(e.clientY-lastY)*.006,-.4,.4);lastX=e.clientX;lastY=e.clientY;dragUntil=performance.now()+2500;});for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,()=>dragging=false);
window.setPhoneActive=value=>{active=Boolean(value);previous=0;};const resize=()=>{const r=canvas.getBoundingClientRect();if(!r.width||!r.height)return;renderer.setSize(r.width,r.height,false);camera.aspect=r.width/r.height;camera.updateProjectionMatrix();};new ResizeObserver(resize).observe(canvas);resize();
renderer.setAnimationLoop(now=>{const dt=previous?Math.min((now-previous)/1000,.06):0;previous=now;if(!active||document.hidden)return;if(!paused&&!dragging&&now>dragUntil)phone.rotation.y+=dt*Math.PI/9;renderer.render(scene,camera);document.body.dataset.rotation=phone.rotation.y.toFixed(3);});document.body.dataset.renderer='three-webgl';
canvas.addEventListener('webglcontextlost',event=>{event.preventDefault();pause(true);document.body.dataset.renderer='context-lost';state.hidden=false;state.textContent='Graphics context paused';});
