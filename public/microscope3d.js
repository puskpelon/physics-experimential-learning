/**
 * microscope3d.js
 * ---------------
 * Three.js 3D Cinematic Ion Microscopy Animation + Interactive 3D Simulator
 * for QUANTUM VISION - Multi-Ion Microscopy Laboratory.
 *
 * Uses the exact same particle masses, Planck's constant, and 40x40 sample
 * surface equations as physics.py and microscope.py.
 * All visualizations and telemetry are SIMULATED for educational purposes.
 */

(function () {
  "use strict";

  const PLANCK = 6.62607015e-34;
  const GRID = 40;

  const ION_COLORS = {
    "H+": 0x38bdf8,
    "He+": 0x00e5ff,
    "He2+": 0x22d3ee,
    "Li+": 0xa855f7,
    "C+": 0x818cf8,
    "Ne+": 0xf472b6,
  };

  function hasWebGL() {
    try {
      const c = document.createElement("canvas");
      return !!(window.WebGLRenderingContext && (c.getContext("webgl2") || c.getContext("webgl")));
    } catch (_e) {
      return false;
    }
  }

  function viridisRGB(t) {
    const c = Math.max(0, Math.min(1, t));
    const stops = [
      [68 / 255, 1 / 255, 84 / 255],
      [59 / 255, 82 / 255, 139 / 255],
      [33 / 255, 145 / 255, 140 / 255],
      [94 / 255, 201 / 255, 98 / 255],
      [253 / 255, 231 / 255, 37 / 255],
    ];
    const scaled = c * (stops.length - 1);
    const i = Math.min(stops.length - 2, Math.floor(scaled));
    const f = scaled - i;
    return [
      stops[i][0] + f * (stops[i + 1][0] - stops[i][0]),
      stops[i][1] + f * (stops[i + 1][1] - stops[i][1]),
      stops[i][2] + f * (stops[i + 1][2] - stops[i][2]),
    ];
  }

  // Deterministic surface generator matching microscope.py / index.html
  function computeSampleMatrix(name) {
    const Z = [];
    let zMin = Infinity;
    let zMax = -Infinity;
    for (let r = 0; r < GRID; r++) {
      const row = [];
      const y = (r / (GRID - 1)) * 10.0;
      for (let c = 0; c < GRID; c++) {
        const x = (c / (GRID - 1)) * 10.0;
        const s = Math.sin(r * 12.9898 + c * 78.233) * 43758.5453;
        const n = (s - Math.floor(s) - 0.5) * 0.08;
        let z = 0;
        if (name === "Silicon") {
          z = 1.2 + 0.45 * Math.sin(2.2 * x) * Math.cos(2.2 * y) + 0.35 * Math.floor((x + 0.3 * y) / 2.5) + n;
        } else if (name === "Metallic surface") {
          const g1 = 0.50 * Math.exp(-((x - 3.2) ** 2 + (y - 6.5) ** 2) / 4.0);
          const g2 = 0.40 * Math.exp(-((x - 7.4) ** 2 + (y - 3.0) ** 2) / 5.0);
          z = 1.0 + g1 + g2 + 0.20 * Math.sin(0.9 * x + 0.6 * y) + 0.5 * n;
        } else if (name === "Graphene-like surface") {
          const k = 2.6;
          const w1 = Math.cos(k * x);
          const w2 = Math.cos(k * (-0.5 * x + (Math.sqrt(3) / 2) * y));
          const w3 = Math.cos(k * (-0.5 * x - (Math.sqrt(3) / 2) * y));
          z = 1.5 + 0.45 * (w1 + w2 + w3) + 0.4 * n;
        } else {
          z = 0.5 + 0.25 * Math.sin(3.0 * x) * Math.sin(3.0 * y) + n;
          const centers = [[2.5, 2.5], [2.5, 7.5], [5.0, 5.0], [7.5, 2.5], [7.5, 7.5]];
          for (const [cx, cy] of centers) {
            z += 1.6 * Math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / 0.85);
          }
        }
        if (z < zMin) zMin = z;
        if (z > zMax) zMax = z;
        row.push(z);
      }
      Z.push(row);
    }
    return { Z, zMin, zMax };
  }

  function buildSurfaceGeometry(Z, zMin, zMax, revealAll) {
    const size = 6.0;
    const geom = new THREE.PlaneGeometry(size, size, GRID - 1, GRID - 1);
    geom.rotateX(-Math.PI / 2);
    const pos = geom.attributes.position;
    const colors = new Float32Array(pos.count * 3);
    const span = zMax - zMin || 1;

    for (let r = 0; r < GRID; r++) {
      for (let c = 0; c < GRID; c++) {
        const idx = r * GRID + c;
        const val = Z[r][c];
        const norm = (val - zMin) / span;
        pos.setY(idx, norm * 1.35);
        if (revealAll) {
          const [cr, cg, cb] = viridisRGB(norm);
          colors[idx * 3] = cr;
          colors[idx * 3 + 1] = cg;
          colors[idx * 3 + 2] = cb;
        } else {
          colors[idx * 3] = 0.08;
          colors[idx * 3 + 1] = 0.13;
          colors[idx * 3 + 2] = 0.24;
        }
      }
    }
    geom.setAttribute("color", new THREE.BufferAttribute(colors, 3));
    geom.computeVertexNormals();
    return geom;
  }

  function buildMicroscopeColumn(THREE, beamColor) {
    const group = new THREE.Group();
    const bodyMat = new THREE.MeshStandardMaterial({
      color: 0x16243d,
      metalness: 0.72,
      roughness: 0.3,
    });
    const ringMat = new THREE.MeshStandardMaterial({
      color: 0x1e3a5f,
      emissive: 0x072642,
      metalness: 0.8,
      roughness: 0.2,
    });
    const glowMat = new THREE.MeshBasicMaterial({
      color: beamColor,
      transparent: true,
      opacity: 0.85,
    });

    // Upper ion source housing
    const sourceHousing = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.8, 1.1, 24), bodyMat);
    sourceHousing.position.y = 5.4;
    group.add(sourceHousing);

    // Glowing ion emitter tip
    const emitter = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.55, 20), glowMat);
    emitter.rotation.x = Math.PI;
    emitter.position.y = 4.65;
    group.add(emitter);

    // Extractor, condenser, and objective lens rings
    const ringHeights = [4.2, 3.2, 2.2];
    const ringRadii = [0.55, 0.7, 0.48];
    ringHeights.forEach((y, i) => {
      const torus = new THREE.Mesh(new THREE.TorusGeometry(ringRadii[i], 0.09, 14, 32), ringMat);
      torus.rotation.x = Math.PI / 2;
      torus.position.y = y;
      group.add(torus);
    });

    // Outer column struts
    for (let a = 0; a < 3; a++) {
      const angle = (a * Math.PI * 2) / 3;
      const strut = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 3.2, 10), bodyMat);
      strut.position.set(Math.cos(angle) * 0.78, 3.6, Math.sin(angle) * 0.78);
      group.add(strut);
    }

    return { group, glowMat };
  }

  function renderFallback2D(containerId, title) {
    const el = document.getElementById(containerId);
    if (!el) return;
    el.innerHTML =
      `<div style="padding:24px;text-align:center;color:#94a3b8;">` +
      `<p style="color:#00e5ff;font-weight:700;margin-bottom:8px;">${title} — WebGL Fallback</p>` +
      `<p style="font-size:0.85rem;">WebGL is unavailable on this device/browser. All physics calculations, 2D heatmaps, and CSV exports remain available in Tabs 1–3.</p>` +
      `</div>`;
  }

  // Smooth spherical orbit + zoom controls without external dependencies
  function attachOrbitControls(domEl, camState) {
    let dragging = false;
    let lastX = 0;
    let lastY = 0;

    domEl.addEventListener("mousedown", (e) => {
      dragging = true;
      lastX = e.clientX;
      lastY = e.clientY;
    });
    window.addEventListener("mouseup", () => {
      dragging = false;
    });
    window.addEventListener("mousemove", (e) => {
      if (!dragging) return;
      camState.theta -= (e.clientX - lastX) * 0.008;
      camState.phi = Math.max(0.22, Math.min(1.42, camState.phi - (e.clientY - lastY) * 0.008));
      lastX = e.clientX;
      lastY = e.clientY;
    });
    domEl.addEventListener("wheel", (e) => {
      e.preventDefault();
      camState.radius = Math.max(4.5, Math.min(16.0, camState.radius + e.deltaY * 0.008));
    }, { passive: false });

    // Touch rotation
    domEl.addEventListener("touchstart", (e) => {
      if (e.touches.length === 1) {
        dragging = true;
        lastX = e.touches[0].clientX;
        lastY = e.touches[0].clientY;
      }
    }, { passive: true });
    domEl.addEventListener("touchend", () => { dragging = false; });
    domEl.addEventListener("touchmove", (e) => {
      if (!dragging || e.touches.length !== 1) return;
      camState.theta -= (e.touches[0].clientX - lastX) * 0.008;
      camState.phi = Math.max(0.22, Math.min(1.42, camState.phi - (e.touches[0].clientY - lastY) * 0.008));
      lastX = e.touches[0].clientX;
      lastY = e.touches[0].clientY;
    }, { passive: true });
  }

  // -------------------------------------------------------------------------
  // Public Controller initialized from index.html
  // -------------------------------------------------------------------------
  window.Quantum3D = {
    active: false,
    initialized: false,

    init(sharedState, particlesMap, samplesList) {
      if (this.initialized) return;
      this.initialized = true;

      if (!hasWebGL() || typeof THREE === "undefined") {
        renderFallback2D("cine-canvas-wrap", "Cinematic 3D Ion Microscope");
        renderFallback2D("sim3d-canvas-wrap", "Interactive 3D Simulator");
        return;
      }

      this._initCinematic(sharedState, particlesMap);
      this._initSimulator(sharedState, particlesMap, samplesList);
    },

    setActive(flag) {
      this.active = flag;
      if (flag && this._resizeAll) {
        this._resizeAll();
      }
    },

    _initCinematic(sharedState, particlesMap) {
      const wrap = document.getElementById("cine-canvas-wrap");
      const hud = document.getElementById("cine-hud");
      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x050a14);
      scene.fog = new THREE.FogExp2(0x050a14, 0.035);

      const camera = new THREE.PerspectiveCamera(45, wrap.clientWidth / 400, 0.1, 60);
      const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(wrap.clientWidth || 800, 400);
      wrap.appendChild(renderer.domElement);

      // Lighting
      scene.add(new THREE.AmbientLight(0x64748b, 0.9));
      const keyLight = new THREE.DirectionalLight(0x38bdf8, 1.35);
      keyLight.position.set(6, 10, 6);
      scene.add(keyLight);
      const rimLight = new THREE.PointLight(0xa855f7, 1.2, 18);
      rimLight.position.set(-5, 4, -4);
      scene.add(rimLight);

      // Microscope column
      const { group: colGroup, glowMat: colGlow } = buildMicroscopeColumn(THREE, 0x00e5ff);
      scene.add(colGroup);

      // Sample stage & 3D surface
      const stage = new THREE.Mesh(
        new THREE.BoxGeometry(6.6, 0.35, 6.6),
        new THREE.MeshStandardMaterial({ color: 0x0f1a2e, metalness: 0.6, roughness: 0.4 })
      );
      stage.position.y = -0.2;
      scene.add(stage);

      const sampleData = computeSampleMatrix(sharedState.sample);
      const surfGeom = buildSurfaceGeometry(sampleData.Z, sampleData.zMin, sampleData.zMax, true);
      const surfMat = new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.42,
        metalness: 0.18,
        side: THREE.DoubleSide,
      });
      const surfMesh = new THREE.Mesh(surfGeom, surfMat);
      scene.add(surfMesh);

      // Dynamic beam line from emitter tip (0, 4.65, 0) to scanning impact point
      const beamLineGeom = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(0, 4.65, 0),
        new THREE.Vector3(0, 0.5, 0),
      ]);
      const beamLineMat = new THREE.LineBasicMaterial({ color: 0x00e5ff, transparent: true, opacity: 0.75 });
      const beamLine = new THREE.Line(beamLineGeom, beamLineMat);
      scene.add(beamLine);

      // Impact glow sphere
      const impactDot = new THREE.Mesh(
        new THREE.SphereGeometry(0.14, 16, 16),
        new THREE.MeshBasicMaterial({ color: 0x00e5ff })
      );
      scene.add(impactDot);

      // Ion stream particles (32 reusable spheres)
      const ionCount = 32;
      const ionGeom = new THREE.SphereGeometry(0.06, 10, 10);
      const ionMat = new THREE.MeshBasicMaterial({ color: 0x00e5ff });
      const ions = [];
      for (let i = 0; i < ionCount; i++) {
        const m = new THREE.Mesh(ionGeom, ionMat);
        m.userData.t = i / ionCount;
        scene.add(m);
        ions.push(m);
      }

      // Secondary signal particles rising from impact
      const splashCount = 12;
      const splashMat = new THREE.MeshBasicMaterial({ color: 0xa855f7, transparent: true, opacity: 0.75 });
      const splashes = [];
      for (let i = 0; i < splashCount; i++) {
        const s = new THREE.Mesh(new THREE.SphereGeometry(0.04, 8, 8), splashMat);
        s.userData.phase = i / splashCount;
        scene.add(s);
        splashes.push(s);
      }

      const cine = {
        playing: true,
        slowMo: false,
        time: 0,
        camPreset: "orbit",
        lastSample: sharedState.sample,
      };

      // Controls
      document.getElementById("cine-play").onclick = () => { cine.playing = true; };
      document.getElementById("cine-pause").onclick = () => { cine.playing = false; };
      document.getElementById("cine-replay").onclick = () => { cine.time = 0; cine.playing = true; };
      document.getElementById("cine-slow").onclick = (e) => {
        cine.slowMo = !cine.slowMo;
        e.target.textContent = cine.slowMo ? "SLOW-MO: ON (0.25x)" : "SLOW-MO: OFF (1.0x)";
      };
      document.getElementById("cine-cam").onchange = (e) => { cine.camPreset = e.target.value; };
      document.getElementById("cine-full").onclick = () => {
        if (wrap.requestFullscreen) wrap.requestFullscreen();
      };

      const resizeCine = () => {
        const w = wrap.clientWidth || 800;
        const h = document.fullscreenElement === wrap ? window.innerHeight : 400;
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h);
      };
      window.addEventListener("resize", resizeCine);

      let prevTs = performance.now();
      const animateCine = (ts) => {
        requestAnimationFrame(animateCine);
        const dt = Math.min(0.05, (ts - prevTs) / 1000);
        prevTs = ts;
        if (!this.active) return;

        // Sync sample if changed in Tab 1
        if (cine.lastSample !== sharedState.sample) {
          cine.lastSample = sharedState.sample;
          const d = computeSampleMatrix(sharedState.sample);
          surfMesh.geometry.dispose();
          surfMesh.geometry = buildSurfaceGeometry(d.Z, d.zMin, d.zMax, true);
        }

        const speedMult = cine.slowMo ? 0.25 : 1.0;
        if (cine.playing) {
          cine.time += dt * speedMult;
        }

        // Raster path across the 6x6 surface
        const scanT = (cine.time * 0.35) % 1;
        const row = Math.floor(scanT * 10) / 10;
        const col = (scanT * 10) % 1;
        const tx = (col - 0.5) * 5.2;
        const tz = (row - 0.5) * 5.2;
        const ty = 0.65 + 0.25 * Math.sin(tx * 1.5) * Math.cos(tz * 1.5);

        // Update ion beam color from current particle
        const hex = ION_COLORS[sharedState.particle] || 0x00e5ff;
        ionMat.color.setHex(hex);
        beamLineMat.color.setHex(hex);
        colGlow.color.setHex(hex);
        impactDot.material.color.setHex(hex);
        impactDot.position.set(tx, ty, tz);

        // Update beam line
        const linePos = beamLine.geometry.attributes.position;
        linePos.setXYZ(1, tx, ty, tz);
        linePos.needsUpdate = true;

        // Move ions from (0, 4.65, 0) -> (tx, ty, tz)
        for (let i = 0; i < ionCount; i++) {
          if (cine.playing) {
            ions[i].userData.t = (ions[i].userData.t + dt * 0.9 * speedMult) % 1;
          }
          const t = ions[i].userData.t;
          // Slight focusing funnel through lenses before converging on target
          const spread = (1 - t) * 0.08 * Math.sin(i * 1.7 + cine.time * 4);
          ions[i].position.set(
            tx * t + spread,
            4.65 + (ty - 4.65) * t,
            tz * t + spread * 0.7
          );
        }

        // Rising secondary signal particles
        for (let i = 0; i < splashCount; i++) {
          if (cine.playing) {
            splashes[i].userData.phase = (splashes[i].userData.phase + dt * 1.1 * speedMult) % 1;
          }
          const p = splashes[i].userData.phase;
          const ang = (i / splashCount) * Math.PI * 2;
          splashes[i].position.set(
            tx + Math.cos(ang) * p * 0.85,
            ty + p * 1.1,
            tz + Math.sin(ang) * p * 0.85
          );
        }

        // Camera presets
        if (cine.camPreset === "orbit") {
          const ang = cine.time * 0.25;
          camera.position.set(Math.cos(ang) * 9.5, 5.2, Math.sin(ang) * 9.5);
          camera.lookAt(0, 2.0, 0);
        } else if (cine.camPreset === "source") {
          camera.position.set(3.2, 5.6, 3.2);
          camera.lookAt(0, 4.5, 0);
        } else if (cine.camPreset === "focus") {
          camera.position.set(4.5, 2.6, 4.5);
          camera.lookAt(0, 2.1, 0);
        } else {
          camera.position.set(3.6, 2.1, 3.6);
          camera.lookAt(tx * 0.5, 0.5, tz * 0.5);
        }

        // Update HUD
        const info = particlesMap[sharedState.particle];
        const p = info.mass * sharedState.velocity;
        const lam = PLANCK / p;
        const stageLabel = scanT < 0.25 ? "1. Ion Source Emission" :
                           scanT < 0.50 ? "2. Electrostatic Focusing" :
                           scanT < 0.85 ? "3. Raster Surface Scan" : "4. Surface Reconstruction";
        hud.textContent =
          `[SIMULATED CINEMATIC] ${stageLabel} | Ion: ${sharedState.particle} | ` +
          `v = ${sharedState.velocity.toExponential(2)} m/s | λ = ${lam.toExponential(2)} m | ` +
          `Sample: ${sharedState.sample}`;

        renderer.render(scene, camera);
      };

      this._resizeCine = resizeCine;
      requestAnimationFrame(animateCine);
    },

    _initSimulator(sharedState, particlesMap, samplesList) {
      const wrap = document.getElementById("sim3d-canvas-wrap");
      const telemEl = document.getElementById("sim3d-telemetry");
      const progEl = document.getElementById("sim3d-prog");

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x050a14);

      const camera = new THREE.PerspectiveCamera(45, wrap.clientWidth / 420, 0.1, 60);
      const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(wrap.clientWidth || 640, 420);
      wrap.appendChild(renderer.domElement);

      scene.add(new THREE.AmbientLight(0x94a3b8, 0.85));
      const dirLight = new THREE.DirectionalLight(0xe2e8f0, 1.15);
      dirLight.position.set(5, 9, 6);
      scene.add(dirLight);

      const camState = { theta: 0.78, phi: 0.75, radius: 9.2 };
      attachOrbitControls(renderer.domElement, camState);

      // Simulator state
      const sim = {
        particle: sharedState.particle,
        sample: sharedState.sample,
        velocity: sharedState.velocity,
        scanSpeed: sharedState.scanSpeed,
        scanning: false,
        paused: false,
        complete: false,
        step: 0,
        lastRow: 0,
        lastCol: 0,
        data: computeSampleMatrix(sharedState.sample),
      };

      // Wireframe base + progressive colored surface
      const surfGeom = buildSurfaceGeometry(sim.data.Z, sim.data.zMin, sim.data.zMax, false);
      const surfMat = new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.45,
        metalness: 0.15,
        side: THREE.DoubleSide,
      });
      const surfMesh = new THREE.Mesh(surfGeom, surfMat);
      scene.add(surfMesh);

      const gridHelper = new THREE.GridHelper(6.4, 16, 0x1e3a5f, 0x0f1a2e);
      gridHelper.position.y = -0.02;
      scene.add(gridHelper);

      // Beam trajectory line & moving ion particles
      const trajGeom = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(0, 4.2, 0),
        new THREE.Vector3(-3, 0.5, -3),
      ]);
      const trajMat = new THREE.LineBasicMaterial({ color: 0x00e5ff, transparent: true, opacity: 0.8 });
      const trajLine = new THREE.Line(trajGeom, trajMat);
      scene.add(trajLine);

      const marker = new THREE.Mesh(
        new THREE.SphereGeometry(0.13, 14, 14),
        new THREE.MeshBasicMaterial({ color: 0x00e5ff })
      );
      scene.add(marker);

      const trajIons = [];
      const tIonMat = new THREE.MeshBasicMaterial({ color: 0x00e5ff });
      const tIonGeom = new THREE.SphereGeometry(0.055, 8, 8);
      for (let i = 0; i < 14; i++) {
        const m = new THREE.Mesh(tIonGeom, tIonMat);
        m.userData.t = i / 14;
        scene.add(m);
        trajIons.push(m);
      }

      // Populate Simulator Controls
      const ionSel = document.getElementById("sim3d-ion");
      Object.keys(particlesMap).forEach((k) => {
        ionSel.innerHTML += `<option value="${k}" ${k === sim.particle ? "selected" : ""}>${particlesMap[k].name}</option>`;
      });
      const smpSel = document.getElementById("sim3d-sample");
      samplesList.forEach((s) => {
        smpSel.innerHTML += `<option value="${s}" ${s === sim.sample ? "selected" : ""}>${s}</option>`;
      });

      const velSlider = document.getElementById("sim3d-vel");
      const velLabel = document.getElementById("sim3d-vel-val");
      const spdSlider = document.getElementById("sim3d-spd");
      const spdLabel = document.getElementById("sim3d-spd-val");
      velSlider.value = sim.velocity;
      velLabel.textContent = sim.velocity.toExponential(2);
      spdSlider.value = sim.scanSpeed;
      spdLabel.textContent = sim.scanSpeed;

      const updateSimTelemetry = () => {
        const info = particlesMap[sim.particle];
        const p = info.mass * sim.velocity;
        const lam = PLANCK / p;
        const pct = (sim.step / (GRID * GRID)) * 100;
        const hVal = sim.data.Z[sim.lastRow][sim.lastCol];
        telemEl.textContent =
          `[SIMULATED 3D TELEMETRY]\n` +
          `Ion Species  : ${info.name} (${info.charge})\n` +
          `Mass (m)     : ${info.mass.toExponential(4)} kg\n` +
          `Velocity (v) : ${sim.velocity.toExponential(4)} m/s\n` +
          `Momentum (p) : ${p.toExponential(4)} kg·m/s\n` +
          `Wavelength λ : ${lam.toExponential(4)} m\n` +
          `Material     : ${sim.sample}\n` +
          `Surface H(z) : ${hVal.toFixed(3)} nm at (r=${sim.lastRow}, c=${sim.lastCol})\n` +
          `Scan Progress: ${pct.toFixed(1)}%`;
        progEl.textContent = sim.complete ? "100.0% | 3D RECONSTRUCTION COMPLETE [SIMULATED]" :
                             sim.paused ? `${pct.toFixed(1)}% | PAUSED` :
                             sim.scanning ? `${pct.toFixed(1)}% | SCANNING (${sim.particle})` : "0.0% | READY";
      };

      const resetSim = () => {
        sim.scanning = false;
        sim.paused = false;
        sim.complete = false;
        sim.step = 0;
        sim.lastRow = 0;
        sim.lastCol = 0;
        sim.data = computeSampleMatrix(sim.sample);
        surfMesh.geometry.dispose();
        surfMesh.geometry = buildSurfaceGeometry(sim.data.Z, sim.data.zMin, sim.data.zMax, false);
        updateSimTelemetry();
      };

      ionSel.onchange = (e) => { sim.particle = e.target.value; updateSimTelemetry(); };
      smpSel.onchange = (e) => { sim.sample = e.target.value; resetSim(); };
      velSlider.oninput = (e) => {
        sim.velocity = Number(e.target.value);
        velLabel.textContent = sim.velocity.toExponential(2);
        updateSimTelemetry();
      };
      spdSlider.oninput = (e) => {
        sim.scanSpeed = Number(e.target.value);
        spdLabel.textContent = sim.scanSpeed;
      };

      document.getElementById("sim3d-start").onclick = () => {
        if (sim.complete) resetSim();
        sim.scanning = true;
        sim.paused = false;
        updateSimTelemetry();
      };
      document.getElementById("sim3d-pause").onclick = () => {
        if (sim.scanning) { sim.paused = true; updateSimTelemetry(); }
      };
      document.getElementById("sim3d-resume").onclick = () => {
        if (sim.paused && !sim.complete) { sim.paused = false; updateSimTelemetry(); }
      };
      document.getElementById("sim3d-reset").onclick = resetSim;
      document.getElementById("sim3d-cam-reset").onclick = () => {
        camState.theta = 0.78;
        camState.phi = 0.75;
        camState.radius = 9.2;
      };

      const resizeSim = () => {
        const w = wrap.clientWidth || 640;
        camera.aspect = w / 420;
        camera.updateProjectionMatrix();
        renderer.setSize(w, 420);
      };
      window.addEventListener("resize", resizeSim);

      this._resizeAll = () => {
        if (this._resizeCine) this._resizeCine();
        resizeSim();
      };

      updateSimTelemetry();

      let prevTs = performance.now();
      const animateSim = (ts) => {
        requestAnimationFrame(animateSim);
        const dt = Math.min(0.05, (ts - prevTs) / 1000);
        prevTs = ts;
        if (!this.active) return;

        // Progressive raster reveal on the 3D surface vertex color buffer
        if (sim.scanning && !sim.paused && !sim.complete) {
          const total = GRID * GRID;
          const end = Math.min(sim.step + sim.scanSpeed, total);
          const colorAttr = surfMesh.geometry.attributes.color;
          const span = sim.data.zMax - sim.data.zMin || 1;

          for (let i = sim.step; i < end; i++) {
            const r = Math.floor(i / GRID);
            const c = i % GRID;
            const norm = (sim.data.Z[r][c] - sim.data.zMin) / span;
            const [cr, cg, cb] = viridisRGB(norm);
            colorAttr.setXYZ(i, cr, cg, cb);
            sim.lastRow = r;
            sim.lastCol = c;
          }
          colorAttr.needsUpdate = true;
          sim.step = end;
          if (sim.step >= total) {
            sim.scanning = false;
            sim.complete = true;
          }
          updateSimTelemetry();
        }

        // Position beam target at current (lastRow, lastCol)
        const span = sim.data.zMax - sim.data.zMin || 1;
        const normH = (sim.data.Z[sim.lastRow][sim.lastCol] - sim.data.zMin) / span;
        const tx = ((sim.lastCol / (GRID - 1)) - 0.5) * 6.0;
        const tz = ((sim.lastRow / (GRID - 1)) - 0.5) * 6.0;
        const ty = normH * 1.35;

        const hex = ION_COLORS[sim.particle] || 0x00e5ff;
        trajMat.color.setHex(hex);
        tIonMat.color.setHex(hex);
        marker.material.color.setHex(hex);
        marker.position.set(tx, ty + 0.05, tz);

        const posAttr = trajLine.geometry.attributes.position;
        posAttr.setXYZ(1, tx, ty, tz);
        posAttr.needsUpdate = true;

        // Ion speed scales smoothly with log(velocity)
        const vFactor = 0.5 + 0.35 * (Math.log10(sim.velocity) - 4);
        for (let i = 0; i < trajIons.length; i++) {
          trajIons[i].userData.t = (trajIons[i].userData.t + dt * vFactor) % 1;
          const t = trajIons[i].userData.t;
          trajIons[i].position.set(
            tx * t,
            4.2 + (ty - 4.2) * t,
            tz * t
          );
        }

        // Camera spherical coordinates
        camera.position.set(
          camState.radius * Math.sin(camState.phi) * Math.cos(camState.theta),
          camState.radius * Math.cos(camState.phi),
          camState.radius * Math.sin(camState.phi) * Math.sin(camState.theta)
        );
        camera.lookAt(0, 0.7, 0);

        renderer.render(scene, camera);
      };

      requestAnimationFrame(animateSim);
    },
  };
})();
