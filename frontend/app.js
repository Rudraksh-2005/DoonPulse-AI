const API = "";

let NODE_POS = {};
let leafletMap = null;
let mapLayerGroup = null;

let activeScenario = {
  close_edges: [],
  demand_multiplier: 1.0,
  reroute_multiplier: [],
};

const PRESETS = {
  normal: {
    label: "Normal Day",
    close_edges: [],
    demand_multiplier: 1.0,
    reroute_multiplier: [],
    advice: "All major Dehradun corridors are flowing smoothly. Ideal time to travel.",
  },
  tourist: {
    label: "Tourist Rush (+35%)",
    close_edges: [],
    demand_multiplier: 1.35,
    reroute_multiplier: [],
    advice: "Mussoorie & Char Dham tourist influx increases load on Clock Tower and Rajpur Road. Consider using Sahastradhara bypass.",
  },
  landslide: {
    label: "UPES Landslide",
    close_edges: [["Ballupur_Chowk", "UPES_Bidholi"]],
    demand_multiplier: 1.15,
    reroute_multiplier: [[["Prem_Nagar", "UPES_Bidholi"], 1.5]],
    advice: "Direct Ballupur–Bidholi hill corridor is blocked. Traffic is automatically rerouted via Prem Nagar.",
  },
  rajpur: {
    label: "Rajpur Rd Closed",
    close_edges: [["Rajpur_Road_S", "Rajpur_Road_N"]],
    demand_multiplier: 1.1,
    reroute_multiplier: [[["Ballupur_Chowk", "Sahastradhara_Rd"], 1.4], [["Rajpur_Road_N", "Sahastradhara_Rd"], 1.4]],
    advice: "Rajpur Road closed for civil work. Parallel load shifts to Sahastradhara Road.",
  },
};

/* ---------------- Map Initialization ---------------- */
function initLeaflet() {
  leafletMap = L.map('leafletMap', { zoomControl: false }).setView([30.335, 78.035], 12);
  L.control.zoom({ position: 'topright' }).addTo(leafletMap);

  const esriDark = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
    maxZoom: 16,
    attribution: 'Tiles &copy; Esri',
  });

  const osmStandard = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap',
  });

  esriDark.addTo(leafletMap);

  L.control.layers({
    "🌙 Dark Map": esriDark,
    "☀️ Street Map": osmStandard,
  }, null, { position: 'topright' }).addTo(leafletMap);

  mapLayerGroup = L.layerGroup().addTo(leafletMap);
}

function fmtName(n) { return (n || '').replace(/_/g, ' '); }

function congestionColor(ratio) {
  if (ratio === null) return '#64748b';
  if (ratio < 1.15) return '#22c55e';
  if (ratio < 1.45) return '#f59e0b';
  return '#ef4444';
}

/* ---------------- Map Rendering ---------------- */
function renderMap(edges, highlightPath, autoFit = false) {
  mapLayerGroup.clearLayers();
  const pathSet = new Set();
  const highlightedLatLngs = [];

  if (highlightPath) {
    for (let i = 0; i < highlightPath.length - 1; i++) {
      pathSet.add(highlightPath[i] + '|' + highlightPath[i + 1]);
      pathSet.add(highlightPath[i + 1] + '|' + highlightPath[i]);
    }
  }

  const currentOrigin = document.getElementById('originSelect')?.value;
  const currentDest = document.getElementById('destSelect')?.value;

  // 1. Background corridors
  edges.forEach(e => {
    const a = NODE_POS[e.u], b = NODE_POS[e.v];
    if (!a || !b) return;

    const latLngs = (e.geometry && e.geometry.length > 0) ? e.geometry : [[a.lat, a.lon], [b.lat, b.lon]];
    const isHighlighted = pathSet.has(e.u + '|' + e.v);

    if (isHighlighted) {
      latLngs.forEach(pt => highlightedLatLngs.push(pt));
      return;
    }

    const ratio = (e.closed || e.travel_time_min === null) ? null : (e.travel_time_min / e.free_flow_time_min);
    const color = e.closed ? '#64748b' : congestionColor(ratio);
    const isGali = (e.road_type === 'gali');

    const line = L.polyline(latLngs, {
      color: color,
      weight: e.closed ? 4 : (isGali ? 2.5 : 4.5),
      opacity: e.closed ? 0.9 : (isGali ? 0.55 : 0.72),
      dashArray: e.closed ? '6, 8' : (isGali ? '3, 5' : null),
      lineCap: 'round',
      lineJoin: 'round',
    }).addTo(mapLayerGroup);

    bindEdgePopup(line, e);
  });

  // 2. Highlighted Route with animated flow
  edges.forEach(e => {
    const a = NODE_POS[e.u], b = NODE_POS[e.v];
    if (!a || !b || !pathSet.has(e.u + '|' + e.v)) return;

    const latLngs = (e.geometry && e.geometry.length > 0) ? e.geometry : [[a.lat, a.lon], [b.lat, b.lon]];

    if (e.closed) {
      L.polyline(latLngs, {
        color: '#ef4444',
        weight: 6,
        opacity: 0.95,
        dashArray: '8, 8',
      }).addTo(mapLayerGroup);
      return;
    }

    // Soft outer glow
    L.polyline(latLngs, {
      color: '#38bdf8',
      weight: 11,
      opacity: 0.3,
      lineCap: 'round',
      lineJoin: 'round',
    }).addTo(mapLayerGroup);

    // Solid blue base
    const baseRoute = L.polyline(latLngs, {
      color: '#2563eb',
      weight: 5.5,
      opacity: 0.95,
      lineCap: 'round',
      lineJoin: 'round',
    }).addTo(mapLayerGroup);

    // Animated flowing pulse
    L.polyline(latLngs, {
      color: '#7dd3fc',
      weight: 3,
      opacity: 0.95,
      className: 'animated-route-flow',
      interactive: false,
    }).addTo(mapLayerGroup);

    bindEdgePopup(baseRoute, e);
  });

  // 3. Clean Junction Nodes (only Start & Dest have permanent labels)
  Object.entries(NODE_POS).forEach(([name, p]) => {
    const isOrigin = (name === currentOrigin);
    const isDest = (name === currentDest);

    const marker = L.circleMarker([p.lat, p.lon], {
      radius: (isOrigin || isDest) ? 9 : 5,
      color: isOrigin ? '#22c55e' : (isDest ? '#ef4444' : '#38bdf8'),
      weight: (isOrigin || isDest) ? 3 : 1.5,
      fillColor: isOrigin ? '#22c55e' : (isDest ? '#ef4444' : '#0f172a'),
      fillOpacity: 1,
    }).addTo(mapLayerGroup);

    const label = isOrigin ? `🟢 ${fmtName(name)}` : (isDest ? `🏁 ${fmtName(name)}` : fmtName(name));
    marker.bindTooltip(label, {
      permanent: (isOrigin || isDest),
      direction: 'right',
      offset: [8, 0],
      className: (isOrigin || isDest) ? 'node-label active-node-label' : 'node-label',
    });

    marker.bindPopup(`
      <div style="font-size:12px; line-height:1.5;">
        <b>📍 ${fmtName(name)}</b><br>
        <div style="margin-top:8px; display:flex; gap:6px;">
          <button style="background:#22c55e; color:#090d16; border:none; padding:5px 9px; border-radius:6px; font-weight:700; cursor:pointer;" onclick="setAsOrigin('${name}')">Set Start</button>
          <button style="background:#ef4444; color:#fff; border:none; padding:5px 9px; border-radius:6px; font-weight:700; cursor:pointer;" onclick="setAsDestination('${name}')">Set End</button>
        </div>
      </div>
    `);
  });

  if (autoFit && highlightedLatLngs.length > 0) {
    try {
      leafletMap.fitBounds(L.latLngBounds(highlightedLatLngs), {
        paddingTopLeft: [420, 60],
        paddingBottomRight: [40, 60],
        maxZoom: 14,
      });
    } catch (err) {}
  }
}

function bindEdgePopup(line, e) {
  const label = `${fmtName(e.u)} ↔ ${fmtName(e.v)}`;
  const roadBadge = e.road_type === 'gali'
    ? '<span style="color:#38bdf8; font-size:10.5px;">🏘️ Inner Gali / Shortcut</span><br>'
    : '<span style="color:#94a3b8; font-size:10.5px;">🛣️ Main Arterial Road</span><br>';
  const timeText = e.closed
    ? '<span style="color:#ef4444; font-weight:700;">BLOCKED</span>'
    : (e.travel_time_min != null ? `<b>${e.travel_time_min.toFixed(1)} min</b>` : '—');
  const btnText = e.closed ? '✅ Reopen Road' : '🚫 Simulate Roadblock';
  const btnBg = e.closed ? '#22c55e' : '#ef4444';

  line.bindPopup(`
    <div style="font-size:12px; line-height:1.5;">
      ${roadBadge}
      <b>${label}</b><br>
      Est. Time: ${timeText}<br>
      <button onclick="toggleEdgeBlock('${e.u}', '${e.v}')"
        style="margin-top:8px; width:100%; background:${btnBg}; color:#fff; border:none; padding:6px 10px; border-radius:6px; font-weight:700; cursor:pointer;">
        ${btnText}
      </button>
    </div>
  `);
}

/* ---------------- Interactive Actions ---------------- */
window.setAsOrigin = function (name) {
  document.getElementById('originSelect').value = name;
  leafletMap.closePopup();
  runCurrentSimulation(true);
};

window.setAsDestination = function (name) {
  document.getElementById('destSelect').value = name;
  leafletMap.closePopup();
  runCurrentSimulation(true);
};

window.toggleEdgeBlock = function (u, v) {
  leafletMap.closePopup();
  const existsIdx = activeScenario.close_edges.findIndex(
    pair => (pair[0] === u && pair[1] === v) || (pair[0] === v && pair[1] === u)
  );
  if (existsIdx >= 0) {
    activeScenario.close_edges.splice(existsIdx, 1);
  } else {
    activeScenario.close_edges.push([u, v]);
  }
  clearPresetButtons();
  document.getElementById('activeScenarioTag').textContent =
    activeScenario.close_edges.length > 0 ? `${activeScenario.close_edges.length} Road Blocked` : 'Custom';
  runCurrentSimulation(false);
};

function clearPresetButtons() {
  document.querySelectorAll('.scenario-btn').forEach(b => b.classList.remove('active'));
}

/* ---------------- API & Simulation ---------------- */
async function postJSON(url, body) {
  const res = await fetch(API + url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {}),
  });
  if (!res.ok) throw new Error('Request failed: ' + res.status);
  return res.json();
}

async function getJSON(url) {
  const res = await fetch(API + url);
  if (!res.ok) throw new Error('Request failed: ' + res.status);
  return res.json();
}

async function runCurrentSimulation(autoFit = false, customAdvice = null) {
  const origin = document.getElementById('originSelect').value;
  const destination = document.getElementById('destSelect').value;

  try {
    const sim = await postJSON('/api/simulate', {
      ...activeScenario,
      origin,
      destination,
    });

    renderMap(sim.graph.edges, sim.route.scenario_path, autoFit);
    updateTimeComparison(sim.route);
    updateCityPulse(sim.impact);

    if (customAdvice) {
      setAIInsight(customAdvice.headline, customAdvice.body, customAdvice.tip, sim.impact.impact_pct > 25);
    }
  } catch (err) {
    console.error('Simulation failed:', err);
  }
}

function updateTimeComparison(route) {
  const normalEl = document.getElementById('normalTimeVal');
  const simEl = document.getElementById('simTimeVal');

  const base = route.baseline_cost_min;
  const scen = route.scenario_cost_min;

  normalEl.textContent = base != null ? `${Math.round(base)} min` : '—';
  if (scen == null) {
    simEl.textContent = 'Blocked';
    simEl.className = 'time-sim severe';
    return;
  }

  const diff = base != null ? Math.round(scen - base) : 0;
  simEl.textContent = diff > 1 ? `${Math.round(scen)} min (+${diff}m)` : `${Math.round(scen)} min`;
  simEl.className = diff > 8 ? 'time-sim severe' : (diff > 2 ? 'time-sim delayed' : 'time-sim');
}

function updateCityPulse(impact) {
  const dot = document.getElementById('statusDot');
  const title = document.getElementById('statusScenarioName');
  const sub = document.getElementById('statusMetrics');
  const pct = impact.impact_pct || 0;

  if (pct > 25) {
    dot.className = 'pulse-dot red';
    title.textContent = `City Flow: Heavy Delays (+${pct.toFixed(0)}%)`;
    sub.textContent = impact.worst_segment ? `Bottleneck: ${fmtName(impact.worst_segment)}` : 'Major congestion detected';
  } else if (pct > 8) {
    dot.className = 'pulse-dot amber';
    title.textContent = `City Flow: Busy (+${pct.toFixed(0)}%)`;
    sub.textContent = impact.worst_segment ? `Slowdown near ${fmtName(impact.worst_segment)}` : 'Moderate traffic build-up';
  } else {
    dot.className = 'pulse-dot green';
    title.textContent = 'City Flow: Smooth';
    sub.textContent = 'Click any road on the map to block/unblock it';
  }
}

function setAIInsight(headline, body, tip = null, isWarning = false, userPrompt = null) {
  const box = document.getElementById('aiResponseBox');
  const tipClass = isWarning ? 'ai-insight-warn' : 'ai-insight-tip';
  const echo = userPrompt ? `<div style="font-size:11px; color:#94a3b8; margin-bottom:6px;">You: "<i>${userPrompt}</i>"</div>` : '';
  box.innerHTML = `
    ${echo}
    <div class="ai-insight-headline">${headline}</div>
    <div>${body}</div>
    ${tip ? `<div class="${tipClass}">${tip}</div>` : ''}
  `;
}

/* ---------------- AI Natural Language Query ---------------- */
async function handleAsk() {
  const input = document.getElementById('queryInput');
  const q = input.value.trim();
  if (!q) return;

  input.value = '';
  const box = document.getElementById('aiResponseBox');
  box.innerHTML = `<p class="ai-greeting">🤖 Thinking about "<i>${q}</i>"...</p>`;

  try {
    const origin = document.getElementById('originSelect').value;
    const destination = document.getElementById('destSelect').value;
    const res = await postJSON('/api/ask', { query: q, origin, destination });

    if (res.scenario.intent === 'greeting') {
      setAIInsight(
        '👋 Hi! I am your Dehradun Traffic AI.',
        'Tell me any situation in plain English—like <i>"Jam at Clock Tower, give me a gali shortcut"</i>, <i>"Heavy rain near UPES"</i>, or <i>"Rajpur Road closed"</i>—and I will simulate it on the map.',
        '💡 Try asking: <b>"Best gali shortcut from Clock Tower to ISBT"</b>',
        false,
        q
      );
      return;
    }

    activeScenario = {
      close_edges: res.scenario.close_edges || [],
      demand_multiplier: res.scenario.demand_multiplier || 1.0,
      reroute_multiplier: res.scenario.reroute_multiplier || [],
    };

    if (res.scenario.origin) document.getElementById('originSelect').value = res.scenario.origin;
    if (res.scenario.destination) document.getElementById('destSelect').value = res.scenario.destination;

    // Sync slider
    const slider = document.getElementById('surgeSlider');
    slider.value = activeScenario.demand_multiplier;
    updateSliderLabel(activeScenario.demand_multiplier);
    clearPresetButtons();
    document.getElementById('activeScenarioTag').textContent = 'AI Scenario';

    const sim = res.simulation;
    renderMap(sim.graph.edges, sim.route?.scenario_path, true);
    updateTimeComparison(sim.route);
    updateCityPulse(sim.impact);

    // Format friendly AI insight with step-by-step path & gali indicator
    const pct = sim.impact.impact_pct || 0;
    const route = sim.route;
    const pathNames = (route.scenario_path || []).map(fmtName).join(' ➔ ');
    const usesGali = (route.scenario_path || []).some(n => n.includes('Gali') || n.includes('Survey') || n.includes('GMS'));
    const timeStr = route.scenario_cost_min != null ? `${Math.round(route.scenario_cost_min)} min` : 'Blocked';
    const bestStrategy = sim.mitigation?.strategies?.find(s => s.rating === 'OPTIMAL')
      || sim.mitigation?.strategies?.[sim.mitigation.strategies.length - 1];

    const headline = `${fmtName(route.from)} ➔ ${fmtName(route.to)}: ${timeStr}`;
    let body = `<div style="font-size:11.5px; color:#bae6fd; margin-bottom:5px;"><b>Path:</b> ${pathNames}</div>`;
    if (usesGali) {
      body += `<div style="font-size:11.5px; color:#38bdf8; margin-bottom:4px;">🏘️ Using inner gali / local shortcut to bypass traffic.</div>`;
    }
    body += pct > 5
      ? `Simulated delay is <b>+${pct.toFixed(0)}%</b>. Primary chokepoint: <b>${fmtName(sim.impact.worst_segment)}</b>.`
      : `Corridor is flowing smoothly with minimal delay.`;

    const tip = bestStrategy ? `💡 <b>Advice:</b> ${bestStrategy.tactical_action}` : null;

    setAIInsight(headline, body, tip, pct > 25, q);
  } catch (err) {
    setAIInsight('Connection Issue', 'Could not reach the simulation backend.', null, true, q);
  }
}

function updateSliderLabel(val) {
  const v = parseFloat(val);
  let tag = 'Normal';
  if (v < 0.95) tag = 'Light';
  else if (v >= 1.45) tag = 'Gridlock';
  else if (v >= 1.2) tag = 'Heavy Rush';
  else if (v > 1.05) tag = 'Busy';
  document.getElementById('surgeValueLabel').textContent = `${v.toFixed(2)}x (${tag})`;
}

/* ---------------- Startup ---------------- */
async function init() {
  initLeaflet();

  try {
    const net = await getJSON('/api/network');
    net.nodes.forEach(n => { NODE_POS[n.name] = { lat: n.lat, lon: n.lon }; });

    const originSelect = document.getElementById('originSelect');
    const destSelect = document.getElementById('destSelect');

    net.nodes.forEach(n => {
      originSelect.add(new Option(fmtName(n.name), n.name));
      destSelect.add(new Option(fmtName(n.name), n.name));
    });

    originSelect.value = 'ISBT';
    destSelect.value = 'UPES_Bidholi';

    originSelect.addEventListener('change', () => runCurrentSimulation(true));
    destSelect.addEventListener('change', () => runCurrentSimulation(true));

    document.getElementById('swapBtn').addEventListener('click', () => {
      const tmp = originSelect.value;
      originSelect.value = destSelect.value;
      destSelect.value = tmp;
      runCurrentSimulation(true);
    });

    // Preset Scenario Buttons
    document.querySelectorAll('.scenario-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        clearPresetButtons();
        btn.classList.add('active');
        const p = PRESETS[btn.dataset.preset];
        activeScenario = {
          close_edges: [...p.close_edges],
          demand_multiplier: p.demand_multiplier,
          reroute_multiplier: [...p.reroute_multiplier],
        };
        document.getElementById('surgeSlider').value = p.demand_multiplier;
        updateSliderLabel(p.demand_multiplier);
        document.getElementById('activeScenarioTag').textContent = p.label;

        runCurrentSimulation(false, {
          headline: `🎛️ Scenario: ${p.label}`,
          body: p.advice,
          tip: p.close_edges.length > 0 ? '💡 Map updated with automatic detour routing.' : null,
        });
      });
    });

    // Live Surge Slider
    const slider = document.getElementById('surgeSlider');
    slider.addEventListener('input', (e) => {
      const val = parseFloat(e.target.value);
      updateSliderLabel(val);
      activeScenario.demand_multiplier = val;
      clearPresetButtons();
      document.getElementById('activeScenarioTag').textContent = `Volume ${val.toFixed(2)}x`;
      runCurrentSimulation(false);
    });

    // Reset
    document.getElementById('resetBtn').addEventListener('click', () => {
      document.querySelector('.scenario-btn[data-preset="normal"]').click();
    });

    // AI Ask
    document.getElementById('sendBtn').addEventListener('click', handleAsk);
    document.getElementById('queryInput').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') handleAsk();
    });

    await runCurrentSimulation(true);
  } catch (err) {
    console.error('Init error:', err);
  }
}

init();
