import * as T from './three.module.js';
// Canvas projection fallback. It uses exactly the same world geometry and navigation as WebGL.
export class SoftwareRenderer{
 constructor(canvas){this.canvas=canvas;this.ctx=canvas.getContext('2d',{alpha:false});if(!this.ctx)throw new Error('Canvas unavailable');this.shadowMap={};this.capabilities={getMaxAnisotropy:()=>1};this.pr=1;this.lastKey='';this.cache=null;this.isSoftware=true}
 setPixelRatio(p){this.pr=Math.min(p,1.25)}
 setSize(w,h){this.w=w;this.h=h;this.canvas.width=Math.round(w*this.pr);this.canvas.height=Math.round(h*this.pr);this.lastKey=''}
 render(scene,cam){
  scene.updateMatrixWorld(true);cam.updateMatrixWorld(true);cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
  let groups=scene.children.filter(g=>g.isGroup);
  const key=[cam.position.x,cam.position.y,cam.position.z,cam.quaternion.x,cam.quaternion.y,cam.quaternion.z,cam.quaternion.w,cam.fov,...groups.map(g=>g.visible)].map(x=>typeof x==='number'?x.toFixed(3):x).join(',');
  if(key===this.lastKey)return;this.lastKey=key;
  if(!this.cache)this.cache=groups.map(g=>({g,faces:this.collect(g)}));
  const ctx=this.ctx,W=this.canvas.width,H=this.canvas.height;const f=H/(2*Math.tan(T.MathUtils.degToRad(cam.fov/2)));
  const proj=cam.matrixWorld.elements
  const ground=(face)=>{
    const y=face.userData.surface,dy=y-cam.position.y
    if(!face.userData.samples){
      const t=face.map.image
      face.userData.samples=new Uint32Array(t.getContext('2d').getImageData(0,0,t.width,t.height).data.buffer)
    }
    if(!this.buf||this.buf.width!==W||this.buf.height!==H){
      this.buf=document.createElement('canvas');this.buf.width=W;this.buf.height=H;this.work=this.buf.getContext('2d')
      this.frame=this.work.createImageData(W,H);this.words=new Uint32Array(this.frame.data.buffer)
    }
    const dst=this.words,src=face.userData.samples,span=face.map.image.width,scale=span/40
    dst.fill(0)
    for(let j=0;j<H;j++){
      const slope=(H/2-j-.5)/f
      const t=dy/(proj[5]*slope-proj[9])
      if(t<=0||t>140)continue
      const dx=t*scale*proj[0]/f,dz=t*scale*proj[2]/f
      let tx=(cam.position.x+20+t*(proj[4]*slope-proj[8]))*scale+(.5-W/2)*dx
      let tz=(cam.position.z+20+t*(proj[6]*slope-proj[10]))*scale+(.5-W/2)*dz
      for(let i=0,idx=j*W;i<W;i++,tx+=dx,tz+=dz,idx++){
        if(tx>=0&&tz>=0&&tx<span&&tz<span)dst[idx]=src[(tz|0)*span+(tx|0)]
      }
    }
    this.work.putImageData(this.frame,0,0);ctx.save();ctx.clip();ctx.drawImage(this.buf,0,0);ctx.restore()
  }
  if(groups[0]?.visible && this.paintPanorama) this.paintPanorama(ctx,cam,W,H,f);
  else {
  const bg=ctx.createLinearGradient(0,0,0,H);if(groups[0]?.visible){bg.addColorStop(0,'#a2c1d6');bg.addColorStop(.46,'#dce8ec');bg.addColorStop(1,'#b7c2b8')}else{bg.addColorStop(0,'#dce5e8');bg.addColorStop(1,'#becbd0')}
  ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);
  }
  const v=cam.matrixWorldInverse.elements;
  const toView=p=>[v[0]*p[0]+v[4]*p[1]+v[8]*p[2]+v[12],v[1]*p[0]+v[5]*p[1]+v[9]*p[2]+v[13],-(v[2]*p[0]+v[6]*p[1]+v[10]*p[2]+v[14])];
  const near=.045;
  function clip(p){let o=[];for(let i=0;i<p.length;i++){let a=p[i],b=p[(i+1)%p.length],ia=a[2]>=near,ib=b[2]>=near;if(ia)o.push(a);if(ia!==ib){let t=(near-a[2])/(b[2]-a[2]);o.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,near])}}return o}
  const screens=[];
  for(const entry of this.cache){
    if(!entry.g.visible)continue;
    for(const face of entry.faces){
      const n=face.part?.faceNormal
      if(n && (cam.position.x-face.p[0][0])*n[0]+(cam.position.z-face.p[0][2])*n[1]<=0)continue
      let p=face.p.map(toView);if(p.every(q=>q[2]<near))continue;
      let depth=p.reduce((a,b)=>a+b[2],0)/p.length;if(p.some(q=>q[2]<near))p=clip(p);if(p.length<3)continue;
      let q=p.map(a=>[W/2+f*a[0]/a[2],H/2-f*a[1]/a[2]]);let xs=q.map(q=>q[0]),ys=q.map(q=>q[1]);if(Math.max(...xs)<0||Math.min(...xs)>W||Math.max(...ys)<0||Math.min(...ys)>H)continue;
      // Painter passes: landscape and atrium first; ceilings/floors beneath the interior wall faces.
      screens.push({q,depth,group:face.part?toView(face.part.building)[2]:depth,detail:face.part?.detail||0,c:face.c,alpha:face.alpha,pass:face.pass,surface:face.surface});
    }
  }
  screens.sort((a,b)=>a.pass-b.pass||b.group-a.group||a.detail-b.detail||b.depth-a.depth);
  for(let s of screens){ctx.globalAlpha=s.alpha;ctx.fillStyle=s.c;ctx.beginPath();s.q.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();if(s.surface){ground(s.surface);continue}ctx.fill();if(s.alpha===1){ctx.strokeStyle=s.c;ctx.lineWidth=.45;ctx.stroke()}}
  ctx.globalAlpha=1;
 }
 collect(root){
  const faces=[];let order=root.parent.children.filter(x=>x.isGroup).indexOf(root);
  const cv=new T.Vector3(),temp=new T.Matrix4(),normal=new T.Vector3(),aV=new T.Vector3(),bV=new T.Vector3(),light=new T.Vector3(-.35,.85,.23).normalize();
  let part;
  function add(pts,color,alpha,pass){
   if(pts.length<3)return;
   aV.set(pts[1][0]-pts[0][0],pts[1][1]-pts[0][1],pts[1][2]-pts[0][2]);bV.set(pts[2][0]-pts[0][0],pts[2][1]-pts[0][1],pts[2][2]-pts[0][2]);normal.crossVectors(aV,bV).normalize();
   const k=.66+.37*Math.abs(normal.dot(light));const col=color.clone().multiplyScalar(k);let css=col.getStyle(T.SRGBColorSpace);faces.push({p:pts,c:css,alpha,pass,part});
  }
  const cube=[[-.5,-.5,-.5],[.5,-.5,-.5],[.5,.5,-.5],[-.5,.5,-.5],[-.5,-.5,.5],[.5,-.5,.5],[.5,.5,.5],[-.5,.5,.5]];
  const cubeFaces=[[0,1,2,3],[5,4,7,6],[4,0,3,7],[1,5,6,2],[3,2,6,7],[4,5,1,0]];
  const oct=[[0,1,0],[1,0,0],[0,0,1],[-1,0,0],[0,0,-1],[0,-1,0]],octfaces=[[0,1,2],[0,2,3],[0,3,4],[0,4,1],[5,2,1],[5,3,2],[5,4,3],[5,1,4]];
  function geom(mesh,matrix,color){
   let m=mesh.material;if(Array.isArray(m))m=m[0];if(!m||m.isShaderMaterial)return;let g=mesh.geometry;let alpha=m.transparent?m.opacity:1;
   let pass=order===0?0:order===4?1:order===2||order===3?2:3;
   part=mesh.userData.building?mesh.userData:null
   if(part)pass=-1
   if(g.type==='ShapeGeometry')pass=order===4?1:2;
   if(order===0&&mesh.scale.x>100)pass=mesh.scale.z>100?-3:-2;
   if(!part&&order===0&&g.type==='BoxGeometry'&&mesh.position.y<0&&mesh.position.y>-3.8)pass=.1;
   const transform=p=>{cv.set(...p).applyMatrix4(matrix);return [cv.x,cv.y,cv.z]};
   if(mesh.userData.planPolygon){
     if(order===3||order===1&&mesh.position.y<0)return
     add(mesh.userData.planPolygon.map(transform),color,alpha,pass)
     if(m.userData.surface!==undefined)faces[faces.length-1].surface=m
     return
   }
   if(order===2)pass=2.3
   if(order===4&&g.type==='RingGeometry')pass=.5
   if(order===1&&m.transparent)pass=2.7
   if(order===1&&m.opacity>.5&&m.transparent)pass=2.8
   if(g.type==='BoxGeometry'){let ps=cube.map(transform);for(let f of cubeFaces)add(f.map(i=>ps[i]),color,alpha,pass);return}
   if(order===0&&mesh.isInstancedMesh&&g.type==='IcosahedronGeometry'){let ps=oct.map(transform);for(let f of octfaces)add(f.map(i=>ps[i]),color,alpha,pass);return}
   const pos=g.getAttribute('position');if(!pos)return;let ps=[];for(let i=0;i<pos.count;i++)ps.push(transform([pos.getX(i),pos.getY(i),pos.getZ(i)]));const idx=g.index;let n=idx?idx.count:pos.count;for(let i=0;i<n;i+=3){let f=idx?[idx.getX(i),idx.getX(i+1),idx.getX(i+2)]:[i,i+1,i+2];add(f.map(j=>ps[j]),color,alpha,pass)}
  }
  root.traverse(mesh=>{if(!mesh.isMesh)return;for(let n=mesh;n!==root;n=n.parent)if(!n.visible)return;let m=mesh.material;let color=m.color||new T.Color(0xffffff);
    if(mesh.isInstancedMesh){for(let i=0;i<mesh.count;i++){mesh.getMatrixAt(i,temp);temp.premultiply(mesh.matrixWorld);let c=color.clone();if(mesh.instanceColor){mesh.getColorAt(i,c)}geom(mesh,temp,c)}}else geom(mesh,mesh.matrixWorld,color);
  });return faces;
 }
}
