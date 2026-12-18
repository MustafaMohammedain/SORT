'use strict';
const el = id => document.getElementById(id);
const all = s => Array.from(document.querySelectorAll(s));

const SLIDES = [
  {
    id: 'parcels',
    tab: 'Number parcels',
    tag: '01 / Cadastral blocks',
    title: 'Number parcels by block',
    desc: 'Start at the top left of each block and number parcels row by row or in a serpentine zigzag, restarting cleanly in every group.',
    chips: ['Grid reading order', 'Serpentine zigzag', 'Restart per block'],
    actionHref: '#example',
    actionText: 'See steps & output ↓',
    kind: 'dataset',
    dataset: 'parcels',
    defaultMethod: 'zigzag',
    modes: [['source', 'Input IDs'], ['reading', 'Reading'], ['zigzag', 'Zigzag']]
  },
  {
    id: 'survey',
    tab: 'Order points',
    tag: '02 / Corridor surveys',
    title: 'Order survey points by chainage',
    desc: 'Project survey points onto a road or pipeline alignment, sort by increasing or decreasing chainage, and break ties by signed offset.',
    chips: ['Chainage along line', 'Signed offset tie-break', '36 survey points'],
    actionHref: '#example',
    actionText: 'See steps & output ↓',
    kind: 'dataset',
    dataset: 'survey',
    defaultMethod: 'forward',
    modes: [['source', 'Input IDs'], ['forward', 'Ascending'], ['reverse', 'Descending']]
  },
  {
    id: 'sheets',
    tab: 'Index map sheets',
    tag: '03 / Rotated grids',
    title: 'Index rotated map sheets',
    desc: 'Follow rows aligned to a 25° tilted sheet grid, keeping numbering consistent in the grid’s own orientation across all 48 sheets.',
    chips: ['25° CCW grid angle', '48 map sheets', 'Reading or zigzag'],
    actionHref: '#example',
    actionText: 'See steps & output ↓',
    kind: 'dataset',
    dataset: 'sheets',
    defaultMethod: 'zigzag',
    modes: [['source', 'Input IDs'], ['reading', 'Reading'], ['zigzag', 'Zigzag']]
  },
  {
    id: 'curves',
    tab: 'Spatial curves',
    tag: '04 / Locality curves',
    title: 'Keep neighbours close with curves',
    desc: 'Group nearby features together using space-filling curves. Compare Hilbert’s continuous edge-to-edge path with Morton’s Z-order quadrants.',
    chips: ['Hilbert curve', 'Morton Z-order', '16-cell locality'],
    actionHref: '#review',
    actionText: 'Compare all 7 orders ↓',
    kind: 'order',
    defaultOrderKey: 'hilbert',
    modes: [['hilbert', 'Hilbert', 3], ['morton', 'Morton Z-order', 4]]
  },
  {
    id: 'paths',
    tab: 'Visit & radial',
    tag: '05 / Routing & radial',
    title: 'Plan visit paths & radial sequences',
    desc: 'Sequence field inspections with nearest-neighbour + 2-opt path improvement, or number radial landmarks clockwise around a centre point.',
    chips: ['Nearest + 2-opt', 'Clockwise radial', 'Field visit ready'],
    actionHref: '#review',
    actionText: 'Compare all 7 orders ↓',
    kind: 'order',
    defaultOrderKey: 'nearest',
    modes: [['nearest', 'Nearest + 2-opt', 5], ['clockwise', 'Clockwise radial', 6]]
  }
];

let slideIndex = 0;
let dataset = 'parcels';
let method = 'zigzag';
let source = false;
let group = 0;
let focusId = null;
let orderModeKey = 'hilbert';

const P = () => dataset === 'parcels';
const S = () => dataset === 'sheets';
const R = () => dataset === 'survey';
const entry = () => DATA.layers[dataset][method];
const choices = () => P() ? ['BLK1', 'BLK2', 'BLK3'] : R() ? ['STN 01–12', 'STN 13–24', 'STN 25–36'] : ['All sheets'];
const extent = r => P() ? Number(r.block.slice(-1)) - 1 : R() ? Math.floor((Number(r.station_tag.slice(-2)) - 1) / 12) : 0;
const visibleRows = () => entry().rows.filter(r => extent(r) === group);
const code = t => '<code>' + t + '</code>';
const esc = t => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const prefersReducedMotion = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const BADGE_DEFS = '<defs><filter id="labelShadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="1" stdDeviation="1.4" flood-color="#0f1722" flood-opacity="0.16"/></filter></defs>';

function renderBadge(x, y, label, role, dims) {
  const { w, h, rx, fontSize } = dims;
  const x0 = +(x - w / 2).toFixed(2);
  const y0 = +(y - h / 2).toFixed(2);
  let fill = 'var(--label-bg)';
  let stroke = 'var(--label-border)';
  let strokeWidth = '1.6';
  let textFill = 'var(--label-ink)';
  let filter = ' filter="url(#labelShadow)"';
  let haloRing = '';

  if (role === 'start') {
    fill = '#c50f22';
    stroke = '#ffffff';
    strokeWidth = '2';
    textFill = '#ffffff';
    filter = ' filter="url(#labelShadow)"';
    haloRing = '<rect x="' + (x0 - 2.5) + '" y="' + (y0 - 2.5) + '" width="' + (w + 5) + '" height="' + (h + 5) + '" rx="' + (rx + 2) + '" fill="none" stroke="rgba(197,15,34,0.28)" stroke-width="2"/>';
  } else if (role === 'end') {
    fill = 'var(--label-end-bg)';
    stroke = '#ffffff';
    strokeWidth = '2';
    textFill = 'var(--label-end-ink)';
  } else if (role === 'source') {
    fill = 'var(--label-muted-bg)';
    stroke = 'var(--label-muted-border)';
    strokeWidth = '1.5';
    textFill = 'var(--label-muted-ink)';
    filter = '';
  }

  return haloRing +
    '<rect class="node" x="' + x0 + '" y="' + y0 + '" width="' + w + '" height="' + h + '" rx="' + rx + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + strokeWidth + '"' + filter + '/>' +
    '<text class="nodeText" x="' + x + '" y="' + +(y + fontSize * 0.36).toFixed(2) + '" text-anchor="middle" font-size="' + fontSize + '" font-weight="700" fill="' + textFill + '">' + esc(label) + '</text>';
}

function animateSequence(svgEl) {
  if (!svgEl || prefersReducedMotion()) return;
  const segs = Array.from(svgEl.querySelectorAll('.seq-seg'));
  const hits = Array.from(svgEl.querySelectorAll('.hit'));
  const totalSegMs = Math.min(820, Math.max(360, segs.length * 48));
  const perSeg = segs.length ? totalSegMs / segs.length : 0;

  segs.forEach((seg, idx) => {
    let len = 60;
    try { len = Math.ceil(seg.getTotalLength()); } catch {}
    if (!len || !isFinite(len)) len = 60;
    seg.style.transition = 'none';
    seg.style.strokeDasharray = len + ' ' + len;
    seg.style.strokeDashoffset = String(len);
    seg.getBoundingClientRect();
    seg.style.transition = 'stroke-dashoffset ' + Math.max(110, perSeg * 1.4).toFixed(0) + 'ms cubic-bezier(.22,.61,.36,1) ' + (idx * perSeg * 0.65).toFixed(0) + 'ms';
    seg.style.strokeDashoffset = '0';
  });

  hits.forEach((hit, idx) => {
    const delay = (idx * (totalSegMs / Math.max(1, hits.length)) * 0.55).toFixed(0);
    hit.style.transformOrigin = 'center';
    hit.style.transformBox = 'fill-box';
    hit.style.animation = 'seqPop 220ms cubic-bezier(.2,.8,.3,1) ' + delay + 'ms both';
  });
}

function drawDatasetMap(shouldAnimate = false) {
  const rows = visibleRows();
  const isRoad = R();
  const isParcel = P();
  const isSheet = S();
  const H = isSheet ? 476 : 322;
  const W = 640;
  const coords = rows.flatMap(r => r.ring || [r.p]);
  const xs = coords.map(v => v[0]);
  const ys = coords.map(v => v[1]);
  const xmin = Math.min(...xs), ymin = Math.min(...ys), xmax = Math.max(...xs), ymax = Math.max(...ys);
  const k = Math.min((W - (isRoad ? 92 : 94)) / (xmax - xmin), (H - (isSheet ? 66 : 72)) / (ymax - ymin));
  const xy = ([x, y]) => [+(W / 2 + (x - (xmin + xmax) / 2) * k).toFixed(2), +(H / 2 - 3 - (y - (ymin + ymax) / 2) * k).toFixed(2)];
  const points = rows.map(r => xy(r.p));
  const path = a => a.map(p => p.join(',')).join(' ');
  const t = (x, y, val, size, color = 'var(--ink)', anchor = 'middle', weight = 600) =>
    '<text x="' + x + '" y="' + y + '" text-anchor="' + anchor + '" fill="' + color + '" font-size="' + size + '" font-weight="' + weight + '">' + val + '</text>';

  let out = '<title>' + dataset + ' • ' + (source ? 'input feature IDs' : method) + '</title>' + BADGE_DEFS;

  if (isRoad) {
    const pointsRoad = path(DATA.road.map(xy));
    out += '<polyline points="' + pointsRoad + '" fill="none" stroke="var(--road-fill)" stroke-width="12" stroke-linejoin="round" stroke-linecap="round"/>';
    out += '<polyline points="' + pointsRoad + '" fill="none" stroke="#ffffff" stroke-dasharray="7 6" stroke-width="1.8"/>';
  }

  if (!isRoad) {
    rows.forEach((r, i) => {
      const poly = path(r.ring.map(xy));
      const fill = source ? 'var(--poly-b)' : (i === 0 ? 'var(--pale)' : i % 2 ? 'var(--poly-a)' : 'var(--poly-b)');
      const stroke = source ? 'var(--poly-stroke)' : (i === 0 ? 'var(--accent)' : 'var(--poly-stroke)');
      out += '<polygon points="' + poly + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + (isSheet ? 1.25 : 1.7) + '" stroke-linejoin="round"/>';
    });
  }

  if (!source) {
    for (let i = 1; i < points.length; i++) {
      const [x, y] = points[i - 1], [u, v] = points[i];
      const jump = method === 'reading' && i % (isSheet ? 8 : 4) === 0;
      const color = 'var(--accent)';
      const angle = 180 * Math.atan2(v - y, u - x) / Math.PI;
      const width = isSheet ? 2 : isRoad ? 2.4 : 2.8;
      if (!jump) {
        out += '<line x1="' + x + '" y1="' + y + '" x2="' + u + '" y2="' + v + '" stroke="var(--path-halo)" stroke-width="' + (width + 3) + '"/>';
        out += '<line class="seq-seg" x1="' + x + '" y1="' + y + '" x2="' + u + '" y2="' + v + '" stroke="' + color + '" stroke-width="' + width + '"/>';
      } else {
        out += '<line x1="' + x + '" y1="' + y + '" x2="' + u + '" y2="' + v + '" stroke="' + color + '" stroke-width="' + width + '" stroke-dasharray="7 6" opacity="0.75"/>';
      }
      const factor = isSheet ? 0.62 : isRoad ? 0.72 : 0.95;
      out += '<path transform="translate(' + ((x + u) / 2) + ' ' + ((y + v) / 2) + ') rotate(' + angle + ') scale(' + factor + ')" d="M-6 -6 L7 0 L-6 6 L-3 0Z" fill="' + color + '"/>';
    }
  }

  const dims = isParcel
    ? { w: 44, h: 26, rx: 8, fontSize: 13 }
    : isSheet
      ? { w: 30, h: 19, rx: 6, fontSize: 10.5 }
      : { w: 34, h: 24, rx: 8, fontSize: 12.5 };

  rows.forEach((r, i) => {
    const [x, y] = points[i];
    const value = source
      ? '#' + r.id
      : isParcel
        ? 'P' + r.val.slice(-2)
        : isSheet
          ? r.val
          : String(r.val).padStart(2, '0');
    const isFirst = !source && (isParcel ? i === 0 : entry().rows[0].id === r.id);
    const isLast = !source && (isParcel ? i === rows.length - 1 : entry().rows.at(-1).id === r.id);
    const role = source ? 'source' : isFirst ? 'start' : isLast ? 'end' : 'step';
    const aria = 'Feature ' + r.id + ', ' + r.val + (isRoad ? ', ' + r.chainage.toFixed(2) + ' metres' : '');

    out += '<g role="button" tabindex="0" class="hit" data-id="' + r.id + '" aria-label="' + aria + '"><title>' + aria + '</title>';
    if (r.ring) out += '<polygon class="edge" points="' + path(r.ring.map(xy)) + '" fill="transparent" stroke="none"/>';
    out += '<rect class="halo" x="' + (x - dims.w / 2 - 4) + '" y="' + (y - dims.h / 2 - 4) + '" width="' + (dims.w + 8) + '" height="' + (dims.h + 8) + '" rx="' + (dims.rx + 3) + '" fill="none" stroke="none" stroke-width="2"/>';
    out += renderBadge(x, y, value, role, dims);
    out += '</g>';
  });

  const scaleMetres = isSheet ? 200 : 100;
  const len = k * scaleMetres;
  out += '<g pointer-events="none">' + t(26, 22, 'N', 13, 'var(--ink)') +
    '<path d="M26 28L34 51L26 45L18 51Z" fill="var(--ink)"/><path d="M26 32L26 44L20 48Z" fill="var(--surface)"/>';
  out += '<path d="M18 ' + (H - 22) + ' v5 h' + len + ' v-5" fill="none" stroke="var(--sub)" stroke-width="2"/>' +
    t(len + 27, H - 13, scaleMetres + ' m', 12, 'var(--sub)', 'start');
  out += t(622, H - 13, 'EPSG:32640', 12, 'var(--sub)', 'end') + '</g>';

  const svg = el('drawing');
  svg.dataset.layer = dataset;
  svg.setAttribute('viewBox', '0 0 640 ' + H);
  svg.innerHTML = out;

  all('#drawing .hit').forEach(g => {
    const id = +g.dataset.id;
    const set = () => selectRow(id, true);
    g.onclick = set;
    g.onfocus = set;
    g.onmouseenter = () => selectRow(id, false);
    g.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); set(); } };
  });

  const cap = source
    ? 'The map shows source feature IDs before sorting. Switch modes to see the ordered sequence.'
    : isParcel
      ? (method === 'zigzag' ? '<b>Follow P04 → P05.</b> The second row runs right to left.' : '<b>Follow P04 → P05.</b> Each row starts on the left.') + ' Change blocks to see numbering restart.'
      : isSheet
        ? (method === 'zigzag' ? '<b>Follow S08 → S09.</b> The second row turns back along the 25° grid.' : '<b>Follow S08 → S09.</b> Return to the left edge of the 25° grid for each row.')
        : '<b>12 of 36 survey points.</b> The grey line is the road. Arrows show ' + (method === 'forward' ? 'increasing' : 'decreasing') + ' chainage.';
  el('caption').innerHTML = cap;

  if (shouldAnimate && !source) animateSequence(svg);
}

function drawOrderMapInHero(orderIdx, shouldAnimate = true) {
  const [title, points, description] = orders[orderIdx];
  const W = 640, H = 322;
  // Map 352x290 order coordinates cleanly into 640x322 canvas
  const scale = 0.96;
  const ox = (W - 352 * scale) / 2;
  const oy = (H - 290 * scale) / 2;
  const mapped = points.map(([x, y]) => [+(ox + x * scale).toFixed(2), +(oy + y * scale).toFixed(2)]);

  let out = '<title>' + title + ' sequence. ' + description + '</title>' + BADGE_DEFS;
  if (orderIdx === 6) {
    const [cx, cy] = [+(ox + 176 * scale).toFixed(2), +(oy + 145 * scale).toFixed(2)];
    out += '<circle cx="' + cx + '" cy="' + cy + '" r="88" fill="none" stroke="var(--line)" stroke-dasharray="5 5" stroke-width="1.5"/>';
    out += '<path d="M' + (cx - 8) + ' ' + cy + 'h16M' + cx + ' ' + (cy - 8) + 'v16" stroke="var(--sub)" stroke-width="1.8"/>';
  }

  for (let j = 1; j < mapped.length; j++) {
    const [x, y] = mapped[j - 1], [u, v] = mapped[j];
    const dist = Math.hypot(u - x, v - y);
    const skip = (orderIdx === 4 && dist > 80);
    const angle = Math.atan2(v - y, u - x) * 180 / Math.PI;
    if (!skip) {
      out += '<line x1="' + x + '" y1="' + y + '" x2="' + u + '" y2="' + v + '" stroke="var(--path-halo)" stroke-width="5.5"/>';
      out += '<line class="seq-seg" x1="' + x + '" y1="' + y + '" x2="' + u + '" y2="' + v + '" stroke="var(--accent)" stroke-width="2.8"/>';
    } else {
      out += '<line x1="' + x + '" y1="' + y + '" x2="' + u + '" y2="' + v + '" stroke="var(--accent)" stroke-width="2.4" stroke-dasharray="6 5" opacity="0.75"/>';
    }
    out += '<path transform="translate(' + ((x + u) * 0.5) + ' ' + ((y + v) * 0.5) + ') rotate(' + angle + ')" d="M-5 -5 L6 0 L-5 5 L-2.5 0Z" fill="var(--accent)"/>';
  }

  const dims = { w: 34, h: 24, rx: 8, fontSize: 12 };
  mapped.forEach(([x, y], j) => {
    const label = String(j + 1).padStart(2, '0');
    const role = j === 0 ? 'start' : j === mapped.length - 1 ? 'end' : 'step';
    out += '<g role="button" tabindex="0" class="hit" data-step="' + j + '" aria-label="Step ' + label + ' of 16"><title>Step ' + label + '</title>';
    out += '<rect class="halo" x="' + (x - dims.w / 2 - 4) + '" y="' + (y - dims.h / 2 - 4) + '" width="' + (dims.w + 8) + '" height="' + (dims.h + 8) + '" rx="11" fill="none" stroke="none" stroke-width="2"/>';
    out += renderBadge(x, y, label, role, dims);
    out += '</g>';
  });

  const svg = el('drawing');
  svg.dataset.layer = 'order';
  svg.setAttribute('viewBox', '0 0 640 322');
  svg.innerHTML = out;

  const setOrderStep = j => {
    const label = String(j + 1).padStart(2, '0');
    const nextLabel = j < mapped.length - 1 ? String(j + 2).padStart(2, '0') : null;
    el('detail').textContent = nextLabel ? (title + ' · Step ' + label + ' → ' + nextLabel) : (title + ' · Step ' + label + ' (End)');
    all('#drawing .hit').forEach(g => {
      const active = +g.dataset.step === j;
      g.classList.toggle('mark', active);
      g.setAttribute('aria-pressed', active);
    });
  };

  all('#drawing .hit').forEach(g => {
    const j = +g.dataset.step;
    g.onclick = () => setOrderStep(j);
    g.onfocus = () => setOrderStep(j);
    g.onmouseenter = () => setOrderStep(j);
    g.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setOrderStep(j); } };
  });

  setOrderStep(0);
  el('caption').innerHTML = '<b>' + esc(title) + '.</b> ' + esc(description);
  if (shouldAnimate) animateSequence(svg);
}

function selectRow(id, scroll = false) {
  const r = entry().rows.find(x => x.id === id);
  if (!r) return;
  if (extent(r) !== group) {
    group = extent(r);
    el('choose').value = group;
    drawDatasetMap(false);
  }
  focusId = r.id;
  el('detail').textContent = 'FID ' + r.id + ' → ' + r.val + (R() ? ' · ' + r.chainage.toFixed(1) + ' m' : '');
  all('#drawing .hit').forEach(g => {
    const active = +g.dataset.id === id;
    g.classList.toggle('mark', active);
    g.setAttribute('aria-pressed', active);
  });
  all('#tbl tbody tr').forEach(tr => {
    const selected = +tr.dataset.id === id;
    tr.classList.toggle('selected', selected);
    tr.setAttribute('aria-selected', selected);
    if (scroll && selected) {
      const b = el('tbl'), box = b.getBoundingClientRect(), at = tr.getBoundingClientRect();
      if (at.top < box.top + 43 || at.bottom > box.bottom) {
        b.scrollTop += at.top - box.top - b.clientHeight * 0.45;
      }
    }
  });
}

function renderTable() {
  const rows = entry().rows;
  const fields = P() ? ['orig_fid', 'name', 'block', 'parcel_id'] : S() ? ['orig_fid', 'sheet_code', 'sheet_no'] : ['orig_fid', 'station_tag', 'chainage (m)', 'station'];
  el('numrows').textContent = rows.length + ' features';
  el('tbl').innerHTML = '<table><thead><tr>' + fields.map(f => '<th scope="col">' + f + '</th>').join('') + '</tr></thead><tbody>' + rows.map(r => {
    const cells = P() ? [r.id, r.name, r.block, r.val] : S() ? [r.id, r.sheet_code, r.val] : [r.id, r.station_tag, r.chainage.toFixed(2), r.val];
    return '<tr data-id="' + r.id + '">' + cells.map((s, i) => '<td>' + (i === 0 ? '<button type="button" aria-label="Show feature ' + r.id + ' on the map" style="padding:0;text-decoration:underline;text-underline-offset:3px">' + s + '</button>' : esc(s)) + '</td>').join('') + '</tr>';
  }).join('') + '</tbody></table>';
  el('tbl').scrollTop = 0;
  all('#tbl tbody tr').forEach(tr => tr.onclick = () => {
    selectRow(+tr.dataset.id);
    if (el('explore').getBoundingClientRect().bottom < 90) el('explore').scrollIntoView({ block: 'center' });
  });
  el('tblnote').innerHTML = 'Select a row or map feature to match its original ID to its new number. ' + (R() ? 'Chainage is rounded to two decimals here.' : 'The field <code>orig_fid</code> preserves the source ID.');
}

function renderWalkthroughDetails() {
  const e = entry();
  const zz = method === 'zigzag', asc = method === 'forward';
  const layer = code(e.layer), pack = code('sort_demo_pack.gpkg'), road = code('road_corridor');
  const titles = P()
    ? ['01 / Cadastral mapping', 'Number parcels by block', 'Start at the top left of each block. Give all eight parcels a two-digit number and keep the block name in the ID.']
    : S()
      ? ['02 / Map production', 'Number a rotated sheet grid', 'Follow the rows of the 25° grid. The first sheet is at the upper left of the grid in its own orientation.']
      : ['03 / Corridor surveys', 'Order survey points by chainage', 'Project each point onto the reference line and measure from its start. Use signed offset to break a tie.'];
  ['caseTag', 'headline', 'overview'].forEach((id, i) => el(id).textContent = titles[i]);

  const how = zz ? 'Turn on' : 'Turn off';
  const steps = ['Open ' + pack + ' and add ' + layer + (R() ? ' and ' + road : '') + '. In <b>Vector → SORT</b>, choose ' + layer + ' as the input.'];
  if (P()) {
    steps.push(
      'Select <b>Grid</b> for reading order. Use <b>Point on surface</b>, <b>Rows</b> and <b>Top-left</b>. ' + how + ' <b>Serpentine</b>.',
      'Group by ' + code('block') + '. Enable <b>Restart numbering in each group</b>. Set the order field to ' + code('parcel_id') + ' and the ID template to ' + code('{@block}-P{n:02d}') + '.'
    );
  } else if (S()) {
    steps.push(
      'Select <b>Grid</b> for reading order. Set <b>Bands</b> to <b>Rows</b>, start at <b>Top-left</b> and use a grid rotation of <b>25° counter-clockwise</b>.',
      how + ' <b>Serpentine</b>. Leave grouping off. Set the order field to ' + code('sheet_no') + ' and use ' + code('S{n:02d}') + ' as the ID template.'
    );
  } else {
    steps.push(
      'Choose <b>Advanced</b>. Set level 1 to <b>Chainage along a line</b> in <b>' + (asc ? 'ascending' : 'descending') + '</b> order. Set level 2 to <b>Offset from a line (signed)</b> in ascending order. Use ' + road + ' for both levels.',
      'Use ' + code('station') + ' for the order field. Turn on <b>Also write level-1 value to</b> and enter ' + code('chainage') + '. The sample CRS uses metres.'
    );
  }
  steps.push('Click <b>Preview on map</b>. Clear <b>Write the order to this layer</b>, choose <b>Create a new sorted layer</b> and click <b>Run</b>.');

  el('steps').innerHTML = steps.map(s => '<li><div>' + s + '</div></li>').join('');
  el('check').innerHTML = '<b>Check the result.</b> ' + (P()
    ? 'You should see 24 unique IDs. After ' + code('BLK1-P08') + ' comes ' + code('BLK2-P01') + '.'
    : S()
      ? 'You should see 48 IDs, from ' + code('S01') + ' to ' + code('S48') + '. Sheet ' + code('S09') + ' corresponds to ' + code(e.rows[8].sheet_code) + '.'
      : 'You should see 36 stations. Station 1 is ' + code(e.rows[0].station_tag) + ' at ' + e.rows[0].chainage.toFixed(2) + ' m.');

  all('[data-ex]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.ex === dataset)));
}

function renderDatasetVisual(resetControls = true, shouldAnimate = true) {
  const slide = SLIDES.find(s => s.dataset === dataset) || SLIDES[0];
  if (resetControls) {
    el('choose').innerHTML = choices().map((s, i) => '<option value="' + i + '">' + s + '</option>').join('');
    el('choose').hidden = S();
    el('choose').value = group;
    el('modes').innerHTML = slide.modes.map(([id, title]) => '<button type="button" data-m="' + id + '">' + title + '</button>').join('');
    all('[data-m]').forEach(b => b.onclick = () => {
      source = b.dataset.m === 'source';
      if (!source) method = b.dataset.m;
      renderDatasetVisual(false, true);
    });
  }
  all('[data-m]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.m === (source ? 'source' : method))));
  drawDatasetMap(shouldAnimate);
  renderTable();
  renderWalkthroughDetails();
  const list = visibleRows();
  const r = list.find(x => x.id === focusId) || list[0];
  selectRow(r.id, true);
}

function renderSlide(idx, shouldAnimate = true) {
  slideIndex = ((idx % SLIDES.length) + SLIDES.length) % SLIDES.length;
  const s = SLIDES[slideIndex];

  all('#slidePills button').forEach((b, i) => b.setAttribute('aria-selected', String(i === slideIndex)));
  const counterText = (slideIndex + 1) + ' / ' + SLIDES.length;
  el('slideCounter').textContent = counterText;
  el('slideMobileCounter').textContent = counterText;

  el('slideTag').textContent = s.tag;
  el('slideTitle').textContent = s.title;
  el('slideDesc').textContent = s.desc;
  el('slideChips').innerHTML = s.chips.map(c => '<span>' + esc(c) + '</span>').join('');
  el('slideAction').href = s.actionHref;
  el('slideAction').textContent = s.actionText;

  if (s.kind === 'dataset') {
    dataset = s.dataset;
    method = s.defaultMethod;
    source = false;
    group = 0;
    focusId = null;
    renderDatasetVisual(true, shouldAnimate);
  } else {
    el('choose').hidden = true;
    orderModeKey = s.defaultOrderKey;
    el('modes').innerHTML = s.modes.map(([k, label, oi]) => '<button type="button" data-om="' + k + '" data-oi="' + oi + '">' + label + '</button>').join('');
    const syncOrderBtns = () => {
      all('[data-om]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.om === orderModeKey)));
    };
    all('[data-om]').forEach(b => b.onclick = () => {
      orderModeKey = b.dataset.om;
      syncOrderBtns();
      drawOrderMapInHero(+b.dataset.oi, true);
    });
    syncOrderBtns();
    const initialMode = s.modes.find(m => m[0] === orderModeKey) || s.modes[0];
    drawOrderMapInHero(initialMode[2], shouldAnimate);
  }
}

// Build slide pills
el('slidePills').innerHTML = SLIDES.map((s, i) =>
  '<button type="button" role="tab" aria-selected="' + (i === 0) + '" data-slide="' + i + '">' + esc(s.tab) + '</button>'
).join('');
all('#slidePills button').forEach(b => b.onclick = () => renderSlide(+b.dataset.slide, true));

el('prevSlide').onclick = () => renderSlide(slideIndex - 1, true);
el('nextSlide').onclick = () => renderSlide(slideIndex + 1, true);
el('prevSlideMobile').onclick = () => renderSlide(slideIndex - 1, true);
el('nextSlideMobile').onclick = () => renderSlide(slideIndex + 1, true);

el('showcase').addEventListener('keydown', e => {
  if (e.target.closest('select, input, button.hit')) return;
  if (e.key === 'ArrowLeft') { e.preventDefault(); renderSlide(slideIndex - 1, true); }
  else if (e.key === 'ArrowRight') { e.preventDefault(); renderSlide(slideIndex + 1, true); }
});

let touchStartX = null;
el('showcase').addEventListener('touchstart', e => {
  if (e.touches.length === 1) touchStartX = e.touches[0].clientX;
}, { passive: true });
el('showcase').addEventListener('touchend', e => {
  if (touchStartX === null || e.changedTouches.length !== 1) return;
  const dx = e.changedTouches[0].clientX - touchStartX;
  touchStartX = null;
  if (Math.abs(dx) > 55) renderSlide(slideIndex + (dx < 0 ? 1 : -1), true);
}, { passive: true });

el('replayBtn').onclick = () => {
  const s = SLIDES[slideIndex];
  if (s.kind === 'dataset') {
    if (source) { source = false; renderDatasetVisual(false, true); }
    else drawDatasetMap(true);
  } else {
    const active = document.querySelector('[data-om="' + orderModeKey + '"]');
    drawOrderMapInHero(active ? +active.dataset.oi : s.modes[0][2], true);
  }
};

el('choose').onchange = () => {
  group = +el('choose').value;
  drawDatasetMap(true);
  selectRow(visibleRows()[0].id, true);
};

// Walkthrough dataset tabs (synced with hero slider when applicable)
all('[data-ex]').forEach(b => b.onclick = () => {
  const ex = b.dataset.ex;
  const targetSlide = SLIDES.findIndex(s => s.dataset === ex);
  if (targetSlide >= 0) renderSlide(targetSlide, false);
});

el('installApp').onclick = () => el('installer').showModal();
el('close').onclick = () => el('installer').close();

function syncTheme() {
  const root = document.documentElement;
  all('#theme button').forEach(b => {
    b.setAttribute('aria-pressed', String(root.dataset.theme === b.value));
    b.onclick = () => {
      root.dataset.theme = b.value;
      try { localStorage.setItem('sort-docs-theme', b.value); } catch {}
      syncTheme();
    };
  });
}
syncTheme();
renderSlide(0, true);

// Section 3: Compare all seven spatial orders
let activeOrderIndex = 1;
function showMethod(index, shouldAnimate = true) {
  activeOrderIndex = index;
  const [title, points, description] = orders[index];
  const svg = el('orderView');
  el('orderCaption').textContent = description;
  el('modeName').textContent = title;
  all('[data-order]').forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.order === index)));

  let html = '<title>' + title + ' sequence. ' + description + '</title>' + BADGE_DEFS;
  if (index === 6) html += '<path d="M169 145h14M176 138v14" stroke="var(--sub)" stroke-width="1.8"/>';

  for (let j = 1; j < points.length; j++) {
    const [x, y] = points[j - 1], [u, v] = points[j];
    const skip = (index === 0 && j % 4 === 0) || (index === 4 && Math.hypot(u - x, v - y) > 80);
    if (!skip) {
      html += '<path class="seq-seg" d="M' + x + ' ' + y + 'L' + u + ' ' + v + '" fill="none" stroke="var(--accent)" stroke-width="2.6"/>';
    } else {
      html += '<path d="M' + x + ' ' + y + 'L' + u + ' ' + v + '" fill="none" stroke="var(--accent)" stroke-width="2.4" stroke-dasharray="6 5" opacity="0.75"/>';
    }
    html += '<path transform="translate(' + ((x + u) * 0.5) + ' ' + ((y + v) * 0.5) + ') rotate(' + Math.atan2(v - y, u - x) * 180 / Math.PI + ')" d="M-4 -4 L5 0 L-4 4 L-2 0Z" fill="var(--accent)"/>';
  }

  const dims = { w: 28, h: 20, rx: 6, fontSize: 10.5 };
  points.forEach(([x, y], j) => {
    const role = j === 0 ? 'start' : j === points.length - 1 ? 'end' : 'step';
    html += '<g class="hit">' + renderBadge(x, y, String(j + 1).padStart(2, '0'), role, dims) + '</g>';
  });

  svg.innerHTML = html;
  if (shouldAnimate) animateSequence(svg);
}

el('methodBtns').innerHTML = orders.map(([title], i) => '<button type="button" data-order="' + i + '">' + title + '</button>').join('');
all('[data-order]').forEach(b => b.onclick = () => showMethod(+b.dataset.order, true));
el('replayOrderBtn').onclick = () => showMethod(activeOrderIndex, true);
showMethod(1, false);

// Search and bookmark the reference
const topics = all('.topic'), chapters = all('.chapter'), query = el('filter');
let beforeSearch = null;

function filterTopics() {
  const words = query.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  if (words.length && !beforeSearch) beforeSearch = topics.map(d => d.open);
  let count = 0;
  topics.forEach((item, i) => {
    const content = (item.id + ' ' + item.textContent).toLowerCase();
    item.hidden = !words.every(w => content.includes(w));
    if (!item.hidden) count++;
    if (words.length) item.open = !item.hidden;
    else if (beforeSearch) item.open = beforeSearch[i];
  });
  if (!words.length) beforeSearch = null;
  chapters.forEach(ch => {
    ch.hidden = Array.from(ch.querySelectorAll('.topic')).every(topic => topic.hidden);
    const link = document.querySelector('.contents a[href="#' + ch.id + '"]');
    if (link) link.hidden = ch.hidden;
  });
  el('matches').textContent = words.length ? (count === 0 ? 'No matching topics. Try “grid”, “raster” or “rank”.' : count + ' matching topic' + (count === 1 ? '' : 's')) : '';
}
query.addEventListener('input', filterTopics);

function visitAnchor() {
  const key = location.hash.slice(1);
  if (!key) return;
  const target = el(key);
  if (!target) return;
  if (target.matches('.chapter,.topic')) {
    if (query.value) { query.value = ''; filterTopics(); }
    if (target.matches('.topic')) target.open = true;
    const chapter = target.closest('.chapter');
    if (chapter) {
      all('.contents a').forEach(link => {
        if (link.hash === '#' + chapter.id) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      });
    }
    requestAnimationFrame(() => target.scrollIntoView({ block: 'start' }));
  }
}
window.addEventListener('hashchange', visitAnchor);

all('a[href^="#"]').forEach(a => a.addEventListener('click', () => {
  if (a.hash === location.hash) visitAnchor();
  if (el('installer').open) el('installer').close();
}));

all('[data-run]').forEach(b => b.onclick = () => {
  const [kind] = b.dataset.run.split(':');
  const targetSlide = SLIDES.findIndex(s => s.dataset === kind);
  if (targetSlide >= 0) renderSlide(targetSlide, true);
  location.hash = 'start';
  el('start').scrollIntoView();
});

if ('IntersectionObserver' in window) {
  const spy = new IntersectionObserver(items => {
    for (const item of items) if (item.isIntersecting) {
      all('.contents a').forEach(link => {
        if (link.hash === '#' + item.target.id) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      });
    }
  }, { rootMargin: '-10% 0px -72% 0px' });
  chapters.forEach(ch => spy.observe(ch));
}

let printOpen = [];
window.addEventListener('beforeprint', () => { printOpen = topics.map(d => d.open); topics.forEach(d => d.open = true); });
window.addEventListener('afterprint', () => { topics.forEach((d, i) => d.open = Boolean(printOpen[i])); });
visitAnchor();
