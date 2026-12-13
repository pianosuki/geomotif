"use strict";

// Python owns the wire and both export formats. The stage reprojects the
// same vertices as the camera moves, without a Python call per frame.
(function (E) {
  const $ = E.$, stage = E.stageEl, canvas = $("wireframe");
  const row = $("camera-row"), readout = $("camera-readout");
  const orbit = $("orbit"), pan = $("pan"), spin = $("turntable"), view = $("drawing-view");
  const ctx = canvas.getContext("2d");
  let mesh = null, shapeKey = null, gesture = null;
  let enabled = false, rotating = false, orbiting = true;
  let tick = 0, pending = 0, start = 0, angle = 0, epoch = 0;
  const active = () => enabled && !E.animOn;
  const rect = () => canvas.getBoundingClientRect();
  const round = n => Math.round(n * 10) / 10;
  const wrap = n => round(((n + 180) % 360 + 360) % 360 - 180);

  // In the Python camera, positive yaw moves the eye toward +x and
  // positive pitch lifts it toward +y. Depth is positive toward the eye.
  function project(mesh, state) {
    const a = state.yaw * Math.PI / 180, b = state.pitch * Math.PI / 180;
    const sa = Math.sin(a), ca = Math.cos(a), sb = Math.sin(b), cb = Math.cos(b);
    const { points, screen } = mesh;
    for (let i = 0; i < points.length; i += 3) {
      const x = points[i], y = points[i + 1], z = points[i + 2];
      const front = x * sa - z * ca;
      const depth = front * cb + y * sb;
      const scale = 100 / (1 - state.perspective * depth);
      screen[i] = (x * ca + z * sa) * scale;
      screen[i + 1] = (y * cb - front * sb) * scale;
      screen[i + 2] = depth;
    }
    return screen;
  }

  function unpack(bytes) {
    // The bridge sends doubles in WebAssembly byte order. The signed
    // length before each path records whether to draw the closing edge.
    const packed = new Float64Array(new Uint8Array(bytes).buffer);
    const points = new Float64Array(packed.length);
    const edges = [];
    let count = 0, maxSquare = 0;
    for (let i = 0; i < packed.length;) {
      const length = packed[i++], first = count;
      for (let j = 0; j < Math.abs(length); j++) {
        if (j) edges.push(count - 3, count);
        const x = packed[i++], y = packed[i++], z = packed[i++];
        maxSquare = Math.max(maxSquare, x*x + y*y + z*z);
        points[count++] = x;
        points[count++] = y;
        points[count++] = z;
      }
      if (length < 0) edges.push(count - 3, first);
    }
    const radius = Math.sqrt(maxSquare);
    for (let i = 0; i < count; i++) points[i] /= radius;
    return {
      points: points.subarray(0, count), screen: new Float64Array(count),
      edges: new Uint32Array(edges),
    };
  }

  function draw() {
    if (!active() || !mesh || !E.viewBox) return;
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return;
    const ratio = Math.min(3, window.devicePixelRatio || 1);
    if (canvas.width !== Math.round(width * ratio)) canvas.width = Math.round(width * ratio);
    if (canvas.height !== Math.round(height * ratio)) canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, width, height);
    const v = E.viewBox;
    const x = (260 - v.x) * width / v.w, y = (260 - v.y) * height / v.h;
    // A sphere of radius one subtends 1/sqrt(1 - perspective²) on the
    // image plane. Leave space for the toolbar even at the widest lens.
    const k = Math.min(width, height) / v.w * 2.02 * Math.sqrt(1 - E.state.perspective ** 2);
    const points = project(mesh, E.state), edges = mesh.edges;
    const bins = Array.from({length: 16}, () => new Path2D());
    let last = -1, previous = null;
    for (let i = 0; i < edges.length; i += 2) {
      const a = edges[i], b = edges[i + 1];
      const depth = (points[a + 2] + points[b + 2]) / 2;
      const path = bins[Math.round(7.5 + 7.5 * depth)];
      if (a !== last || path !== previous) path.moveTo(x + points[a] * k, y - points[a + 1] * k);
      last = b;
      previous = path;
      path.lineTo(x + points[b] * k, y - points[b + 1] * k);
    }
    ctx.lineCap = "round";
    ctx.strokeStyle = getComputedStyle(stage).getPropertyValue("--ink").trim();
    for (let i = 0; i < bins.length; i++) {
      ctx.globalAlpha = 0.24 + 0.76 * i / 15;
      ctx.lineWidth = 0.82 + i / 22;
      ctx.stroke(bins[i]);
    }
    ctx.globalAlpha = 1;
    readout.textContent = "yaw " + round(E.state.yaw) + "°  pitch " + round(E.state.pitch) + "°";
  }

  function exportsReady(ok) {
    for (const el of [E.expSvgEl, E.expPngEl, E.expSpecEl]) el.disabled = !ok;
    E.lastMotif = ok ? E.current : null;
    E.lastParams = ok ? { ...E.state } : null;
    E.lastSvg = null;
    E.lastFrameIdx = -1;
  }

  // A different shape needs fresh vertices. An orbit or lens adjustment
  // only changes how the existing ones project.
  function refresh() {
    if (!active() || !E.pyWire) return;
    const {yaw, pitch, perspective, ...shape} = E.state;
    const key = JSON.stringify(shape);
    try {
      if (!Number.isFinite(yaw) || !Number.isFinite(pitch) || Math.abs(pitch) > 90 ||
          !Number.isFinite(perspective) || perspective < 0 || perspective > 0.8) {
        throw new Error("Check the camera angles and perspective.");
      }
      if (key !== shapeKey) {
        mesh = unpack(E.pyWire(E.current, JSON.stringify(E.state)));
        shapeKey = key;
      }
      E.placeholderEl.style.display = "none";
      exportsReady(true);
      if (!E.viewBox) {
        E.naturalVB = { x: 0, y: 0, w: 520, h: 520 };
        E.fitView();
      } else draw();
    } catch (err) {
      stop();
      mesh = shapeKey = null;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      readout.textContent = "";
      exportsReady(false);
      E.placeholderEl.classList.remove("busy");
      E.placeholderEl.classList.add("error");
      E.placeholderEl.style.display = "";
      E.phMain.textContent = String(err.message).trim().split("\n").pop();
    }
  }

  async function render() {
    const request = ++epoch;
    exportsReady(false);
    E.placeholderEl.classList.remove("error");
    E.placeholderEl.classList.add("busy");
    E.placeholderEl.style.display = "";
    E.phMain.textContent = "building 3D view…";
    try {
      await E.ensurePyodide();
      if (request === epoch && active()) refresh();
    } catch (err) {
      if (request !== epoch) return;
      E.placeholderEl.classList.remove("busy");
      E.placeholderEl.classList.add("error");
      E.phMain.textContent = "Could not load Geomotif. " + err.message;
    }
  }

  function sync() {
    for (const name of ["yaw", "pitch"]) {
      const input = E.controlsEl.querySelector('input[data-parameter="' + name + '"]');
      if (!input) continue;
      input.value = E.state[name];
      input.nextElementSibling.textContent = E.state[name];
    }
    E.paintCommand(E.byName[E.current], E.state);
    E.lastParams = { ...E.state };
    draw();
  }

  function stop() {
    cancelAnimationFrame(tick);
    rotating = false;
    spin.setAttribute("aria-pressed", "false");
    spin.textContent = "Turntable";
    gesture = null;
  }

  function freeze() {
    if (!active()) return;
    stop();
    if (pending) {
      cancelAnimationFrame(pending);
      pending = 0;
      refresh();
    }
    E.writeFragment(E.current, E.state, null, false);
  }

  function adjust() {
    stop();
    if (pending) return;
    pending = requestAnimationFrame(() => {
      pending = 0;
      refresh();
      E.writeFragment(E.current, E.state, null, false);
    });
  }

  function mode(rotate) {
    orbiting = rotate;
    orbit.setAttribute("aria-pressed", String(rotate));
    pan.setAttribute("aria-pressed", String(!rotate));
  }

  function showWire(value) {
    enabled = value;
    stage.classList.toggle("in-space", value);
    canvas.hidden = !value;
    view.textContent = value ? "View drawing" : "View in 3D";
    for (const button of [orbit, pan, spin, $("camera-reset")]) button.hidden = !value;
    E.motifSvgs().forEach(s => s.remove());
    E.viewBox = E.naturalVB = E.scale = E.dispBounds = E.pan = null;
    E.coordReadoutEl.textContent = readout.textContent = "";
    mesh = shapeKey = null;
    mode(true);
  }

  function suspend() {
    epoch++;
    stop();
    cancelAnimationFrame(pending);
    pending = 0;
    if (enabled) showWire(false);
    row.hidden = true;
  }

  function select(info) {
    suspend();
    if (info.family !== "spatial" || !ctx) return;
    row.hidden = false;
    showWire(true);
  }

  function beginOrbit(e) {
    if (!active() || !mesh || !orbiting || e.shiftKey) return false;
    if (gesture) return true;
    e.preventDefault();
    freeze();
    canvas.focus({preventScroll: true});
    stage.setPointerCapture(e.pointerId);
    gesture = { id: e.pointerId, x: e.clientX, y: e.clientY, yaw: E.state.yaw, pitch: E.state.pitch };
    return true;
  }

  stage.addEventListener("pointermove", e => {
    if (!gesture || gesture.id !== e.pointerId) return;
    const degrees = 240 / Math.max(200, canvas.clientWidth);
    E.state.yaw = wrap(gesture.yaw - (e.clientX - gesture.x) * degrees);
    E.state.pitch = round(Math.max(-90, Math.min(90, gesture.pitch + (e.clientY - gesture.y) * degrees)));
    sync();
  });
  for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) {
    stage.addEventListener(event, e => {
      if (gesture && gesture.id === e.pointerId) freeze();
    });
  }

  canvas.addEventListener("keydown", e => {
    if (!mesh || !["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    stop();
    const step = e.shiftKey ? 1 : 5;
    const dx = (e.key === "ArrowRight") - (e.key === "ArrowLeft");
    const dy = (e.key === "ArrowUp") - (e.key === "ArrowDown");
    E.state.yaw = wrap(E.state.yaw + step * dx);
    E.state.pitch = round(Math.max(-90, Math.min(90, E.state.pitch + step * dy)));
    sync();
    freeze();
  });

  function turn(t) {
    if (!rotating) return;
    E.state.yaw = wrap(angle + (t - start) * 0.024);
    sync();
    tick = requestAnimationFrame(turn);
  }

  orbit.addEventListener("click", () => { freeze(); mode(true); });
  pan.addEventListener("click", () => { freeze(); mode(false); });
  spin.addEventListener("click", () => {
    if (rotating) return freeze();
    if (!mesh) return;
    freeze();
    mode(true);
    spin.setAttribute("aria-pressed", "true");
    spin.textContent = "Pause";
    angle = E.state.yaw;
    start = performance.now();
    rotating = true;
    tick = requestAnimationFrame(turn);
  });
  $("camera-reset").addEventListener("click", () => {
    stop();
    const info = E.byName[E.current], defaults = E.initState(info);
    for (const key of ["yaw", "pitch", "perspective"]) E.state[key] = defaults[key];
    E.paintControls(info, E.state, false);
    E.paintCommand(info, E.state);
    mode(true);
    adjust();
    E.fitView();
  });
  view.addEventListener("click", () => {
    freeze();
    clearTimeout(E.renderTimer);
    showWire(!enabled);
    E.render(E.byName[E.current], E.state);
  });

  new ResizeObserver(draw).observe(canvas);
  new MutationObserver(draw).observe(document.documentElement, {attributes:true, attributeFilter:["data-theme"]});
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && rotating) freeze();
  });
  E.spatial = {active, select, suspend, render, adjust, freeze, beginOrbit, rect, draw, project, unpack};
})(window.EXPLORE);
