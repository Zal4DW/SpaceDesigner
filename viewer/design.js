import * as T from './three.module.js';
// Fit-out option layer. Geometry comes from data/option-*.json, written by the
// spaceplanner pipeline from the frozen base DXF, so it shares the shell's
// coordinates: metres, X east on the plan, Z page down, Y up from finished floor.

const tint={work:0xdfe6e3,boardroom:0xd4dde6,meeting:0xd4dde6,reception:0xe9dfcf,kitchen:0xe8d9cf,collaboration:0xdcd8e4,quiet:0xd8e1cf,support:0xdedede}
const mapTint={work:'#d3e6dc',boardroom:'#cfdcec',meeting:'#cfdcec',reception:'#efe2cb',kitchen:'#f1d6cc',collaboration:'#e2d9ee',quiet:'#dae6c8',support:'#e0e0e0'}

export async function loadDesign({url='data/option-a.json',boot}={}){
 const response=await fetch(url,{cache:'no-cache'})
 if(!response.ok)throw new Error('Design data '+response.status)
 const data=await response.json()
 const group=new T.Group();group.name='design'
 const solid=(color,roughness=.8,extra={})=>new T.MeshStandardMaterial({color,roughness,...extra})
 const M={
  laminate:solid(0xf2f1ee,.55),frame:solid(0x3d444b,.45),fabric:solid(0x4f5d66,.95),accent:solid(0x5f7f7a,.9),
  timber:solid(0xb08a62,.7),worktop:solid(0xe9e6df,.35),carcass:solid(0xf4f4f2,.6),dark:solid(0x1c2228,.35),
  partition:solid(0xeeeeec,.85),glass:solid(0xb7ccd8,.1,{transparent:true,opacity:.22,depthWrite:false,side:T.DoubleSide}),
  manifest:solid(0xe8eef1,.6,{transparent:true,opacity:.75}),door:solid(0xd8d2c8,.7),board:solid(0xfbfbfb,.3)
 }
 // Instance boxes by material so the phone submits few draw calls.
 const unit=new T.BoxGeometry(1,1,1),boxes=new Map(),tmp=new T.Object3D()
 function add(mat,x,y,z,w,h,d,rot=0){
  if(w<=0||h<=0||d<=0)return
  if(!boxes.has(mat))boxes.set(mat,[])
  tmp.position.set(x,y,z);tmp.rotation.set(0,rot,0);tmp.scale.set(w,h,d);tmp.updateMatrix()
  boxes.get(mat).push(tmp.matrix.clone())
 }
 // A box placed in an item's own frame: lx along its width, lz along its depth.
 function local(f,mat,lx,y,lz,w,h,d){
  const c=Math.cos(f.rotation),s=Math.sin(f.rotation)
  add(mat,f.centre[0]+lx*c+lz*s,y,f.centre[1]-lx*s+lz*c,w,h,d,f.rotation)
 }
 function seg(mat,a,b,y,h,thick){
  const dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz)
  if(len<.02)return
  add(mat,(a[0]+b[0])/2,y,(a[1]+b[1])/2,len,h,thick,-Math.atan2(dz,dx))
 }
 const H=2.7
 // Plan +v of an item is -z in its 3D frame. Chair backs and desk user sides are +v,
 // so desk screens sit at +z; sofa backs are -v, so at +z as well.
 for(const f of data.furniture){
  const {w,d,h,y}=f
  switch(f.type){
   case 'desk':
    local(f,M.laminate,0,h-.0125,0,w,.025,d)
    local(f,M.frame,-w/2+.04,(h-.025)/2,0,.04,h-.025,d*.85)
    local(f,M.frame,w/2-.04,(h-.025)/2,0,.04,h-.025,d*.85)
    local(f,M.accent,0,h+.2,d/2-.015,w*.98,.4,.03)
    break
   case 'chair':
    local(f,M.fabric,0,.45,0,w*.75,.07,d*.72)
    local(f,M.fabric,0,.72,-d*.33,w*.72,.5,.06)
    local(f,M.frame,0,.21,0,.06,.42,.06)
    break
   case 'stool':
    local(f,M.accent,0,h-.03,0,w*.9,.06,d*.9);local(f,M.frame,0,(h-.06)/2,0,.05,h-.06,.05);break
   case 'table':case 'high-table':case 'coffee-table':case 'side-table':
    local(f,f.type==='table'?M.timber:M.laminate,0,h-.02,0,w,.04,d)
    if(f.type==='table'&&w>3){local(f,M.frame,-w/4,(h-.04)/2,0,.12,h-.04,d*.4);local(f,M.frame,w/4,(h-.04)/2,0,.12,h-.04,d*.4)}
    else local(f,M.frame,0,(h-.04)/2,0,.12,h-.04,Math.min(.12,d*.4)*(f.type==='high-table'?4:1))
    break
   case 'sofa':case 'lounge-chair':
    local(f,M.fabric,0,.21,0,w,.42,d)
    local(f,M.fabric,0,.6,d/2-.1,w,.36,.2)
    local(f,M.fabric,-w/2+.06,.52,0,.12,.2,d);local(f,M.fabric,w/2-.06,.52,0,.12,.2,d)
    break
   case 'counter':
    local(f,M.carcass,0,(h-.03)/2,0,w,h-.03,d);local(f,M.worktop,0,h-.015,0,w,.03,d+.02);break
   case 'island':
    local(f,M.timber,0,(h-.03)/2,0,w,h-.03,d*.9);local(f,M.worktop,0,h-.015,0,w+.04,.03,d);break
   case 'wall-cabinet':
    local(f,M.carcass,0,y+h/2,0,w,h,d);break
   case 'screen':
    local(f,M.dark,0,y+h/2,0,w,h,d);break
   case 'whiteboard':
    local(f,M.board,0,1.4,0,w,1.1,.03);local(f,M.frame,-w/2+.05,.43,0,.04,.86,d);local(f,M.frame,w/2-.05,.43,0,.04,.86,d);break
   case 'reception-desk':
    local(f,M.timber,0,h/2,0,w,h,d);local(f,M.worktop,0,h+.015,.05,w+.05,.03,d*.55);break
   case 'comms-rack':case 'printer':
    local(f,f.type==='printer'?M.laminate:M.dark,0,h/2,0,w,h,d);break
   default:
    local(f,M.carcass,0,y+h/2,0,w,h,d)
  }
 }
 // Partitions. Glazed runs get a frame, glass, head and a manifestation band.
 for(const p of data.partitions){
  const runs=[]
  let a=p.a
  const along=q=>Math.hypot(q[0]-p.a[0],q[1]-p.a[1])
  for(const gap of [...p.doorGaps].sort((g,h)=>Math.min(along(g[0]),along(g[1]))-Math.min(along(h[0]),along(h[1])))){
   const [g0,g1]=along(gap[0])<along(gap[1])?gap:[gap[1],gap[0]]
   runs.push([a,g0]);a=g1
   seg(M.partition,g0,g1,2.1+(H-2.1)/2,H-2.1,p.thicknessM)
  }
  runs.push([a,p.b])
  for(const [s,e] of runs){
   if(p.type==='glazed'){
    seg(M.frame,s,e,.03,.06,p.thicknessM);seg(M.frame,s,e,H-.03,.06,p.thicknessM)
    seg(M.glass,s,e,H/2,H-.12,.02);seg(M.manifest,s,e,1.1,.12,.025)
   }else seg(M.partition,s,e,H/2,H,p.thicknessM)
  }
 }
 for(const door of data.doors){
  const end=[door.hinge[0]+Math.cos(door.openAngle)*door.widthM,door.hinge[1]-Math.sin(door.openAngle)*door.widthM]
  seg(M.door,door.hinge,end,1.05,2.1,.045)
 }
 for(const [mat,matrices] of boxes){
  const mesh=new T.InstancedMesh(unit,mat,matrices.length)
  matrices.forEach((m,i)=>mesh.setMatrixAt(i,m))
  mesh.castShadow=!mat.transparent;mesh.receiveShadow=true
  group.add(mesh)
 }
 // Room floor finishes as thin plan polygons above the existing floor.
 for(const room of data.rooms){
  if(room.enclosure!=='enclosed'&&room.function!=='kitchen')continue
  const shape=new T.Shape();room.polygon.forEach((q,i)=>i?shape.lineTo(q[0],-q[1]):shape.moveTo(q[0],-q[1]))
  const mesh=new T.Mesh(new T.ShapeGeometry(shape),solid(tint[room.function]??0xdddddd,.95))
  mesh.rotation.x=-Math.PI/2;mesh.position.y=.005;mesh.receiveShadow=true
  mesh.userData.planPolygon=room.polygon.map(q=>[q[0],q[1],0])
  group.add(mesh)
 }

 // Walking blockers: partitions outside door gaps, and furniture below 1.2 m.
 const walls=[]
 for(const p of data.partitions){
  let pieces=[[p.a,p.b]]
  for(const g of p.doorGaps){
   const next=[]
   for(const [s,e] of pieces){
    const len=Math.hypot(e[0]-s[0],e[1]-s[1]),t=q=>((q[0]-s[0])*(e[0]-s[0])+(q[1]-s[1])*(e[1]-s[1]))/len/len
    const [t0,t1]=[t(g[0]),t(g[1])].sort((x,y)=>x-y)
    if(t1<=0||t0>=1){next.push([s,e]);continue}
    const lerp=k=>[s[0]+(e[0]-s[0])*k,s[1]+(e[1]-s[1])*k]
    if(t0>0)next.push([s,lerp(t0)]);if(t1<1)next.push([lerp(t1),e])
   }
   pieces=next
  }
  walls.push(...pieces)
 }
 const solids=data.furniture.filter(f=>f.y<1.2&&f.type!=='screen')
 function distSeg(x,z,a,b){const dx=b[0]-a[0],dz=b[1]-a[1],l=dx*dx+dz*dz;let k=l?((x-a[0])*dx+(z-a[1])*dz)/l:0;k=Math.max(0,Math.min(1,k));return Math.hypot(x-a[0]-dx*k,z-a[1]-dz*k)}
 function blocks(x,z){
  for(const [a,b] of walls)if(distSeg(x,z,a,b)<.2)return true
  for(const f of solids){
   const c=Math.cos(f.rotation),s=Math.sin(f.rotation),dx=x-f.centre[0],dz=z-f.centre[1]
   const lx=dx*c-dz*s,lz=dx*s+dz*c
   if(Math.abs(lx)<f.w/2+.12&&Math.abs(lz)<f.d/2+.12)return true
  }
  return false
 }
 function drawPlan(ctx,xy,sc){
  for(const room of data.rooms){
   ctx.beginPath();room.polygon.forEach((q,i)=>{const p=xy(q);i?ctx.lineTo(...p):ctx.moveTo(...p)});ctx.closePath()
   ctx.fillStyle=mapTint[room.function]||'#e4e4e4';ctx.globalAlpha=.85;ctx.fill();ctx.globalAlpha=1
  }
  ctx.fillStyle='#8a979c'
  for(const f of solids){
   const c=Math.cos(f.rotation),s=Math.sin(f.rotation),corners=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,k])=>[f.centre[0]+i*f.w/2*c+k*f.d/2*s,f.centre[1]-i*f.w/2*s+k*f.d/2*c])
   ctx.beginPath();corners.forEach((q,i)=>{const p=xy(q);i?ctx.lineTo(...p):ctx.moveTo(...p)});ctx.closePath();ctx.globalAlpha=.55;ctx.fill();ctx.globalAlpha=1
  }
  for(const p of data.partitions){
   ctx.strokeStyle=p.type==='glazed'?'#2f7fb5':'#2a3238';ctx.lineWidth=Math.max(1,p.thicknessM*sc*1.4)
   ctx.beginPath();ctx.moveTo(...xy(p.a));ctx.lineTo(...xy(p.b));ctx.stroke()
  }
 }
 boot?.log?.('Design '+data.option+' '+data.revision+': '+data.rooms.length+' zones, '+data.furniture.length+' items')
 return {data,group,blocks,drawPlan,views:data.views}
}
