/* SORT Documentation JS: Theme Switcher, TOC Scrollspy, Copy Buttons, Interactive Spatial Visualizer */
(function () {
  "use strict";

  // 1. 3-State Theme Switcher (Auto / Light / Dark)
  const THEME_KEY = "sort-docs-theme";
  const themeBtns = document.querySelectorAll("[data-set-theme]");
  function applyTheme(mode) {
    const valid = ["auto", "light", "dark"].includes(mode) ? mode : "auto";
    document.documentElement.setAttribute("data-theme", valid);
    try { localStorage.setItem(THEME_KEY, valid); } catch (_) {}
    themeBtns.forEach(btn => {
      const active = btn.getAttribute("data-set-theme") === valid;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-pressed", String(active));
    });
  }
  if (themeBtns.length) {
    let saved = "auto";
    try { saved = localStorage.getItem(THEME_KEY) || "auto"; } catch (_) {}
    applyTheme(saved);
    themeBtns.forEach(btn => {
      btn.addEventListener("click", () => applyTheme(btn.getAttribute("data-set-theme")));
    });
  }

  // 2. TOC Scrollspy
  const tocLinks = Array.from(document.querySelectorAll("nav.toc a[href^='#']"));
  const sections = tocLinks
    .map(a => document.getElementById(a.getAttribute("href").slice(1)))
    .filter(Boolean);

  if (tocLinks.length && "IntersectionObserver" in window) {
    const byId = new Map(tocLinks.map(a => [a.getAttribute("href").slice(1), a]));
    const obs = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          tocLinks.forEach(a => a.classList.remove("active"));
          const link = byId.get(entry.target.id);
          if (link) link.classList.add("active");
        }
      });
    }, { rootMargin: "-12% 0px -75% 0px" });
    sections.forEach(sec => obs.observe(sec));
  }

  // 3. Copy buttons on <pre> blocks
  const copyLabel = "Copy";
  const copiedLabel = "Copied";
  document.querySelectorAll("pre").forEach(pre => {
    if (pre.parentElement && pre.parentElement.classList.contains("pre-wrap")) return;
    const wrap = document.createElement("div");
    wrap.className = "pre-wrap";
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "copy-btn";
    btn.textContent = copyLabel;
    btn.addEventListener("click", () => {
      const txt = pre.innerText;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(() => {
          btn.textContent = copiedLabel;
          setTimeout(() => { btn.textContent = copyLabel; }, 1400);
        });
      }
    });
    wrap.appendChild(btn);
  });

  // 4. Interactive Spatial-Order Visualizer (16 sample features in 4x4 layout)
  const vizRoot = document.getElementById("spatial-visualizer");
  if (vizRoot) {
    const svgEl = vizRoot.querySelector("#viz-svg");
    const titleEl = vizRoot.querySelector("#viz-mode-title");
    const descEl = vizRoot.querySelector("#viz-mode-desc");
    const buttons = vizRoot.querySelectorAll("[data-viz-mode]");

    // 4x4 grid points (col 0..3, row 0..3) with slight natural jitter
    const PTS = [];
    for (let r = 0; r < 4; r++) {
      for (let c = 0; c < 4; c++) {
        const jx = ((r * 7 + c * 3) % 5 - 2) * 3.0;
        const jy = ((r * 5 + c * 11) % 5 - 2) * 2.5;
        PTS.push({ id: r * 4 + c, r, c, x: 56 + c * 76 + jx, y: 42 + r * 54 + jy });
      }
    }

    // Rotated 25 deg CCW grid for rotated serpentine demo
    const ROT_PTS = [];
    const ang = -22 * Math.PI / 180;
    for (let r = 0; r < 4; r++) {
      for (let c = 0; c < 4; c++) {
        const gx = (c - 1.5) * 62;
        const gy = (r - 1.5) * 44;
        const rx = 170 + gx * Math.cos(ang) - gy * Math.sin(ang);
        const ry = 123 + gx * Math.sin(ang) + gy * Math.cos(ang);
        ROT_PTS.push({ id: r * 4 + c, r, c, x: rx, y: ry });
      }
    }

    // Hilbert 4x4 order (row, col from BL -> BR)
    const HILBERT_RC = [
      [3,0],[2,0],[2,1],[3,1],
      [3,2],[3,3],[2,3],[2,2],
      [1,2],[1,3],[0,3],[0,2],
      [0,1],[0,0],[1,0],[1,1]
    ];
    // Morton Z-order 4x4 (BL -> TR)
    const MORTON_RC = [
      [3,0],[3,1],[2,0],[2,1],
      [3,2],[3,3],[2,2],[2,3],
      [1,0],[1,1],[0,0],[0,1],
      [1,2],[1,3],[0,2],[0,3]
    ];

    function orderReading(serp) {
      const seq = [];
      for (let r = 0; r < 4; r++) {
        const cols = (serp && r % 2 === 1) ? [3,2,1,0] : [0,1,2,3];
        cols.forEach(c => seq.push(PTS[r * 4 + c]));
      }
      return seq;
    }

    function orderRotatedSerp() {
      const seq = [];
      for (let r = 0; r < 4; r++) {
        const cols = r % 2 === 1 ? [3,2,1,0] : [0,1,2,3];
        cols.forEach(c => seq.push(ROT_PTS[r * 4 + c]));
      }
      return seq;
    }

    function orderFromRC(pairs) {
      return pairs.map(([r, c]) => PTS[r * 4 + c]);
    }

    function orderNN() {
      const rem = PTS.slice();
      const seq = [rem.shift()]; // start TL
      while (rem.length) {
        const cur = seq[seq.length - 1];
        let bestI = 0, bestD = Infinity;
        for (let i = 0; i < rem.length; i++) {
          const d = Math.hypot(rem[i].x - cur.x, rem[i].y - cur.y);
          if (d < bestD) { bestD = d; bestI = i; }
        }
        seq.push(rem.splice(bestI, 1)[0]);
      }
      return seq;
    }

    function orderClockwise() {
      const cx = 170, cy = 123;
      return PTS.slice().sort((a, b) => {
        const aa = (Math.atan2(a.x - cx, -(a.y - cy)) * 180 / Math.PI + 360) % 360;
        const bb = (Math.atan2(b.x - cx, -(b.y - cy)) * 180 / Math.PI + 360) % 360;
        return aa - bb;
      });
    }

    const MODES = {
      reading: {
        title: "Reading order (Rows, Top-Left)",
        desc: "Clusters slightly jittered features into rows using band tolerance, then reads left → right.",
        seq: () => orderReading(false)
      },
      serpentine: {
        title: "Serpentine / Boustrophedon",
        desc: "Alternates row direction (4 → 5 → 8 → 9) so consecutive features stay adjacent.",
        seq: () => orderReading(true)
      },
      rotated: {
        title: "Rotated grid (22° CCW serpentine)",
        desc: "Rotates the band frame before clustering so skewed map sheets and flight strips number cleanly.",
        seq: () => orderRotatedSerp()
      },
      hilbert: {
        title: "Hilbert space-filling curve",
        desc: "Preserves 2D spatial locality across quadrants without long jumps; ideal for spatial indexing.",
        seq: () => orderFromRC(HILBERT_RC)
      },
      morton: {
        title: "Z-order (Morton) curve",
        desc: "Fast quadtree bit-interleaved Z-pattern across sub-quadrants.",
        seq: () => orderFromRC(MORTON_RC)
      },
      nn: {
        title: "Nearest-neighbour path (+ 2-opt)",
        desc: "Greedy Euclidean chain through unvisited features for field inspection sequences.",
        seq: () => orderNN()
      },
      angle: {
        title: "Angle around centre (Clockwise)",
        desc: "Numbers features radially around the group centre starting from North (0°).",
        seq: () => orderClockwise()
      }
    };

    function drawMode(key) {
      const m = MODES[key] || MODES.serpentine;
      const seq = m.seq();
      titleEl.textContent = m.title;
      descEl.textContent = m.desc;

      buttons.forEach(b => b.classList.toggle("active", b.getAttribute("data-viz-mode") === key));

      const d = seq.map((p, i) => (i === 0 ? "M" : "L") + p.x.toFixed(1) + " " + p.y.toFixed(1)).join(" ");
      let nodesHtml = "";
      seq.forEach((p, idx) => {
        const isFirst = idx === 0;
        const isLast = idx === seq.length - 1;
        const fill = (isFirst || isLast) ? "#fa1228" : "#1b222c";
        nodesHtml += `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="10.5" fill="${fill}" stroke="#ffffff" stroke-width="1.5"/>` +
          `<text x="${p.x.toFixed(1)}" y="${(p.y + 3.8).toFixed(1)}" text-anchor="middle" font-family="-apple-system,Segoe UI,sans-serif" font-size="10" font-weight="700" fill="#ffffff">${idx + 1}</text>`;
      });

      svgEl.innerHTML =
        `<rect x="2" y="2" width="336" height="242" rx="8" fill="#e5e9ef" stroke="#c5ced9" stroke-width="1.2"/>` +
        `<path d="${d}" fill="none" stroke="#fa1228" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" opacity="0.88"/>` +
        nodesHtml;
    }

    buttons.forEach(btn => {
      btn.addEventListener("click", () => drawMode(btn.getAttribute("data-viz-mode")));
    });
    drawMode("serpentine");
  }
})();
