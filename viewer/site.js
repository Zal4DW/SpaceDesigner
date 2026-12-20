// Generic site support. The spaceplanner pipeline writes data/<site>/shell.json
// from the frozen base DXF and data/<site>/site.json from the project record.
// Coordinates are viewer metres: X across the plan, Z page down, Y up.

const $ = id => document.getElementById(id);

// Replace the Tanfield wording in the page with the site's own. Text only:
// every value goes in through textContent or a checked link.
export function applySiteText(site) {
  document.title = site.title + ' | Space Designer';
  const meta = document.querySelector('meta[name="description"]');
  if (meta) meta.content = site.description || site.title;
  document.querySelector('.identity h1').textContent = site.title;
  document.querySelector('.identity p').textContent = site.subtitle || '';
  document.querySelector('.mark').textContent = site.mark || site.title.slice(0, 1);
  const startTitle = document.querySelector('#startup .title');
  if (startTitle && startTitle.firstChild) startTitle.firstChild.textContent = site.startupTitle || site.title.toUpperCase();
  const area = document.querySelector('.mini-bottom span');
  if (area) area.textContent = site.areaLabel || '';
  const about = $('about');
  const keep = new Set([about.querySelector('.dialog-head'), $('closeInfo2')]);
  for (const child of [...about.children]) if (!keep.has(child)) child.remove();
  about.querySelector('.dialog-head h2').textContent = site.about?.heading || 'Concept model';
  const before = $('closeInfo2');
  for (const text of site.about?.paragraphs || []) {
    const p = document.createElement('p'); p.textContent = text; about.insertBefore(p, before);
  }
  if (site.about?.facts?.length) {
    const dl = document.createElement('dl');
    for (const [term, detail] of site.about.facts) {
      const dt = document.createElement('dt'); dt.textContent = term;
      const dd = document.createElement('dd'); dd.textContent = detail;
      dl.append(dt, dd);
    }
    about.insertBefore(dl, before);
  }
  if (site.photos?.length) {
    const box = document.createElement('div'); box.className = 'reference';
    for (const ph of site.photos) {
      if (!/^[\w.-]+$/.test(ph.file)) continue;
      const fig = document.createElement('figure'), img = document.createElement('img');
      img.loading = 'lazy'; img.src = 'data/' + site.id + '/' + ph.file; img.alt = ph.alt || '';
      const cap = document.createElement('figcaption'); cap.textContent = ph.caption || '';
      fig.append(img, cap); box.append(fig);
    }
    about.insertBefore(box, before);
  }
  if (site.context?.note) {
    const dl = document.createElement('dl'), dt = document.createElement('dt'), dd = document.createElement('dd');
    dt.textContent = 'View outside'; dd.textContent = site.context.note;
    const small = document.createElement('small'); small.id = 'panoStatus'; small.textContent = 'Loading the panorama';
    dd.append(document.createElement('br'), small); dl.append(dt, dd); about.insertBefore(dl, before);
  }
  for (const link of site.about?.links || []) {
    if (!/^https:\/\//.test(link.href)) continue;
    const a = document.createElement('a');
    a.href = link.href; a.target = '_blank'; a.rel = 'noopener'; a.textContent = link.text;
    about.insertBefore(a, before);
  }
}

// Split an edge around any openings that lie on it, so walls stop at doors.
function openingsOn(a, b, openings, V) {
  const len = a.distanceTo(b), dir = b.clone().sub(a).divideScalar(len), spans = [];
  for (const o of openings) {
    const p = new V(...o.a), q = new V(...o.b);
    const off = v => Math.abs((v.x - a.x) * dir.y - (v.y - a.y) * dir.x);
    if (off(p) > .25 || off(q) > .25) continue;
    let t0 = p.clone().sub(a).dot(dir), t1 = q.clone().sub(a).dot(dir);
    if (t0 > t1) [t0, t1] = [t1, t0];
    if (t1 < .01 || t0 > len - .01) continue;
    spans.push([Math.max(0, t0), Math.min(len, t1), o]);
  }
  spans.sort((x, y) => x[0] - y[0]);
  return {len, dir, spans};
}

// Build the empty shell from shell.json: floor edges classified as wall,
// external glazing or internal glazing, openings as doors, columns as drawn.
// Returns the daylight edges (external glazing with its inward normal).
export function buildShell({THREE, data, height = 2.7, sillM = null, shell, columns, wall, glazing, door, box, trim, columnMat, floorPts}) {
  const V = THREE.Vector2;
  const daylight = [];
  const inside = (x, z) => {
    let ok = false;
    for (let i = 0, j = floorPts.length - 1; i < floorPts.length; j = i++) {
      const p = floorPts[i], q = floorPts[j];
      if ((p.y > z) !== (q.y > z) && x < (q.x - p.x) * (z - p.y) / (q.y - p.y) + p.x) ok = !ok;
    }
    return ok;
  };
  for (const e of data.edges) {
    const a = new V(...e.a), b = new V(...e.b);
    if (a.distanceTo(b) < .03) continue;
    const {len, dir, spans} = openingsOn(a, b, data.openings, V);
    let t = 0;
    const draw = (t0, t1) => {
      if (t1 - t0 < .03) return;
      const p = a.clone().addScaledVector(dir, t0), q = a.clone().addScaledVector(dir, t1);
      if (e.type === 'external-glazing') glazing(p, q, {sillM});
      else if (e.type === 'atrium-glazing' || e.type === 'internal-glazing') glazing(p, q, {internal: true});
      else wall(p, q);
    };
    for (const [t0, t1, o] of spans) {
      draw(t, t0);
      door(a.clone().addScaledVector(dir, t0), a.clone().addScaledVector(dir, t1));
      t = t1;
    }
    draw(t, len);
    if (e.type === 'external-glazing') {
      const mid = a.clone().add(b).multiplyScalar(.5);
      let n = new V(-dir.y, dir.x);
      if (!inside(mid.x + n.x * .3, mid.y + n.y * .3)) n.negate();
      daylight.push({a: [a.x, a.y], b: [b.x, b.y], inward: [n.x, n.y]});
    }
  }
  // An opening that sits on no edge (for example in a recess) still gets a door.
  for (const o of data.openings) {
    const onEdge = data.edges.some(e => openingsOn(new V(...e.a), new V(...e.b), [o], V).spans.length);
    if (!onEdge) door(new V(...o.a), new V(...o.b));
  }
  for (const c of data.columns) {
    const pts = c.outline.map(p => new V(...p));
    const square = c.shape === 'square' || c.shape === 'rectangular';
    if (square && pts.length >= 4) {
      // Size and turn the box from the drawn outline's longest side.
      let best = 0, angle = 0;
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i], q = pts[(i + 1) % pts.length], l = p.distanceTo(q);
        if (l > best) { best = l; angle = -Math.atan2(q.y - p.y, q.x - p.x); }
      }
      const side = Math.max(best, c.radiusM * 2);
      box(shell, c.centre[0], height / 2, c.centre[1], side, height, side, columnMat, angle);
      box(shell, c.centre[0], .03, c.centre[1], side + .044, .06, side + .044, trim, angle);
      columns.push({x: c.centre[0], z: c.centre[1], r: side * .62});
    } else {
      const r = c.radiusM, round = c.shape !== 'octagonal';
      const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, height, round ? 24 : 8), columnMat);
      m.position.set(c.centre[0], height / 2, c.centre[1]); m.rotation.y = Math.PI / 8;
      m.castShadow = m.receiveShadow = true; shell.add(m);
      columns.push({x: c.centre[0], z: c.centre[1], r});
    }
  }
  return {daylight};
}

// A neutral outlook for sites without a captured panorama: a sky dome and the
// ground at street level, so windows read as windows. It is not the real view.
export function buildBackdrop({THREE, group, centre, floorLevelM = 10}) {
  const c = document.createElement('canvas'); c.width = 8; c.height = 256;
  const ctx = c.getContext('2d'), g = ctx.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0, '#8fb3cf'); g.addColorStop(.45, '#c9dbe6'); g.addColorStop(.5, '#e4e9ea');
  g.addColorStop(.52, '#b9bdb8'); g.addColorStop(1, '#8f948f');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 8, 256);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(140, 32, 16),
    new THREE.MeshBasicMaterial({map: tex, side: THREE.BackSide, fog: false, toneMapped: false}));
  sky.position.set(centre.x, 1.65, centre.y); group.add(sky);
  const ground = new THREE.Mesh(new THREE.CircleGeometry(130, 48),
    new THREE.MeshBasicMaterial({color: 0x9aa09a, fog: false}));
  ground.rotation.x = -Math.PI / 2; ground.position.set(centre.x, -floorLevelM, centre.y); group.add(ground);
}

// One link can hold several sites: data/sites.json lists them, and choosing one
// reloads the page with #site=<id>. The native select gives the phone its own picker.
export async function sitePicker(current) {
  const r = await fetch('data/sites.json', {cache: 'no-cache'});
  if (!r.ok) return;
  const sites = (await r.json()).sites || [];
  if (sites.length < 2) return;
  const identity = document.querySelector('.identity');
  const select = document.createElement('select');
  select.className = 'site-picker'; select.setAttribute('aria-label', 'Choose a site');
  for (const s of sites) {
    if (!/^[a-z0-9-]*$/.test(s.id)) continue;
    const o = document.createElement('option'); o.value = s.id;
    o.textContent = s.title + (s.place ? ' · ' + s.place : '');
    o.selected = (s.id === 'tanfield-f3' ? '' : s.id) === current;
    select.append(o);
  }
  select.onchange = () => {
    try { sessionStorage.setItem('spaceplanner-site', select.value); } catch {}
    location.hash = 'site=' + select.value; location.reload();
  };
  const chevron = document.createElement('span'); chevron.className = 'site-chevron'; chevron.textContent = '▾';
  chevron.setAttribute('aria-hidden', 'true');
  identity.classList.add('has-picker'); identity.append(chevron, select);
}
