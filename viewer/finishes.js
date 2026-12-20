import * as T from './three.module.js';
// Shared world-space finish maps. 40 m square in plan, with daylight and contact shading.
export async function finishes({gallery:withGallery=true,height:HT=2.7,dataBase='',daylight=[],bounds=null,profile={},openDoorMid=null,boot,shell,ceilingGroup,atrium,renderer,deck,soffit,columns,floorPts,curved,P,offwhite,wallMat,trim,columnMat,mullion,glassMat,whiteLight,inside,hemi,sun,fill}){
 const room=new T.Group(), overhead=new T.Group(), gallery=new T.Group()
 const plainRoof=ceilingGroup.children.slice(),plainHall=atrium.children.slice()
 shell.add(room);ceilingGroup.add(overhead);atrium.add(gallery)
 const solid=(color,roughness=.85,extra={})=>new T.MeshStandardMaterial({color,roughness,...extra})
 const luminous=color=>new T.MeshBasicMaterial({color,toneMapped:false})
 const dark=solid(0x202c37,.44), timber=solid(0xb78a59), limestone=solid(0xd9cdb8), white=solid(0xf5f5f4), shadow=solid(0x76818c),silver=solid(0xa7afb5,.34), led=luminous(0xfffffc), amber=luminous(0xffe8bb)
 const opal=solid(0xa8c3d7,.5,{transparent:true,opacity:.78,depthWrite:false}), railGlass=solid(0x97b9cf,.32,{transparent:true,opacity:.17,depthWrite:false})
 let seed=718
 const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
 // Instance repeated elements by family so the phone submits a small number of draw calls.
 const batches=new Map(),obj=new T.Object3D(),unit=new T.BoxGeometry(),leaf=new T.IcosahedronGeometry(1,0)
 function instance(group,mat,x,y,z,w,h,d,rot=0,geo=unit,roll=0){
  const key=group.id+'-'+mat.id+'-'+geo.id
  if(!batches.has(key))batches.set(key,{group,mat,geo,matrices:[]})
  obj.position.set(x,y,z);obj.rotation.set(0,rot,roll,'YXZ');obj.scale.set(w,h,d);obj.updateMatrix();batches.get(key).matrices.push(obj.matrix.clone())
 }
 function strip(group,a,b,y,h,d,mat){instance(group,mat,(a.x+b.x)/2,y,(a.y+b.y)/2,a.distanceTo(b),h,d,-Math.atan2(b.y-a.y,b.x-a.x))}
 const flush=()=>{for(let {group,mat,geo,matrices} of batches.values()){
   const mesh=new T.InstancedMesh(geo,mat,matrices.length)
   matrices.forEach((m,i)=>mesh.setMatrixAt(i,m));group.add(mesh)
 }}
 const lightPositions=[]
 // A site can describe its own finishes from its brochure photographs (site.json "finishes").
 // Without one, the Tanfield method 1.2 finishes are used unchanged.
 const carpet=profile.floor==='checker-carpet',grid=profile.ceiling==='grid-600'
 // Samples cut from the brochure photographs (spaceplanner build): colours per surface,
 // and a fibre grain laid over the carpet pattern.
 const sample=k=>(profile.samples||[]).find(s=>s.surface===k)
 const sampled=k=>sample(k)?solid(parseInt(sample(k).colour.slice(1),16)):null
 let grainImage=null
 if(sample('floor')?.grain){grainImage=new Image();grainImage.src=dataBase+sample('floor').grain;try{await grainImage.decode()}catch{grainImage=null}}
 const tone=(hex,d)=>{const v=parseInt(hex.slice(1),16);return [(v>>16)+d,(v>>8&255)+d,(v&255)+d].map(c=>Math.max(0,Math.min(255,Math.round(c))))}
 const recessed=[]
 // Tanfield keeps its original 40 m map and light grid; other sites size both to the floor.
 const L=bounds||{x0:-16,x1:19,z0:-13,z1:14,extent:40},E=L.extent,half=E/2
 for(let x=L.x0;x<L.x1;x+=3.6)for(let z=L.z0;z<L.z1;z+=3.6){
  if(!inside(x-.85,z-.2)||!inside(x+.85,z+.2)||!inside(x-.85,z+.2)||!inside(x+.85,z-.2)||columns.some(c=>Math.abs(x-c.x)<1.35&&Math.abs(z-c.z)<.86))continue
  lightPositions.push([x,z])
  if(grid){recessed.push([x,z]);continue}
  instance(overhead,silver,x,HT-.16,z,1.46,.046,.205)
  instance(overhead,led,x,HT-.19,z,1.43,.019,.19)
  for(const sign of [-1,1])instance(overhead,shadow,x+sign*.54,HT-.08,z,.007,.16,.007)
 }
 // Recessed 1200 x 600 LED panels sit flush in the grid: a thin luminous face just below it.
 for(const [x,z] of recessed)instance(overhead,led,Math.round(x/.6)*.6,HT-.008,Math.round(z/.6)*.6+.3,1.18,.006,.58)
 function makeMap(top){
  const c=document.createElement('canvas'),n=c.width=c.height=2048,ctx=c.getContext('2d',{willReadFrequently:true}),scale=n/E
  ctx.setTransform(scale,0,0,scale,n/2,n/2)
  if(!top&&carpet){
   // Quarter-turned carpet tiles in two greys, as in the brochure photographs.
   const [light,darkTone]=profile.floorTones||['#a3a4a6','#8a8b8f'],t=profile.tileM||.5,nt=Math.ceil(half/t)
   for(let i=-nt;i<nt;i++)for(let j=-nt;j<nt;j++){
    const x=i*t,z=j*t,odd=(i+j)&1,[r,g,b]=tone(odd?darkTone:light,(rand()-.5)*8)
    ctx.fillStyle='rgb('+r+','+g+','+b+')';ctx.fillRect(x,z,t+.004,t+.004)
    for(let k=0;k<18;k++){
     ctx.fillStyle=rand()<.5?'#2a2b3014':'#ffffff16'
     const w=rand()*.02+.006,o=rand()*(t-w)
     if(odd)ctx.fillRect(x+o,z,w,t);else ctx.fillRect(x,z+o,t,w)
    }
   }
   if(grainImage){
    // Photographed carpet grain, one swatch per tile, blended over the tones.
    const pattern=ctx.createPattern(grainImage,'repeat'),k=t/grainImage.width
    pattern.setTransform(new DOMMatrix([k,0,0,k,0,0]))
    ctx.save();ctx.globalCompositeOperation='overlay';ctx.globalAlpha=.85;ctx.fillStyle=pattern;ctx.fillRect(-half,-half,E,E);ctx.restore()
   }else{
   const data=ctx.getImageData(0,0,n,n),pix=data.data
   for(let i=0;i<pix.length;i+=4){let delta=18*(rand()+rand()-1);for(let j=0;j<3;j++)pix[i+j]+=delta}
   ctx.putImageData(data,0,0)
   }
   for(const {a,b,inward:[nx,nz]} of daylight){
    const mx=(a[0]+b[0])/2,mz=(a[1]+b[1])/2
    const g=ctx.createLinearGradient(mx,mz,mx+nx*6,mz+nz*6)
    g.addColorStop(0,'#fffaf0a0');g.addColorStop(.45,'#fffaf030');g.addColorStop(1,'#fffaf000')
    ctx.fillStyle=g;ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.lineTo(b[0]+nx*6,b[1]+nz*6);ctx.lineTo(a[0]+nx*6,a[1]+nz*6);ctx.closePath();ctx.fill()
   }
  }else if(top&&grid){
   // 600 mm suspended grid with swirl diffusers between the lights.
   ctx.fillStyle='#ecedee';ctx.fillRect(-half,-half,E,E)
   const nc=Math.ceil(half/.6)
   for(let i=-nc;i<nc;i++)for(let j=-nc;j<nc;j++){
    const x=i*.6,z=j*.6,v=232+rand()*10
    ctx.fillStyle='rgb('+v+','+v+','+(v+1)+')';ctx.fillRect(x+.012,z+.012,.576,.576)
    ctx.strokeStyle='#d2d4d6';ctx.lineWidth=.016;ctx.strokeRect(x,z,.6,.6)
    if(((i%6)+6)%6===3&&((j%4)+4)%4===2){
     ctx.fillStyle='#f4f4f4';ctx.beginPath();ctx.arc(x+.3,z+.3,.22,0,Math.PI*2);ctx.fill()
     ctx.strokeStyle='#9aa0a4';ctx.lineWidth=.012
     for(let k=0;k<24;k++){const t=k*Math.PI/12;ctx.beginPath();ctx.moveTo(x+.3+.06*Math.sin(t),z+.3+.06*Math.cos(t));ctx.lineTo(x+.3+.2*Math.sin(t+.35),z+.3+.2*Math.cos(t+.35));ctx.stroke()}
    }
   }
  }else if(!top){
   ctx.fillStyle='#b1afac';ctx.fillRect(-half,-half,E,E)
   const nt=Math.ceil(half/.5)
   for(let i=-nt;i<nt;i++)for(let j=-nt;j<nt;j++){
    let x=i*.5,z=j*.5,base=163+rand()*25
    ctx.fillStyle='rgb('+base+','+(base-1)+','+(base-2)+')';ctx.fillRect(x,z,.504,.504)
    for(let k=0;k<12;k++){
     ctx.fillStyle=rand()<.5?'#3b3b4616':'#ffffff24'
     const w=rand()*.08+.015,o=rand()*(.5-w)
     if((i+j)%2)ctx.fillRect(x+o,z,w,.5);else ctx.fillRect(x,z+o,.5,w)
    }
   }
   const data=ctx.getImageData(0,0,n,n),pix=data.data
   for(let i=0;i<pix.length;i+=4){let delta=30*(rand()+rand()-1);for(let j=0;j<3;j++)pix[i+j]+=delta}
   ctx.putImageData(data,0,0)
   if(withGallery){
   const a=P(240,313)
   const light=ctx.createLinearGradient(a.x,a.y,a.x+7,a.y-7)
   light.addColorStop(0,'#ecf8ff96');light.addColorStop(.5,'#edf8ff28');light.addColorStop(1,'#edf8ff00')
   ctx.fillStyle=light;ctx.fillRect(-20,-20,40,40)
   const south=ctx.createLinearGradient(0,14.2,0,8)
   south.addColorStop(0,'#f5fbff77');south.addColorStop(1,'#f5fbff00')
   ctx.fillStyle=south;ctx.fillRect(10,8,10,7)
   }
   // Daylight falls off over about 7 m inward from each external window wall.
   for(const {a,b,inward:[nx,nz]} of daylight){
    const mx=(a[0]+b[0])/2,mz=(a[1]+b[1])/2
    const g=ctx.createLinearGradient(mx,mz,mx+nx*7,mz+nz*7)
    g.addColorStop(0,'#ecf8ff96');g.addColorStop(.5,'#edf8ff28');g.addColorStop(1,'#edf8ff00')
    ctx.fillStyle=g;ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.lineTo(b[0]+nx*7,b[1]+nz*7);ctx.lineTo(a[0]+nx*7,a[1]+nz*7);ctx.closePath();ctx.fill()
   }
  }else{
   ctx.fillStyle='#e4e3e2';ctx.fillRect(-half,-half,E,E)
   const nc=Math.ceil(half/1.2)
   for(let i=-nc;i<nc;i++)for(let j=-nc;j<nc;j++){
    const x=i*1.2,z=j*1.2
    const g=ctx.createLinearGradient(x,z,x+.95,z+.66);g.addColorStop(0,'#c0c1c2');g.addColorStop(1,'#e3e3e2')
    ctx.fillStyle=g;ctx.fillRect(x+.035,z+.035,1.13,1.13)
    ctx.strokeStyle='#bbbdbf';ctx.lineWidth=.014;ctx.strokeRect(x+.035,z+.035,1.13,1.13)
    ctx.strokeStyle='#f7f7f6';ctx.lineWidth=.035;ctx.strokeRect(x,z,1.2,1.2)
    if(i%4===1&&j%4===1){
     ctx.fillStyle='#f0f0ef';ctx.fillRect(x+.3,z+.3,.6,.6)
     ctx.strokeStyle='#8b9296';ctx.lineWidth=.017
     for(let k=0;k<22;k++){const t=k*Math.PI/11;ctx.beginPath();ctx.moveTo(x+.6+.075*Math.sin(t),z+.6+.075*Math.cos(t));ctx.lineTo(x+.6+.24*Math.sin(t+.22),z+.6+.24*Math.cos(t+.22));ctx.stroke()}
    }
   }
  }
  for(let [x,z] of lightPositions){
   ctx.save();ctx.translate(x,z);ctx.scale(top?1.7:1,1)
   if(top&&grid){ctx.restore();continue}
   const r=top?.73:2.3,g=ctx.createRadialGradient(0,0,0,0,0,r)
   g.addColorStop(0,top?'#ffffffcc':'#fffcf71f');g.addColorStop(1,'#ffffff00')
   ctx.fillStyle=g;ctx.fillRect(-r,-r,2*r,2*r);ctx.restore()
  }
  ctx.beginPath();floorPts.forEach((v,i)=>i?ctx.lineTo(v.x,v.y):ctx.moveTo(v.x,v.y));ctx.closePath()
  for(let [w,col] of [[1.05,'#1824370b'],[.55,'#19243710'],[.26,'#17243820'],[.11,'#17243830']]){ctx.strokeStyle=col;ctx.lineWidth=w;ctx.stroke()}
  for(let {x,z,r} of columns){
   const g=ctx.createRadialGradient(x,z,r,x,z,r+1.1);g.addColorStop(0,'#18273888');g.addColorStop(.19,'#18273836');g.addColorStop(.52,'#1827380e');g.addColorStop(1,'#18273800')
   ctx.fillStyle=g;ctx.fillRect(x-2,z-2,4,4)
  }
  const tex=new T.CanvasTexture(c);tex.repeat.set(1/E,1/E);tex.offset.set(.5,.5);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=Math.min(renderer.capabilities.getMaxAnisotropy(),8)
  const material=new T.MeshBasicMaterial({map:tex,side:T.DoubleSide,toneMapped:false})
  material.userData.surface=top?HT:0
  return material
 }
 await boot.step('Creating the floor texture')
 const floor=makeMap(false)
 await boot.step('Creating the ceiling texture')
 const ceiling=makeMap(true)
 await boot.step('Building the atrium')
 const panel=new T.Mesh(soffit.geometry,ceiling);panel.rotation.copy(soffit.rotation);panel.position.copy(soffit.position);panel.userData.planPolygon=soffit.userData.planPolygon;overhead.add(panel)
 const base=deck.material
 // Privacy film on the lower part of the internal glazing. Keep two plan door bays clear.
 for(let i=1;i<curved.length;i++){
   const a=curved[i-1],b=curved[i]
   // The bay holding the open main entrance keeps only its head rail.
   if(openDoorMid&&a.clone().lerp(b,.5).distanceTo(openDoorMid)<1.2){strip(room,a,b,2.52,.055,.093,dark);continue}
   strip(room,a,b,1.91,.044,.092,dark);strip(room,a,b,.065,.063,.095,dark);strip(room,a,b,2.52,.055,.093,dark)
   if(i!==2&&i!==6)strip(room,a,b,.684,1.17,.048,opal)
   else{
    const q=a.clone().lerp(b,.78)
    instance(room,dark,q.x,1.02,q.y,.033,.42,.13)
    strip(room,a,b,1.14,.049,.058,opal)
   }
 }
if(withGallery){
 // The gallery follows the centre and radius of the plan's circular lightwell.
 const origin=P(667,151), r=9.79
 const at=(t,D)=>new T.Vector2(origin.x+D*Math.sin(t),origin.y+D*Math.cos(t))
 // Ring gallery, lower concourse and rooflight. Heights beyond the suite are illustrative.
 function annulus(inner,outer,y,m){
  let mesh=new T.Mesh(new T.RingGeometry(inner,outer,64),m)
  mesh.position.set(origin.x,y,origin.y);mesh.rotation.x=-Math.PI/2;gallery.add(mesh)
 }
 annulus(7.38,r+.012,-.025,limestone);annulus(0,10.1,-3.82,limestone)
 annulus(0,4.3,-3.79,timber);annulus(0,1.7,-3.76,solid(0x625046))
 annulus(0,7.4,4.68,new T.MeshBasicMaterial({color:0xe8f6ff,side:T.DoubleSide,toneMapped:false}))
 const panes=[0x859aa7,0xa8afb2,0x889eab,0xb8b8b0,0x92a5ae].map(x=>solid(x,.55))
 for(let i=0;i<48;i++){
  const a=(i-24)*Math.PI/24,b=a+Math.PI/24
  const g=(rad,y,h,d,m)=>strip(gallery,at(a,rad),at(b,rad),y,h,d,m)
  g(7.38,-.22,.39,.14,white);g(7.38,.044,.125,.095,dark);g(7.38,.582,1.02,.035,railGlass);g(7.38,1.096,.047,.06,silver)
  const post=at(a,7.38);instance(gallery,silver,post.x,.57,post.y,.035,1.12,.035)
  g(7.4,2.96,.59,.19,white);g(8.55,2.74,.15,2.28,white)
  g(7.4,3.77,1.18,.055,panes[1]);g(7.4,4.43,.22,.1,white)
  if(i%2===0)strip(gallery,origin,at(a,7.42),4.62,.07,.068,silver)
  if(Math.abs((a+b)/2)<.68)continue
  const jamb=at(a,r);instance(gallery,dark,jamb.x,1.325,jamb.y,.065,2.7,.075)
  g(r,1.335,2.7,.055,railGlass);g(r,1.92,.052,.08,dark);g(r,2.611,.14,.12,dark)
  g(r+.47,1.33,2.67,.09,panes[i%5]);g(r+.36,2.26,.047,.043,i%4?led:amber)
  g(r+.26,.63,1.19,.09,i%6===0?timber:panes[2])
  if(i%8===0){g(r-.12,1.315,2.7,.39,white);g(r-.13,-1.96,3.64,.4,white)}
  g(r,-1.935,3.77,.07,panes[(i+2)%5]);g(r-.1,-1.05,.07,.08,dark)
  if(i%6===0)g(r-.2,-1.87,3.63,.14,timber)
 }
 // Back wall behind the shopfronts on both levels, away from the suite, so no
 // gaps open onto the exterior view.
 {const back=new T.Mesh(new T.CylinderGeometry(r+.6,r+.6,8.5,64,1,true,.68,2*Math.PI-1.36),solid(0xd9d8d4));back.material.side=T.BackSide;back.userData.keep=true;back.position.set(origin.x,4.68-4.25,origin.y);gallery.add(back)
  annulus(r,r+.62,-.025,limestone)}
 const foliage=[0x456b40,0x79944e,0x4e7744,0x587640,0x678d50].map(c=>solid(c))
 const bark=solid(0x795b42)
 instance(gallery,bark,origin.x-.55,-1.19,origin.y+.5,.17,5.16,.17,.3,unit,-.087)
 for(let k=0;k<11;k++){
  let a=rand()*6.28,x=origin.x-.42+Math.cos(a)*rand()*1.6,z=origin.y+.52+Math.sin(a)*rand()*1.38,h=.45+rand()*1.66
  instance(gallery,bark,(origin.x-.55+x)/2,(h-1.5)/2,(origin.y+.5+z)/2,.055,Math.hypot(x-origin.x+.55,h+1.5,z-origin.y-.5),.055,-Math.atan2(z-origin.y-.5,x-origin.x+.55),unit,-Math.atan2(Math.hypot(x-origin.x+.55,z-origin.y-.5),h+1.5))
  for(let j=0;j<24;j++)instance(gallery,foliage[j%5],x+rand()*1.12-.56,h+rand()*.82-.41,z+rand()*1.08-.54,.13+rand()*.13,.045+rand()*.08,.12+rand()*.15,rand()*6,leaf,rand()-.5)
 }
 }
  flush()
 const frame=profile.frames==='silver'?solid(0xdfe3e6,.38):dark
 const wallFinish=sampled('wall')||solid(0xf5f4f2),skirting=sampled('skirting')||timber
 const palette=new Map([[offwhite,white],[wallMat,wallFinish],[columnMat,sampled('column')||(sample('wall')?wallFinish:solid(0xf9f8f7))],[mullion,frame],[trim,skirting],[glassMat,solid(0xc5e2f4,.24,{transparent:true,opacity:.074,depthWrite:false})]])
 const changes=[]
 // White model keeps the atrium's full geometry (gallery floor, concourse below, roof) in
 // neutral materials, so the simplified hall with its open void is no longer needed.
 const neutral=solid(0xe9eae8,.9),neutralGlass=solid(0xd8e6ee,.2,{transparent:true,opacity:.18,depthWrite:false})
 const galleryParts=[]
 if(withGallery)gallery.traverse(o=>{if(o.isMesh&&!o.userData.keep&&!o.material.isMeshBasicMaterial)galleryParts.push([o,o.material,o.material.transparent?neutralGlass:neutral])})
 shell.children.forEach(o=>{if(palette.has(o.material))changes.push([o,o.material,o.material===trim&&o.position.y>.2?silver:palette.get(o.material)])})
 return function apply(real){
  changes.forEach(([o,old,next])=>o.material=real?next:old)
  deck.material=real?floor:base
  plainRoof.forEach(c=>c.visible=!real);plainHall.forEach(c=>c.visible=!real&&!withGallery)
  galleryParts.forEach(([o,own,plain])=>o.material=real?own:plain)
  room.visible=overhead.visible=real;gallery.visible=withGallery
  hemi.intensity=real?2.37:2;sun.intensity=real?1.35:2.05;fill.intensity=real?.79:.55
  renderer.shadowMap.needsUpdate=true
  if(renderer.isSoftware){renderer.cache=null;renderer.lastKey=''}
 }
}
