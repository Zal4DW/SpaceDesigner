import * as T from './three.module.js';

// A fixed sphere allows modest shifts as the viewer walks between the two
// elevations. The angle is relative to the plan's +Z axis, not true north.
// Tanfield's values are the defaults; another site passes its own image and registration.
const tau = Math.PI * 2;

export async function loadPanorama(group, renderer, {url = './canonmills.webp', startDeg = -89,
  centre: at = [0, 1.65, 4], radius = 64} = {}) {
  const start = startDeg * Math.PI / 180, centre = new T.Vector3(...at);
  const photo = new Image();
  photo.decoding = 'async';
  await new Promise((resolve,reject)=>{
    photo.onload = resolve;
    photo.onerror = () => reject(new Error('Exterior panorama unavailable'));
    photo.src = url;
  });
  const w = photo.naturalWidth, h = photo.naturalHeight;
  if (renderer.isSoftware) {
    const buffer = document.createElement('canvas');
    buffer.width = w; buffer.height = h;
    const ctx = buffer.getContext('2d', {willReadFrequently:true});
    ctx.drawImage(photo,0,0);
    const pixels = new Uint32Array(ctx.getImageData(0,0,w,h).data.buffer);
    buffer.width = buffer.height = 1;
    renderer.paintPanorama = softwarePanorama(pixels,w,h,centre,radius,start);
    renderer.lastKey = '';
    return;
  }
  const texture = new T.Texture(photo);
  texture.colorSpace = T.SRGBColorSpace;
  texture.wrapS = T.RepeatWrapping;
  texture.needsUpdate = true;
  const geo = new T.SphereGeometry(radius,128,64,Math.PI/2-start);
  const uv = geo.attributes.uv;
  // Only the middle latitudes need resolution. Clamp beyond the blended caps.
  for(let i=0;i<uv.count;i++){
    uv.setXY(i,1-uv.getX(i),.5+(uv.getY(i)-.5)*w/(2*h));
  }
  const sphere = new T.Mesh(geo,new T.MeshBasicMaterial({
    map:texture, side:T.BackSide, fog:false, toneMapped:false, depthWrite:false
  }));
  sphere.position.copy(centre);
  sphere.renderOrder=-100;
  group.add(sphere);
}

// Same ray/sphere intersections as WebGL. Interpolate short horizontal spans
// to avoid a pair of trigonometric calls per pixel in the Canvas renderer.
function softwarePanorama(pixels,w,h,centre,radius,start) {
  let frame, dst;
  return (ctx,cam,W,H,f)=>{
    if(!frame || frame.width!==W || frame.height!==H) {
      frame=ctx.createImageData(W,H);
      dst=new Uint32Array(frame.data.buffer);
    }
    const m=cam.matrixWorld.elements, ox=m[12]-centre.x, oy=m[13]-centre.y, oz=m[14]-centre.z;
    const r2=radius*radius-ox*ox-oy*oy-oz*oz;
    let u,v;
    function sample(i,sy) {
      const sx=(i+.5-W/2)/f;
      const dx=sx*m[0]+sy*m[4]-m[8], dy=sx*m[1]+sy*m[5]-m[9], dz=sx*m[2]+sy*m[6]-m[10];
      const a=1+sx*sx+sy*sy, b=ox*dx+oy*dy+oz*dz;
      const t=(Math.sqrt(b*b+a*r2)-b)/a;
      u=(Math.atan2(-ox-t*dx,oz+t*dz)-start)*w/tau;
      v=Math.max(0,Math.min(h-1,h*.5-Math.asin(Math.max(-1,Math.min(1,(oy+t*dy)/radius)))*w/tau));
    }
    for(let j=0;j<H;j++){
      const sy=(H/2-j-.5)/f;
      sample(0,sy);
      for(let i=0;i<W;i+=16){
        let x=u,y=v;
        sample(i+16,sy);
        const dx=(u-x-w*Math.round((u-x)/w))/16,dy=(v-y)/16;
        const stop=Math.min(i+16,W);
        for(let col=i;col<stop;col++,x+=dx,y+=dy){
          dst[j*W+col]=pixels[(y|0)*w+((x+w)|0)%w];
        }
      }
    }
    ctx.putImageData(frame,0,0);
  };
}
