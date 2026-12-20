import {finishes} from './finishes.js?startup=1';
import * as THREE from './three.module.js';
import {SoftwareRenderer} from './software-renderer.js?panorama=1';
const $=id=>document.getElementById(id);
let canvas=$('view');
let renderer;
const boot=window.tanfieldBoot;
await boot.step('Starting WebGL');
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'});}catch(e){
 await boot.step('WebGL unavailable, starting software view');
 const c=canvas.cloneNode();canvas.replaceWith(c);canvas=c;renderer=new SoftwareRenderer(canvas);document.getElementById('position').textContent='Software view · 1.65 m';}
boot.graphics(renderer.isSoftware ? 'Software view' : 'WebGL');
canvas.addEventListener('webglcontextlost',()=>boot.fail('WebGL graphics context lost'));
await boot.step('Building the office shell');
renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
renderer.outputColorSpace=THREE.SRGBColorSpace;
renderer.toneMapping=THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.12;
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate=false;
const scene=new THREE.Scene();scene.background=new THREE.Color('#cfdae0');
scene.fog=new THREE.FogExp2(0xc6d4dc,0.0055);
const camera=new THREE.PerspectiveCamera(66,1,.04,450);
const hemi=new THREE.HemisphereLight(0xe8f4ff,0xbbb4a8,2.0);scene.add(hemi);
const sun=new THREE.DirectionalLight(0xfff4e2,2.05);sun.position.set(-35,65,50);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);sun.shadow.camera.left=-45;sun.shadow.camera.right=45;sun.shadow.camera.top=45;sun.shadow.camera.bottom=-45;sun.shadow.camera.near=1;sun.shadow.camera.far=160;sun.shadow.bias=-.0003;sun.shadow.normalBias=.025;scene.add(sun);
const fill=new THREE.DirectionalLight(0xffffff,.55);fill.position.set(20,12,-30);scene.add(fill);
// Site selection. With no site the method 1.2 Tanfield shell below is used as it was.
// Any other site is built from data/<site>/shell.json, written by the spaceplanner
// pipeline from that project's frozen base DXF.
const params=new URLSearchParams(location.search);
// A site can be named in the query, in the hash (the site picker uses #site=, which
// survives hosts that drop query strings) or in the page's meta tag.
const hashSite=(location.hash.match(/site=([a-z0-9-]*)/)||[])[1];
let picked=null;try{picked=sessionStorage.getItem('spaceplanner-site')}catch{}
let siteId=(params.get('site')??hashSite??picked??document.querySelector('meta[name="spaceplanner-site"]')?.content??'').trim();
if(siteId==='tanfield-f3')siteId='';
if(siteId&&!/^[a-z0-9-]+$/.test(siteId))throw new Error('Unknown site '+siteId);
let site=null;
if(siteId){
 await boot.step('Loading the site data');
 const get=async f=>{const r=await fetch('data/'+siteId+'/'+f,{cache:'no-cache'});if(!r.ok)throw new Error(f+' '+r.status);return r.json()};
 site=await get('site.json');site.id=siteId;site.shell=await get('shell.json');
 const {applySiteText}=await import('./site.js');applySiteText(site);
}
const store=k=>(siteId||'tanfield')+'-'+k;
// Door leaves, so the main entrance can be shown open.
const doorLeaves=[],glassRuns=[];let openDoorMid=null,approachZone=null;
// Outside the floor you may only stand in the doorway strip in front of the main entrance.
function inApproach(x,z){if(!approachZone)return false;const {mid,t,n,w}=approachZone,dx=x-mid.x,dz=z-mid.y;return Math.abs(dx*t.x+dz*t.y)<=w/2-.12&&-(dx*n.x+dz*n.y)>=-.05&&-(dx*n.x+dz*n.y)<=1.6}
// The main entrance viewpoint is written by the pipeline for every site (views.json).
const entranceView=await fetch(siteId?'data/'+siteId+'/views.json':'data/views.json',{cache:'no-cache'}).then(r=>r.ok?r.json():null).then(v=>v?.entrance||null).catch(()=>null);
import('./site.js').then(m=>m.sitePicker(siteId)).catch(()=>{});

const sourceScale=200*25.4/72/1000;
const point=(x,y)=>new THREE.Vector2((x-500)*sourceScale,(y-440)*sourceScale);
const P=(x,y)=>point(x,y);
const arr=pts=>pts.map(q=>point(...q));
const floorPts=site?site.shell.boundary.map(([x,z])=>new THREE.Vector2(x,z)):arr([[638.34,287.72],[620.4,282.38],[619.74,282.2],[602.1,273.98],[585.84,263.42],[579.96,258.62],[562.92,242.84],[388.14,242.84],[315.84,242.84],[289.5,243.2],[256.14,276.5],[266.76,286.7],[240.18,312.92],[299.52,372.8],[477.06,550.34],[509.82,583.1],[536.1,556.46],[546.54,566.84],[585.6,527.72],[637.38,527.72],[637.32,604.46],[652.02,604.16],[651.78,641.54],[757.74,641.90],[762.06,628.16],[762.06,336.38],[735.36,336.38],[735.36,277.46],[733.5,274.34],[732.54,274.4],[714.9,282.44],[696.24,287.90],[677.82,290.54],[676.98,290.6],[659.1,290.6],[657.6,290.54],[639.18,288.14]]);
const exterior=new THREE.Group(), shell=new THREE.Group(), ceilingGroup=new THREE.Group(), overviewGroup=new THREE.Group(), atrium=new THREE.Group();scene.add(exterior,shell,ceilingGroup,overviewGroup,atrium);
const mat=(colour,roughness=.86,extra={})=>new THREE.MeshStandardMaterial({color:colour,roughness,...extra});
const offwhite=mat(0xf0f0ed), wallMat=mat(0xe6e6e3), trim=mat(0xc5c9ca), mullion=mat(0x8c969c,.55), columnMat=mat(0xe8e9e7), roofMat=mat(0xdfe0df), metal=mat(0xb8bec1,.6), glassMat=mat(0xb7ccd8,.1,{transparent:true,opacity:.14,depthWrite:false,side:THREE.DoubleSide,metalness:.05});
const whiteLight=new THREE.MeshBasicMaterial({color:0xf7fbff});
const geoBox=new THREE.BoxGeometry(1,1,1);
function box(parent,x,y,z,w,h,d,m,angle=0,shadow=true){let mesh=new THREE.Mesh(geoBox,m);mesh.position.set(x,y,z);mesh.scale.set(w,h,d);mesh.rotation.y=angle;mesh.castShadow=shadow;mesh.receiveShadow=true;parent.add(mesh);return mesh}
function segment(parent,a,b,y,height,depth,m,shadow=true){const dx=b.x-a.x,dz=b.y-a.y;return box(parent,(a.x+b.x)/2,y,(a.y+b.y)/2,Math.hypot(dx,dz),height,depth,m,-Math.atan2(dz,dx),shadow)}
function canvasTexture(size,paint){const c=document.createElement('canvas');c.width=c.height=size;paint(c.getContext('2d'),size);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());return t}
let seed=72;function rnd(){seed=(seed*1664525+1013904223)>>>0;return seed/4294967296}
const floorTex=canvasTexture(256,(c,s)=>{c.fillStyle='#d9dcdb';c.fillRect(0,0,s,s);for(let i=0;i<6500;i++){let a=0.025+rnd()*.08;c.fillStyle=rnd()<.5?'rgba(100,109,111,'+a+')':'rgba(255,255,255,'+a+')';c.fillRect(rnd()*s,rnd()*s,1+rnd()*2,1+rnd()*2)}c.strokeStyle='#bfc5c5';c.lineWidth=1.1;c.strokeRect(.6,.6,s-1.2,s-1.2)});
floorTex.repeat.set(1/.6,1/.6);
const floorMat=mat(0xffffff,.98,{map:floorTex});
function floorShape(points,y,material,parent){const shape=new THREE.Shape();points.forEach((p,i)=>i?shape.lineTo(p.x,-p.y):shape.moveTo(p.x,-p.y));shape.closePath();let g=new THREE.ShapeGeometry(shape);const mesh=new THREE.Mesh(g,material);mesh.rotation.x=-Math.PI/2;mesh.position.y=y;mesh.receiveShadow=true;mesh.userData.planPolygon=points.map(q=>[q.x,-q.y,0]);parent.add(mesh);return mesh}
const deck=floorShape(floorPts,0,floorMat,shell);
floorShape(floorPts,-.02,mat(0xb2b9bc,.9,{side:THREE.DoubleSide}),shell);
// Storey heights come from the shell data (levels); Tanfield keeps its brochure 2.7 m.
const H=site?.shell?.levels?.clearHeightM??2.7,DH=site?.shell?.levels?.doorHeadM??2.1;
const soffit=floorShape(floorPts,H,mat(0xe9eae8,.88,{side:THREE.DoubleSide}),ceilingGroup);
const outlinePts=floorPts.map(p=>new THREE.Vector3(p.x,0.016,p.y));outlinePts.push(outlinePts[0]);const outline=new THREE.Line(new THREE.BufferGeometry().setFromPoints(outlinePts),new THREE.LineBasicMaterial({color:0x9ca6a9}));shell.add(outline);
function wall(a,b){segment(shell,a,b,H/2,H,.14,wallMat);segment(shell,a,b,.055,.11,.17,trim)}
function glazing(a,b,{internal=false,sillM=null}={}){const len=a.distanceTo(b);if(len<.12)return;const sill=sillM??(internal?.06:.38),head=.17,gh=H-sill-head;
  segment(shell,a,b,sill/2,sill,.16,wallMat);segment(shell,a,b,H-head/2,head,.16,offwhite);const pane=segment(shell,a,b,sill+gh/2,gh,.045,glassMat,false),bars=[];
  const n=Math.max(1,Math.round(len/1.48));for(let i=0;i<=n;i++){const t=i/n,p=a.clone().lerp(b,t);bars.push(box(shell,p.x,sill+gh/2,p.y,.052,gh,.086,mullion,-Math.atan2(b.y-a.y,b.x-a.x),false))}
  glassRuns.push({a:a.clone(),b:b.clone(),pane,bars,sill,gh})
  if(!internal)segment(shell,a,b,sill+.035,.07,.17,trim,false)
}
function door(a,b){const len=a.distanceTo(b);segment(shell,a,b,(DH+H)/2,H-DH,.14,wallMat);const leaf=segment(shell,a,b,DH/2,DH,.065,mat(0xe3e5e4,.78));const side=a.clone().lerp(b,.88);const handle=box(shell,side.x,1.02,side.y,.075,.045,.16,metal);doorLeaves.push({a:a.clone(),b:b.clone(),leaf,handle})}
const columns=[];let curved=[],daylight=[],mapWindows=[];
if(site){
 const {buildShell}=await import('./site.js');
 ({daylight}=buildShell({THREE,data:site.shell,height:H,sillM:site.finishes?.glazingSillM,shell,columns,wall,glazing,door,box,trim,columnMat,floorPts}));
}else{
// Fixed shell walls and actual glazed portions, inferred from the letting plan.
const polyWall=ps=>{let q=arr(ps);for(let i=1;i<q.length;i++)wall(q[i-1],q[i])};
polyWall([[240.18,312.92],[266.76,286.7],[256.14,276.5],[289.5,243.2]]);
// Glazing along the main exterior edge and short outer facade.
glazing(P(240.18,312.92),P(509.82,583.1));
glazing(P(651.78,641.54),P(757.74,641.90));
polyWall([[509.82,583.1],[536.1,556.46],[546.54,566.84],[585.6,527.72],[619.5,527.72]]);
// Entrance door to Stair 4 from the shell.
door(P(619.5,527.72),P(637.38,527.72));
polyWall([[637.38,527.72],[637.32,604.46],[652.02,604.16],[651.78,641.54]]);
polyWall([[757.74,641.9],[762.06,628.16],[762.06,336.38],[735.36,336.38],[735.36,277.46],[733.5,274.34]]);
// Internal atrium frontage follows the documented curved edge; non-exterior views.
curved=arr([[579.96,258.62],[585.84,263.42],[602.1,273.98],[619.74,282.2],[638.34,287.72],[657.6,290.54],[676.98,290.6],[696.24,287.9],[714.9,282.44],[732.54,274.4],[733.5,274.34]]);
for(let i=1;i<curved.length;i++)glazing(curved[i-1],curved[i],{internal:true});
polyWall([[315.84,242.84],[562.92,242.84],[579.96,258.62]]);
door(P(289.5,243.2),P(315.84,242.84));
// Existing round and octagonal structural columns (centres extracted from PDF).
function column(x,y,r,round=true){let p=P(x,y);const c=new THREE.Mesh(new THREE.CylinderGeometry(r,r,H,round?24:8),columnMat);c.position.set(p.x,H/2,p.y);c.rotation.y=Math.PI/8;c.castShadow=true;c.receiveShadow=true;shell.add(c);columns.push({x:p.x,z:p.y,r});let base=new THREE.Mesh(new THREE.CylinderGeometry(r+.022,r+.022,.06,round?24:8),trim);base.position.set(p.x,.03,p.y);shell.add(base)}
[[285,346.6],[380.7,442.2],[476.4,538],[763.2,633.9]].forEach(q=>column(...q,.40,true));
[[380.7,251.5],[572.1,251.5],[572.1,442.3],[763.3,442.3]].forEach(q=>column(...q,.55,false));
}
// Suspended ceiling grid and simple linear lights, visually restrained.
function inside(x,z){let ok=false;for(let i=0,j=floorPts.length-1;i<floorPts.length;j=i++){let a=floorPts[i],b=floorPts[j];if((a.y>z)!=(b.y>z)&&x<(b.x-a.x)*(z-a.y)/(b.y-a.y)+a.x)ok=!ok}return ok}
const ceilGridMat=new THREE.LineBasicMaterial({color:0xd5d9d8,transparent:true,opacity:.72});
let gridSegments=[];let pitchGrid=1.2;
const xs=floorPts.map(p=>p.x),zs=floorPts.map(p=>p.y);
const B={minX:Math.min(...xs),maxX:Math.max(...xs),minZ:Math.min(...zs),maxZ:Math.max(...zs)};
const G=site?{x0:Math.floor(B.minX),x1:Math.ceil(B.maxX),z0:Math.floor(B.minZ),z1:Math.ceil(B.maxZ)}:{x0:-19,x1:20,z0:-15,z1:15};
const LG=site?{x0:G.x0+1.2,x1:G.x1,z0:G.z0+1.2,z1:G.z1}:{x0:-16,x1:19,z0:-13,z1:14};
for(let x=G.x0;x<G.x1;x+=pitchGrid){let start=null;for(let z=G.z0;z<=G.z1;z+=.12){let ok=inside(x,z);if(ok&&start===null)start=z;if(!ok&&start!==null){gridSegments.push(x,H-.006,start,x,H-.006,z-.12);start=null}}}
for(let z=G.z0;z<G.z1;z+=pitchGrid){let start=null;for(let x=G.x0;x<=G.x1;x+=.12){let ok=inside(x,z);if(ok&&start===null)start=x;if(!ok&&start!==null){gridSegments.push(start,H-.007,z,x-.12,H-.007,z);start=null}}}
const gridGeo=new THREE.BufferGeometry();gridGeo.setAttribute('position',new THREE.Float32BufferAttribute(gridSegments,3));ceilingGroup.add(new THREE.LineSegments(gridGeo,ceilGridMat));
for(let x=LG.x0;x<LG.x1;x+=4.8)for(let z=LG.z0;z<LG.z1;z+=3.6)if(inside(x-.7,z)&&inside(x+.7,z))box(ceilingGroup,x,H-.012,z,1.2,.018,.18,whiteLight,0,false);

if(!site){
// Atrium context: the curved interior frontage looks to a shared gallery, not the city.
let ap=arr([[562,213],[730,213],[745,263],[730,270],[712,277],[696,282],[677,285],[658,285],[639,282],[620,277],[600,268],[581,255]]);
floorShape(ap,-.015,mat(0xe0e2df),atrium);
const atriumWall=arr([[562,213],[595,200],[667,195],[730,214],[745,263]]);
for(let i=1;i<atriumWall.length;i++)segment(atrium,atriumWall[i-1],atriumWall[i],2.7,5.4,.22,offwhite);
let railing=arr([[583,239],[599,227],[621,220],[645,216],[670,216],[693,220],[713,229],[730,242]]);
for(let i=1;i<railing.length;i++){segment(atrium,railing[i-1],railing[i],.53,1.03,.05,glassMat,false);segment(atrium,railing[i-1],railing[i],1.08,.045,.055,metal,false)}
box(atrium,11,4.5,-17,15,.2,10,mat(0xd9dede,.85));
await boot.step('Preparing the window views');
import('./panorama.js').then(({loadPanorama})=>loadPanorama(exterior,renderer))
 .then(()=>{boot.log('Exterior panorama ready');$('panoStatus').textContent='360° panorama loaded';})
 .catch(()=>{boot.log('Exterior image unavailable');$('panoStatus').textContent='Exterior image unavailable. Reload to try again.';});
const edgeA=P(240.18,312.92),edgeB=P(509.82,583.1);
const direction=edgeB.clone().sub(edgeA).normalize(), outward=new THREE.Vector2(-direction.y,direction.x);
// Lower outer terrace and thin parapet beside the main facade.
const terraceA=edgeA.clone().addScaledVector(outward,.55),terraceB=edgeB.clone().addScaledVector(outward,.55);
segment(exterior,terraceA,terraceB,-.19,.24,1.35,mat(0xb6b6b0),false);
segment(exterior,terraceA.clone().addScaledVector(outward,.7),terraceB.clone().addScaledVector(outward,.7),.12,.32,.13,mat(0xc8c9c4),false);
let bottomA=P(651.78,641.54),bottomB=P(757.74,641.9);mapWindows=[[edgeA,edgeB],[bottomA,bottomB]];
segment(exterior,bottomA.clone().add(new THREE.Vector2(0,.55)),bottomB.clone().add(new THREE.Vector2(0,.55)),-.19,.24,1.4,mat(0xb6b6b0),false);
}else{mapWindows=daylight.map(d=>[new THREE.Vector2(...d.a),new THREE.Vector2(...d.b)]);
 const mid=new THREE.Vector2((B.minX+B.maxX)/2,(B.minZ+B.maxZ)/2),ctx3=site.context;
 const plain=async()=>{const {buildBackdrop}=await import('./site.js');buildBackdrop({THREE,group:exterior,centre:mid,floorLevelM:site.floorLevelM})};
 const status=t=>{const el=$('panoStatus');if(el)el.textContent=t};
 if(ctx3?.image)import('./panorama.js').then(({loadPanorama})=>loadPanorama(exterior,renderer,{url:'data/'+siteId+'/'+ctx3.image,startDeg:ctx3.startDeg,centre:[mid.x,1.65,mid.y],radius:ctx3.radiusM||64}))
  .then(()=>{boot.log('Exterior panorama ready');status('360° panorama loaded')})
  .catch(()=>{boot.log('Exterior image unavailable');status('Exterior image unavailable. Reload to try again.');plain()});
 else await plain()}
// Overview base makes plan legible.
floorShape(floorPts,-.12,mat(0xaeb8bc,.9,{side:THREE.DoubleSide}),overviewGroup);
overviewGroup.visible=false;

// Navigation state
let mode='walk', ceilingOn=true, exteriorOn=true, yaw=0,pitch=0;
const centre2=new THREE.Vector2((B.minX+B.maxX)/2,(B.minZ+B.maxZ)/2);
const homeRadius=site?Math.max(30,1.25*Math.max(B.maxX-B.minX,B.maxZ-B.minZ)):48;
let walkPos=site?centre2.clone():P(611,476);let orbitYaw=-.65,orbitPitch=.95,orbitRadius=homeRadius;
const target3=site?new THREE.Vector3(centre2.x,0,centre2.y):new THREE.Vector3(2,0,-.5);
let joystick={x:0,y:0,id:null},keys=new Set(),lookPointer=null,pointerPos=new Map(),oldPinch=0,showMini=true,activeSpot='';
const spots=site?{}:{
 entry:{p:P(614,507),look:P(471,392),name:'Stair door',detail:'From the Stair 4 door'},
 centre:{p:P(534,427),look:P(315,371),name:'Open floor',detail:'Across the empty floor to the long windows'},
 line:{p:P(285,287),look:P(497,521),name:'Window walk',detail:'Along the glazed wall and round columns'},
 window:{p:P(427,441),look:P(397.47,470.52),pitch:.025,name:'Treetops',detail:'Trees and sandstone tenements through the long windows',outside:true},
 bay:{p:P(683,603),look:P(704.76,641.72),pitch:-.03,name:'End bay',detail:'The approach and gardens through the short window wall',outside:true},
 curve:{p:P(538,303),look:P(651,291),name:'The curve',detail:'Along the inside face of the curved glass'},
 atrium:{p:P(649,327),look:P(645,232),pitch:.03,name:'Atrium',detail:'Across the shared gallery towards the rooflight'}
};
if(site){for(const v of site.views||[])spots[v.id]={p:new THREE.Vector2(...v.at),look:new THREE.Vector2(...v.look),pitch:v.pitch||0,name:v.name,detail:v.detail}
 if(!Object.keys(spots).length){const r=site.shell.boundary;spots.entry={p:centre2.clone(),look:new THREE.Vector2(...r[0]),name:'Centre',detail:'The middle of the floor'}}}
if(entranceView){
 // Stand just outside the main entrance with the door open, looking in.
 const e=entranceView,first={'main-entrance':{p:new THREE.Vector2(...e.at),look:new THREE.Vector2(...e.look),pitch:e.pitch||0,name:e.name,detail:e.detail,approach:true}};
 for(const k of Object.keys(spots))first[k]=spots[k];for(const k of Object.keys(spots))delete spots[k];Object.assign(spots,first);
 const [da,db]=[new THREE.Vector2(...e.door[0]),new THREE.Vector2(...e.door[1])],mid=da.clone().lerp(db,.5);
 let best=null,bd=1.5;for(const d of doorLeaves){const m=d.a.clone().lerp(d.b,.5),dist=m.distanceTo(mid);if(dist<bd){bd=dist;best=d}}
 if(best){const len=best.a.distanceTo(best.b),n=new THREE.Vector2(...e.into);
  best.leaf.position.set(best.a.x+n.x*len/2,1.05,best.a.y+n.y*len/2);best.leaf.rotation.y=-Math.atan2(n.y,n.x);
  const h=best.a.clone().addScaledVector(n,len*.88);best.handle.position.set(h.x,1.02,h.y);best.handle.rotation.y=-Math.atan2(n.y,n.x)}
 else openGlazedDoor(da,db,new THREE.Vector2(...e.into));
 if(site)approachLobby(da,db,new THREE.Vector2(...e.into));
 approachZone={mid,t:db.clone().sub(da).normalize(),n:new THREE.Vector2(...e.into),w:da.distanceTo(db)};
}
// A door set in a glazed screen: cut the pane back to the door, drop the bars
// inside it, and show a glass leaf swung open into the room.
function openGlazedDoor(da,db,n){
 const mid=da.clone().lerp(db,.5),w=da.distanceTo(db);
 const run=glassRuns.find(g=>{const ab=g.b.clone().sub(g.a),t=mid.clone().sub(g.a).dot(ab)/ab.lengthSq();return t>-.05&&t<1.05&&g.a.clone().addScaledVector(ab,Math.max(0,Math.min(1,t))).distanceTo(mid)<.35});
 if(!run)return;
 const ab=run.b.clone().sub(run.a),L=ab.length(),dir=ab.clone().divideScalar(L);
 let t0=da.clone().sub(run.a).dot(dir),t1=db.clone().sub(run.a).dot(dir);if(t0>t1)[t0,t1]=[t1,t0];
 run.pane.visible=false;
 for(const [u,v] of [[0,t0],[t1,L]])if(v-u>.05)segment(shell,run.a.clone().addScaledVector(dir,u),run.a.clone().addScaledVector(dir,v),run.sill+run.gh/2,run.gh,.045,glassMat,false);
 for(const bar of run.bars){const t=new THREE.Vector2(bar.position.x,bar.position.z).sub(run.a).dot(dir);if(t>t0+.06&&t<t1-.06)bar.visible=false}
 for(const t of [t0,t1]){const p=run.a.clone().addScaledVector(dir,t);box(shell,p.x,run.sill+run.gh/2,p.y,.06,run.gh,.09,mullion,-Math.atan2(dir.y,dir.x),false)}
 const hinge=run.a.clone().addScaledVector(dir,t0),open=hinge.clone().addScaledVector(n,w);
 segment(shell,hinge,open,DH/2,DH,.04,glassMat,false);
 segment(shell,hinge,open,2.12,.06,.05,mullion,false);segment(shell,hinge,open,.03,.06,.05,mullion,false);
 openDoorMid=mid;
}
// A plain lobby outside the door, so the first view is not of open sky.
function approachLobby(da,db,n){
 const out=n.clone().negate(),t=db.clone().sub(da).normalize(),w=da.distanceTo(db),depth=3.2,half=w/2+1.1;
 const mid=da.clone().lerp(db,.5),c=mid.clone().addScaledVector(out,depth/2);
 const corner=(s,d)=>mid.clone().addScaledVector(t,s*half).addScaledVector(out,d);
 const box4=[corner(-1,0),corner(1,0),corner(1,depth),corner(-1,depth)];
 floorShape(box4,.002,mat(0x9a9c9f,.9,{side:THREE.DoubleSide}),shell);floorShape(box4,H,mat(0xf0f0ef,.9,{side:THREE.DoubleSide}),shell);
 wall(corner(-1,0),corner(-1,depth));wall(corner(1,0),corner(1,depth));wall(corner(-1,depth),corner(1,depth));
 wall(corner(-1,0),da.distanceTo(corner(-1,0))<db.distanceTo(corner(-1,0))?da:db);wall(corner(1,0),db.distanceTo(corner(1,0))<da.distanceTo(corner(1,0))?db:da);
}
const stops=Object.keys(spots)
const home=entranceView?'main-entrance':site?stops[0]:'entry'
let lastSpot=home
const picker=$('bookmarks')
for(const [i,id] of stops.entries()){
 const s=spots[id]
 for(const target of ['spotBar','spotList']){
  const b=document.createElement('button')
  b.dataset.spot=id
  b.title=s.detail
  if(target==='spotBar')b.textContent=s.name
  else b.innerHTML='<span class="stopNumber">'+(i+1)+'</span><span><strong>'+s.name+'</strong><small>'+s.detail+'</small></span>'
  $(target).append(b)
 }
}
function reflectSpot(){
 const id=mode==='walk'?activeSpot:''
 const n=stops.indexOf(id)
 $('counter').textContent=id?'View '+(n+1)+' of '+stops.length:'Viewpoints'
 $('currentSpot').textContent=id?spots[id].name:mode==='walk'?'Free walk':'Overview'
 $('chooseSpot').setAttribute('aria-label','Choose viewpoint, '+$('currentSpot').textContent+', '+$('counter').textContent)
 document.querySelectorAll('[data-spot]').forEach(b=>{
  const selected=b.dataset.spot===id
  b.classList.toggle('active',selected)
  b.setAttribute('aria-current',String(selected))
 })
}
function freeWalk(){if(activeSpot){activeSpot='';reflectSpot();$('viewName').classList.remove('show')}}
function stepSpot(delta){setSpot(stops[(stops.indexOf(lastSpot)+delta+stops.length)%stops.length])}
$('previousSpot').onclick=()=>stepSpot(-1)
$('nextSpot').onclick=()=>stepSpot(1)
$('chooseSpot').onclick=()=>{picker.showModal();const current=picker.querySelector('.active');if(current){current.focus({preventScroll:true});current.scrollIntoView({block:'nearest'})}else picker.scrollTop=0}
$('closeSpots').onclick=()=>picker.close()
picker.onclick=e=>{if(e.target===picker){const r=picker.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)picker.close()}}
function canWalk(x,z){if(!inside(x,z))return inApproach(x,z);for(const c of columns)if(Math.hypot(x-c.x,z-c.z)<c.r+.16)return false;return true}
function updateCamera(){if(mode==='walk'){camera.position.set(walkPos.x,1.65,walkPos.y);let d=new THREE.Vector3(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch));camera.lookAt(camera.position.clone().add(d));camera.fov=66;}else{const distance=orbitRadius*Math.max(1,1.03/camera.aspect);camera.position.set(target3.x+distance*Math.sin(orbitYaw)*Math.cos(orbitPitch),target3.y+distance*Math.sin(orbitPitch),target3.z+distance*Math.cos(orbitYaw)*Math.cos(orbitPitch));camera.lookAt(target3);camera.fov=50;}camera.updateProjectionMatrix()}
function announce(t){const el=$('viewName');el.textContent=t;el.classList.add('show');clearTimeout(announce.tm);announce.tm=setTimeout(()=>el.classList.remove('show'),2300)}
function setMode(m){mode=m;reflectSpot();if(m==='overview')$('viewName').classList.remove('show');$('walk').classList.toggle('selected',m==='walk');$('overview').classList.toggle('selected',m==='overview');$('touchMove').style.display=m==='walk'?'flex':'none';$('hint').innerHTML=m==='walk'?'<span>Drag to look</span><span class="desktop-hint"> · WASD to move</span><span class="mobile-hint"> · Joystick to walk</span>':'<span>Drag to orbit · Pinch to zoom</span>';
 ceilingGroup.visible=m==='walk'&&ceilingOn;exterior.visible=m==='walk'&&exteriorOn;atrium.visible=m==='walk';overviewGroup.visible=m==='overview';scene.background.set(m==='overview'?0xd8dee0:0xc9d7df);scene.fog=m==='overview'?null:new THREE.FogExp2(0xc6d4dc,0.0055);renderer.shadowMap.needsUpdate=true;
 $('ceiling').setAttribute('aria-pressed',String(ceilingGroup.visible));$('outside').setAttribute('aria-pressed',String(exterior.visible));updateCamera();drawMap();}
function setSpot(id){
 const s=spots[id]
 if(!s||!(s.approach||canWalk(s.p.x,s.p.y)))return
 if(picker.open)picker.close()
 if(s.outside)exteriorOn=true
 walkPos.copy(s.p)
 yaw=Math.atan2(s.look.x-s.p.x,s.p.y-s.look.y)
 pitch=s.pitch||0
 activeSpot=lastSpot=id
 setMode('walk')
 announce(s.name)
}
$('walk').onclick=()=>setMode('walk');$('overview').onclick=()=>setMode('overview');$('ceiling').onclick=()=>{if(mode==='overview'){ceilingGroup.visible=!ceilingGroup.visible;$('ceiling').setAttribute('aria-pressed',String(ceilingGroup.visible));}else{ceilingOn=!ceilingOn;ceilingGroup.visible=ceilingOn;$('ceiling').setAttribute('aria-pressed',String(ceilingOn));}renderer.shadowMap.needsUpdate=true};
$('outside').onclick=()=>{if(mode==='overview'){setMode('walk');return}exteriorOn=!exteriorOn;exterior.visible=exteriorOn;$('outside').setAttribute('aria-pressed',String(exteriorOn));renderer.shadowMap.needsUpdate=true};
$('reset').onclick=()=>{if(mode==='overview'){orbitYaw=-.65;orbitPitch=.95;orbitRadius=homeRadius;updateCamera()}else setSpot(home)};
document.querySelectorAll('[data-spot]').forEach(b=>b.onclick=()=>setSpot(b.dataset.spot));$('info').onclick=()=>$('about').showModal();$('closeInfo').onclick=$('closeInfo2').onclick=()=>$('about').close();
$('mapToggle').onclick=()=>{showMini=!showMini;$('mini').classList.toggle('hide',!showMini);$('mapToggle').setAttribute('aria-expanded',String(showMini));if(showMini)drawMap()};
const joy=$('touchMove'),stick=$('stick');function joyupdate(e){const r=joy.querySelector('.joystick-ring').getBoundingClientRect(),dx=e.clientX-r.x-r.width/2,dy=e.clientY-r.y-r.height/2;let d=Math.hypot(dx,dy),max=r.width*.32;let k=d>max?max/d:1;joystick.x=dx*k/max;joystick.y=dy*k/max;stick.style.transform=`translate(${dx*k}px,${dy*k}px)`}
joy.addEventListener('pointerdown',e=>{if(mode!=='walk')return;e.preventDefault();joystick.id=e.pointerId;joy.setPointerCapture(e.pointerId);joyupdate(e)});joy.addEventListener('pointermove',e=>{if(joystick.id===e.pointerId)joyupdate(e)});
function joyend(e){if(e.pointerId===joystick.id){joystick={x:0,y:0,id:null};stick.style.transform='translate(0,0)'}}joy.addEventListener('pointerup',joyend);joy.addEventListener('pointercancel',joyend);
canvas.addEventListener('pointerdown',e=>{canvas.setPointerCapture(e.pointerId);pointerPos.set(e.pointerId,[e.clientX,e.clientY]);if(pointerPos.size===2){let a=[...pointerPos.values()];oldPinch=Math.hypot(a[0][0]-a[1][0],a[0][1]-a[1][1]);}else lookPointer=e.pointerId;});
canvas.addEventListener('pointermove',e=>{if(!pointerPos.has(e.pointerId))return;let prev=pointerPos.get(e.pointerId);let dx=e.clientX-prev[0],dy=e.clientY-prev[1];pointerPos.set(e.pointerId,[e.clientX,e.clientY]);
 if(pointerPos.size===2){let a=[...pointerPos.values()],dist=Math.hypot(a[0][0]-a[1][0],a[0][1]-a[1][1]);if(mode==='overview'&&oldPinch)orbitRadius=THREE.MathUtils.clamp(orbitRadius*oldPinch/dist,17,Math.max(100,homeRadius*2));oldPinch=dist;}else if(mode==='walk'){if(dx||dy)freeWalk();yaw-=dx*.0045;pitch=THREE.MathUtils.clamp(pitch+dy*.0045,-1.25,1.25);}else{orbitYaw-=dx*.006;orbitPitch=THREE.MathUtils.clamp(orbitPitch+dy*.005,.19,1.5)}updateCamera();drawMap();});
function pend(e){pointerPos.delete(e.pointerId);if(pointerPos.size===0){lookPointer=null;oldPinch=0}}canvas.addEventListener('pointerup',pend);canvas.addEventListener('pointercancel',pend);
canvas.addEventListener('wheel',e=>{e.preventDefault();if(mode==='overview'){orbitRadius=THREE.MathUtils.clamp(orbitRadius*(1+e.deltaY*.001),17,Math.max(100,homeRadius*2));updateCamera()}},{passive:false});
window.addEventListener('keydown',e=>{if(picker.open||$('about').open||e.ctrlKey||e.metaKey||e.altKey)return;if(stops[e.key-1]){setSpot(stops[e.key-1]);return}if(['w','a','s','d','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Shift'].includes(e.key)){keys.add(e.key.toLowerCase());e.preventDefault()}});window.addEventListener('keyup',e=>keys.delete(e.key.toLowerCase()));window.addEventListener('blur',()=>{keys.clear();joystick={x:0,y:0,id:null};stick.style.transform='translate(0,0)'});
const map=$('map'),ctx=map.getContext('2d');let mp={s:1,x:0,y:0,pad:10};
function drawMap(){if(!showMini)return;const w=map.clientWidth,h=map.clientHeight;if(!w||!h)return;const dpr=Math.min(devicePixelRatio,2);if(map.width!==Math.round(w*dpr)||map.height!==Math.round(h*dpr)){map.width=Math.round(w*dpr);map.height=Math.round(h*dpr)}ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);let minX=Math.min(...floorPts.map(p=>p.x)),maxX=Math.max(...floorPts.map(p=>p.x)),minZ=Math.min(...floorPts.map(p=>p.y)),maxZ=Math.max(...floorPts.map(p=>p.y));let sc=Math.min((w-15)/(maxX-minX),(h-15)/(maxZ-minZ));mp={s:sc,x:(w-sc*(minX+maxX))/2,y:(h-sc*(minZ+maxZ))/2};const xy=p=>[mp.x+p.x*sc,mp.y+p.y*sc];ctx.beginPath();floorPts.forEach((p,i)=>{let q=xy(p);i?ctx.lineTo(...q):ctx.moveTo(...q)});ctx.closePath();ctx.fillStyle='#e4e9e7';ctx.fill();ctx.beginPath();floorPts.forEach((p,i)=>{let q=xy(p);i?ctx.lineTo(...q):ctx.moveTo(...q)});ctx.closePath();ctx.strokeStyle='#6f838c';ctx.lineWidth=1.3;ctx.stroke();ctx.strokeStyle='#31897f';ctx.lineWidth=2.4;mapWindows.forEach(([a,b])=>{ctx.beginPath();ctx.moveTo(...xy(a));ctx.lineTo(...xy(b));ctx.stroke()});ctx.fillStyle='#87979d';for(const c of columns){ctx.beginPath();ctx.arc(mp.x+c.x*sc,mp.y+c.z*sc,Math.max(1.5,c.r*sc),0,Math.PI*2);ctx.fill()}
for(const id of stops){
 if(mode==='walk'&&id===activeSpot)continue
 ctx.beginPath();ctx.arc(...xy(spots[id].p),w<150?3.1:4.2,0,Math.PI*2)
 ctx.fillStyle='#275961';ctx.fill();ctx.strokeStyle='#fff';ctx.lineWidth=1.3;ctx.stroke()
}
if(mode==='overview')return
let x=mp.x+walkPos.x*sc,y=mp.y+walkPos.y*sc;ctx.save();ctx.translate(x,y);ctx.rotate(yaw);ctx.beginPath();ctx.moveTo(0,-9);ctx.lineTo(-5,5);ctx.lineTo(0,3);ctx.lineTo(5,5);ctx.closePath();ctx.fillStyle='#15695f';ctx.strokeStyle='white';ctx.lineWidth=1.1;ctx.fill();ctx.stroke();ctx.restore();}
map.addEventListener('pointerdown',e=>{let r=map.getBoundingClientRect(),x=(e.clientX-r.left-mp.x)/mp.s,z=(e.clientY-r.top-mp.y)/mp.s;let best=map.clientWidth<150?8:10,near=''
for(const id of stops){const d=Math.hypot(spots[id].p.x-x,spots[id].p.y-z)*mp.s;if(d<best){near=id;best=d}}
if(near){setSpot(near);return}
if(canWalk(x,z)){freeWalk();if(mode!=='walk')setMode('walk');walkPos.set(x,z);updateCamera();drawMap();announce('Position updated')}})
function resize(){renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);camera.aspect=canvas.clientWidth/canvas.clientHeight;updateCamera();drawMap()}

let last=performance.now(),lastMap=0;function animate(now){if(boot.failed)return;requestAnimationFrame(animate);const dt=Math.min(.05,(now-last)/1000);last=now;if(mode==='walk'){
 let f=-joystick.y+(keys.has('w')||keys.has('arrowup')?1:0)-(keys.has('s')||keys.has('arrowdown')?1:0),s=joystick.x+(keys.has('d')||keys.has('arrowright')?1:0)-(keys.has('a')||keys.has('arrowleft')?1:0);const mag=Math.hypot(f,s);if(mag>.035){freeWalk();const speed=(keys.has('shift')?4.2:2.5)*dt/Math.max(1,mag);const dx=(Math.sin(yaw)*f+Math.cos(yaw)*s)*speed,dz=(-Math.cos(yaw)*f+Math.sin(yaw)*s)*speed;if(canWalk(walkPos.x+dx,walkPos.y))walkPos.x+=dx;if(canWalk(walkPos.x,walkPos.y+dz))walkPos.y+=dz;updateCamera();if(now-lastMap>45){drawMap();lastMap=now}}}
 renderer.render(scene,camera);
}
const applyFinish=await finishes({gallery:!site,height:H,dataBase:site?'data/'+siteId+'/':'',openDoorMid,profile:site?.finishes||{},daylight,bounds:site?{...LG,extent:4*Math.ceil((Math.max(B.maxX-B.minX,B.maxZ-B.minZ)+4)/4)}:null,boot,shell,ceilingGroup,atrium,renderer,deck,soffit,columns,floorPts,curved,P,offwhite,wallMat,trim,columnMat,mullion,glassMat,whiteLight,inside,hemi,sun,fill})
function selectFinish(value){
 const real=value==='existing'
 applyFinish(real)
 for(let b of document.querySelectorAll('[data-finish]')){
  const selected=b.dataset.finish===value
  b.classList.toggle('selected',selected)
  b.setAttribute('aria-pressed',String(selected))
 }
 try{localStorage.setItem(store('finish'),value)}catch{}
}
for(let b of document.querySelectorAll('[data-finish]'))b.onclick=()=>selectFinish(b.dataset.finish)
let preferred='existing'
try{if(localStorage.getItem(store('finish'))==='white')preferred='white'}catch{}
selectFinish(preferred)
await boot.step('Preparing the entrance view');
window.addEventListener('resize',resize);
new ResizeObserver(resize).observe(canvas);
const initialView=new URLSearchParams(location.search).get('view');
resize();setSpot(stops.includes(initialView)?initialView:home);
if (!canvas.width || !canvas.height) throw new Error('The model canvas has no size');
renderer.shadowMap.needsUpdate=true;
await boot.step('Drawing the first frame');
renderer.render(scene,camera);
if (!boot.failed) {
 await boot.step('Waiting for the next frame');
 requestAnimationFrame(now=>{
   if(boot.failed)return;
   boot.finish();
   last=now;
   requestAnimationFrame(animate);
 });
}
