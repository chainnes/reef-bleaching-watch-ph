const LEVELS = {
  no_stress: { label: "No Stress", color: "#4c9ad4" },
  bleaching_watch: { label: "Bleaching Watch", color: "#7b4ea3" },
  bleaching_warning: { label: "Bleaching Warning", color: "#e6c229" },
  alert_level_1: { label: "Alert Level 1", color: "#f08a24" },
  alert_level_2: { label: "Alert Level 2", color: "#e03c31" },
  alert_level_3: { label: "Alert Level 3", color: "#b01e28" },
  alert_level_4: { label: "Alert Level 4", color: "#7a1420" },
  alert_level_5: { label: "Alert Level 5", color: "#3f0a12" },
};

const state = {
  sites: [],
  selectedId: null,
  chart: null,
  map: null,
  markers: {},
};

function defaultApiBase() {
  const stored = localStorage.getItem("rbw_api_base");
  if (stored) return stored;
  if (window.RBW_API_BASE) return window.RBW_API_BASE;
  if (window.location.port === "8000" || window.location.pathname.startsWith("/api")) {
    return "";
  }
  if (window.location.protocol === "file:") return "http://127.0.0.1:8000";
  return "";
}

function apiBase() {
  return document.getElementById("api-base").value.replace(/\/$/, "");
}

async function api(path, options) {
  const response = await fetch(`${apiBase()}${path}`, options);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return response.json();
}

function levelMeta(level) {
  return LEVELS[level] || { label: level || "Unknown", color: "#4d6670" };
}

function initMap() {
  state.map = L.map("map", { zoomControl: true }).setView([11.6, 122.4], 6);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(state.map);
}

function renderLegend() {
  const legend = document.getElementById("legend");
  legend.innerHTML = "<strong>Bleaching alert</strong>";
  Object.entries(LEVELS).forEach(([, meta]) => {
    const row = document.createElement("div");
    row.innerHTML = `<span class="swatch" style="background:${meta.color}"></span>${meta.label}`;
    legend.appendChild(row);
  });
}

function markerIcon(color) {
  return L.divIcon({
    className: "",
    html: `<span style="display:block;width:16px;height:16px;border-radius:50%;background:${color};border:2px solid #fff;box-shadow:0 0 0 1px rgba(0,0,0,.25)"></span>`,
    iconSize: [16, 16],
    iconAnchor: [8, 8],
  });
}

function renderMarkers(sites) {
  Object.values(state.markers).forEach((marker) => marker.remove());
  state.markers = {};
  sites.forEach((site) => {
    const meta = levelMeta(site.alert_level);
    const marker = L.marker([site.latitude, site.longitude], {
      icon: markerIcon(meta.color),
      title: site.name,
    }).addTo(state.map);
    marker.bindPopup(
      `<strong>${site.name}</strong><br>${meta.label}<br>DHW ${site.dhw_c_weeks} °C-weeks`
    );
    marker.on("click", () => selectSite(site.site_id, { fly: true }));
    state.markers[site.site_id] = marker;
  });
  fitMapToMarkers();
}

function fitMapToMarkers() {
  const markers = Object.values(state.markers);
  if (!markers.length) {
    state.map.setView([11.6, 122.4], 6);
    return;
  }
  const group = L.featureGroup(markers);
  state.map.fitBounds(group.getBounds().pad(0.18));
}

function renderDigest(digest) {
  document.getElementById("digest-date").textContent = digest.observed_at
    ? `Latest observation week: ${digest.observed_at}`
    : "No observations yet.";
  const stats = document.getElementById("digest-stats");
  stats.innerHTML = `
    <div class="stat"><span>Sites</span><strong>${digest.site_count}</strong></div>
    <div class="stat"><span>Actionable alerts</span><strong>${digest.actionable_count}</strong></div>
  `;
  const list = document.getElementById("digest-list");
  const hottest = (digest.sites || []).filter((site) => site.alert_level !== "no_stress").slice(0, 5);
  list.innerHTML = hottest
    .map((site) => {
      const meta = levelMeta(site.alert_level);
      return `<li><span class="pill" style="background:${meta.color}">${meta.label}</span> ${site.name}<br><span class="muted">DHW ${site.dhw_c_weeks} · SST ${site.sst_c} °C</span></li>`;
    })
    .join("") || "<li>No actionable alerts in the current digest.</li>";
}

function filteredSites() {
  const level = document.getElementById("level-filter").value;
  if (level === "all") return state.sites;
  return state.sites.filter((site) => site.alert_level === level);
}

function renderSiteList() {
  const list = document.getElementById("site-list");
  const sites = filteredSites();
  list.innerHTML = "";
  sites.forEach((site) => {
    const meta = levelMeta(site.alert_level);
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.innerHTML = `${site.name}<br><span class="pill" style="background:${meta.color}">${meta.label}</span>`;
    button.addEventListener("click", () => selectSite(site.site_id, { fly: true }));
    item.appendChild(button);
    list.appendChild(item);
  });
  renderMarkers(sites);
}

function renderMetrics(site) {
  document.getElementById("site-name").textContent = site.name;
  document.getElementById("site-meta").textContent =
    `${site.province} · ${site.region} · ${site.mpa_status || "Monitoring site"}`;
  document.getElementById("metric-grid").innerHTML = `
    <div class="metric"><span>SST</span><strong>${site.sst_c} °C</strong></div>
    <div class="metric"><span>HotSpot</span><strong>${site.hotspot_c} °C</strong></div>
    <div class="metric"><span>DHW</span><strong>${site.dhw_c_weeks} °C-weeks</strong></div>
    <div class="metric"><span>Alert</span><strong>${site.alert_label}</strong></div>
  `;
  document.getElementById("site-effect").textContent = site.effect || "";
}

function paddedRange(values, pad, floor, ceil) {
  const nums = values.filter((value) => Number.isFinite(value));
  if (!nums.length) return { min: floor, max: ceil };
  return {
    min: Math.min(floor, Math.min(...nums) - pad),
    max: Math.max(ceil, Math.max(...nums) + pad),
  };
}

function renderChart(series) {
  const ctx = document.getElementById("chart");
  const labels = series.map((row) => row.observed_at);
  const sstRange = paddedRange(series.map((row) => row.sst_c), 0.3, 28.5, 31.5);
  const hotspotRange = paddedRange(series.map((row) => row.hotspot_c), 0.3, -1, 2);
  const dhwMax = Math.max(4, ...series.map((row) => row.dhw_c_weeks || 0)) + 0.8;
  if (state.chart) state.chart.destroy();
  state.chart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "SST (°C)",
          data: series.map((row) => row.sst_c),
          borderColor: "#0e4d5c",
          backgroundColor: "rgba(14,77,92,0.12)",
          yAxisID: "y",
          tension: 0.25,
        },
        {
          label: "DHW (°C-weeks)",
          data: series.map((row) => row.dhw_c_weeks),
          borderColor: "#d4654a",
          backgroundColor: "rgba(212,101,74,0.12)",
          yAxisID: "y1",
          tension: 0.25,
        },
        {
          label: "HotSpot (°C)",
          data: series.map((row) => row.hotspot_c),
          borderColor: "#c5922c",
          borderDash: [5, 4],
          yAxisID: "y2",
          tension: 0.25,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { position: "bottom" } },
      scales: {
        x: {
          ticks: { maxRotation: 40, autoSkip: true, maxTicksLimit: 6 },
        },
        y: {
          min: sstRange.min,
          max: sstRange.max,
          title: { display: true, text: "SST (°C)" },
        },
        y1: {
          position: "right",
          min: 0,
          max: dhwMax,
          grid: { drawOnChartArea: false },
          title: { display: true, text: "DHW (°C-weeks)" },
        },
        y2: {
          position: "right",
          min: hotspotRange.min,
          max: hotspotRange.max,
          display: false,
          grid: { drawOnChartArea: false },
        },
      },
    },
  });
}

async function selectSite(siteId, options = {}) {
  state.selectedId = siteId;
  const site = state.sites.find((item) => item.site_id === siteId);
  if (!site) return;
  renderMetrics(site);
  const payload = await api(`/api/sites/${siteId}/timeseries`);
  renderChart(payload.series || []);
  if (state.markers[siteId]) {
    if (options.fly) {
      state.map.flyTo([site.latitude, site.longitude], 8, { duration: 0.6 });
      state.markers[siteId].openPopup();
    }
  }
}

async function loadDashboard() {
  const [sitesPayload, digest] = await Promise.all([api("/api/sites"), api("/api/digest")]);
  state.sites = sitesPayload.sites || [];
  renderDigest(digest);
  renderSiteList();
  const preferred =
    state.selectedId ||
    (digest.highest_risk_site && digest.highest_risk_site.site_id) ||
    (state.sites[0] && state.sites[0].site_id);
  if (preferred) await selectSite(preferred, { fly: false });
  state.map.invalidateSize();
  fitMapToMarkers();
}

async function submitAdvisory(event) {
  event.preventDefault();
  const question = document.getElementById("advisory-question").value.trim()
    || "Give a conservation briefing for the selected site.";
  const answerBox = document.getElementById("advisory-answer");
  answerBox.hidden = false;
  answerBox.textContent = "Preparing advisory…";
  try {
    const result = await api("/api/advisory", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, site_id: state.selectedId }),
    });
    answerBox.textContent = `${result.answer}\n\nProvider: ${result.provider}`;
  } catch (error) {
    answerBox.textContent = `Advisory request failed: ${error.message}`;
  }
}

function bindUi() {
  const apiInput = document.getElementById("api-base");
  apiInput.value = defaultApiBase();
  apiInput.addEventListener("change", () => {
    localStorage.setItem("rbw_api_base", apiInput.value.trim());
    loadDashboard().catch(showError);
  });
  document.getElementById("refresh-btn").addEventListener("click", () => {
    loadDashboard().catch(showError);
  });
  document.getElementById("level-filter").addEventListener("change", renderSiteList);
  document.getElementById("advisory-form").addEventListener("submit", submitAdvisory);
}

function showError(error) {
  document.getElementById("digest-date").textContent = `Could not load API data: ${error.message}`;
}

document.addEventListener("DOMContentLoaded", () => {
  initMap();
  renderLegend();
  bindUi();
  window.addEventListener("resize", () => {
    if (state.map) state.map.invalidateSize();
  });
  loadDashboard().catch(showError);
});
