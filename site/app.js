/* Mapa de los Toros de Osborne — vanilla JS + Leaflet */

const SPAIN_VIEW = { center: [40.0, -3.7], zoom: 6 };
const FILTERS = { kind: "all", text: "" };
let allBulls = [];
let markersById = new Map();
let cluster, map;
let activeBullId = null;

// --- Utilidades --------------------------------------------------------
function debounce(fn, ms) {
  let t;
  return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
}

function jitterDuplicates(bulls) {
  // Para municipios con varios toros (id terminado en -1, -2, …), separa
  // levemente las coords para que cada marcador sea clicable por separado.
  const grouped = new Map();
  for (const b of bulls) {
    const key = `${b.lat},${b.lng}`;
    if (!grouped.has(key)) grouped.set(key, []);
    grouped.get(key).push(b);
  }
  for (const [, group] of grouped) {
    if (group.length === 1) continue;
    const radius = 0.012; // ~1.3 km — visible al hacer zoom
    const n = group.length;
    group.forEach((b, i) => {
      const ang = (i / n) * Math.PI * 2;
      b.lat += Math.cos(ang) * radius;
      b.lng += Math.sin(ang) * radius;
    });
  }
  return bulls;
}

function bullClasses(b) {
  if (b.status === "former") return "bull-marker former";
  if (b.bic) return "bull-marker bic";
  return "bull-marker";
}

function bullIcon(b) {
  return L.divIcon({
    className: "",
    html: `<div class="${bullClasses(b)}" aria-label="${b.municipio}"></div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

function badgeHtml(b) {
  const out = [];
  if (b.status === "former") out.push('<span class="badge former">Antiguo</span>');
  if (b.bic) out.push('<span class="badge bic">BIC</span>');
  return out.join("");
}

// --- Datos -------------------------------------------------------------
async function loadData() {
  const res = await fetch("./data/bulls.json", { cache: "no-cache" });
  if (!res.ok) throw new Error(`No se pudo cargar bulls.json: ${res.status}`);
  const raw = await res.json();
  return jitterDuplicates(raw);
}

// --- Render ------------------------------------------------------------
function renderMarkers(bulls) {
  cluster.clearLayers();
  markersById.clear();
  for (const b of bulls) {
    if (b.lat == null || b.lng == null) continue;
    const m = L.marker([b.lat, b.lng], { icon: bullIcon(b), keyboard: false });
    m.bindPopup(popupHtml(b), { closeButton: false, maxWidth: 260 });
    m.on("popupopen", () => {
      const btn = document.querySelector(".leaflet-popup-content .open-btn");
      if (btn) btn.addEventListener("click", () => openDetail(b.id), { once: true });
    });
    markersById.set(b.id, m);
    cluster.addLayer(m);
  }
}

function popupHtml(b) {
  return `
    <h3>${b.municipio}</h3>
    <div class="meta">${b.region}${b.carretera ? " · " + b.carretera : ""}</div>
    <div style="margin-top:6px">${badgeHtml(b)}</div>
    <button class="open-btn" type="button">Ver ficha</button>
  `;
}

function renderList(bulls) {
  const ul = document.getElementById("bull-list");
  document.getElementById("list-count").textContent = bulls.length;
  if (!bulls.length) {
    ul.innerHTML = '<li class="empty">Sin resultados con los filtros actuales.</li>';
    return;
  }
  ul.innerHTML = bulls.map(b => `
    <li data-id="${b.id}" tabindex="0">
      <div class="icon ${b.status === 'former' ? 'former' : (b.bic ? 'bic' : '')}"></div>
      <div class="info">
        <div class="name">${b.municipio}</div>
        <div class="sub">${b.region}${b.carretera ? " · " + b.carretera : ""}</div>
        <div class="badges">${badgeHtml(b)}</div>
      </div>
    </li>
  `).join("");
  ul.querySelectorAll("li[data-id]").forEach(li => {
    li.addEventListener("click", () => {
      const id = li.dataset.id;
      // En móvil: abrir directamente la ficha
      if (window.matchMedia("(max-width: 719px)").matches) {
        openDetail(id);
      } else {
        focusOnBull(id);
      }
    });
  });
}

function focusOnBull(id) {
  const m = markersById.get(id);
  if (!m) return;
  const ll = m.getLatLng();
  map.setView(ll, Math.max(map.getZoom(), 11), { animate: true });
  // setTimeout para esperar a que cluster termine de "desclusterar"
  setTimeout(() => {
    cluster.zoomToShowLayer(m, () => m.openPopup());
  }, 150);
}

// --- Filtros -----------------------------------------------------------
function applyFilters() {
  const text = FILTERS.text.toLowerCase().trim();
  const kind = FILTERS.kind;
  let out = allBulls.slice();

  if (kind === "active") out = out.filter(b => b.status === "active");
  else if (kind === "former") out = out.filter(b => b.status === "former");
  else if (kind === "bic") out = out.filter(b => b.bic);

  if (text) {
    out = out.filter(b => {
      const hay = `${b.municipio} ${b.region} ${b.carretera ?? ""}`.toLowerCase();
      return hay.includes(text);
    });
  }
  renderMarkers(out);
  renderList(out);
}

function updateChipCounts() {
  const counts = {
    all: allBulls.length,
    active: allBulls.filter(b => b.status === "active").length,
    former: allBulls.filter(b => b.status === "former").length,
    bic: allBulls.filter(b => b.bic).length,
  };
  document.querySelectorAll("[data-count]").forEach(el => {
    el.textContent = counts[el.dataset.count];
  });
}

// --- Detalle -----------------------------------------------------------
function openDetail(id) {
  const b = allBulls.find(x => x.id === id);
  if (!b) return;
  activeBullId = id;
  const detail = document.getElementById("detail");
  document.getElementById("detail-title").textContent = b.municipio;
  document.getElementById("detail-body").innerHTML = renderDetail(b);
  detail.setAttribute("aria-hidden", "false");
  // Cerrar el sheet si está abierto en móvil para no superponer
  closeSheet();
}

function closeDetail() {
  const detail = document.getElementById("detail");
  detail.setAttribute("aria-hidden", "true");
  if (activeBullId) {
    const m = markersById.get(activeBullId);
    if (m) m.closePopup();
  }
  activeBullId = null;
}

function renderDetail(b) {
  const gmaps = `https://www.google.com/maps/search/?api=1&query=${b.lat},${b.lng}`;
  const osm = `https://www.openstreetmap.org/?mlat=${b.lat}&mlon=${b.lng}#map=15/${b.lat}/${b.lng}`;
  const region = b.region;
  return `
    <div class="badges">${badgeHtml(b)}</div>
    ${b.notas ? `<h3>Reseña</h3><p>${b.notas}</p>` : ""}
    <h3>Datos</h3>
    <dl>
      <dt>Región</dt><dd>${region}</dd>
      <dt>Municipio</dt><dd>${b.municipio}</dd>
      <dt>Carretera</dt><dd>${b.carretera ?? "—"}</dd>
      <dt>Coordenadas</dt><dd>${b.lat.toFixed(5)}, ${b.lng.toFixed(5)} <small style="color:var(--text-dim)">(${b.coords_precision})</small></dd>
      <dt>Estado</dt><dd>${b.estado}</dd>
      <dt>Protección</dt><dd>${b.bic_note ?? "Sin protección específica conocida"}</dd>
    </dl>
    <h3>Enlaces</h3>
    <div class="actions">
      <a class="primary" href="${gmaps}" target="_blank" rel="noopener">Abrir en Google Maps</a>
      <a href="${osm}" target="_blank" rel="noopener">Ver en OpenStreetMap</a>
      <a href="${b.wikipedia_url}" target="_blank" rel="noopener">Wikipedia: ${b.municipio}</a>
      ${b.commons_url ? `<a href="${b.commons_url}" target="_blank" rel="noopener">Fotos en Wikimedia Commons</a>` : ""}
    </div>
    <p style="margin-top:18px;font-size:12px;color:var(--text-dim)">
      Las coordenadas corresponden al centro del municipio. La posición exacta de la silueta puede estar a varios kilómetros — usa Google Maps Street View para localizarla con precisión.
    </p>
  `;
}

// --- Sheet (lista) -----------------------------------------------------
function openSheet() {
  document.getElementById("sheet").setAttribute("aria-hidden", "false");
  document.getElementById("list-toggle").setAttribute("aria-expanded", "true");
}
function closeSheet() {
  document.getElementById("sheet").setAttribute("aria-hidden", "true");
  document.getElementById("list-toggle").setAttribute("aria-expanded", "false");
}

// --- Wiring ------------------------------------------------------------
async function init() {
  // Map
  map = L.map("map", {
    zoomControl: false,
    minZoom: 5,
    maxZoom: 17,
    worldCopyJump: false,
  }).setView(SPAIN_VIEW.center, SPAIN_VIEW.zoom);
  L.control.zoom({ position: "topright" }).addTo(map);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    maxZoom: 19,
  }).addTo(map);

  cluster = L.markerClusterGroup({
    showCoverageOnHover: false,
    maxClusterRadius: 50,
    spiderfyOnMaxZoom: true,
  });
  map.addLayer(cluster);

  // Datos
  try {
    allBulls = await loadData();
  } catch (err) {
    console.error(err);
    document.getElementById("bull-list").innerHTML =
      `<li class="empty">Error cargando datos: ${err.message}</li>`;
    return;
  }
  updateChipCounts();
  applyFilters();

  // Filtros (chips)
  document.querySelectorAll(".chip[data-filter]").forEach(c => {
    c.addEventListener("click", () => {
      document.querySelectorAll(".chip[data-filter]").forEach(x => x.classList.remove("active"));
      c.classList.add("active");
      FILTERS.kind = c.dataset.filter;
      applyFilters();
    });
  });

  // Search
  document.getElementById("search").addEventListener("input", debounce(e => {
    FILTERS.text = e.target.value;
    applyFilters();
  }, 120));

  // List toggle
  document.getElementById("list-toggle").addEventListener("click", () => {
    const open = document.getElementById("sheet").getAttribute("aria-hidden") === "false";
    open ? closeSheet() : openSheet();
  });
  document.getElementById("sheet-close").addEventListener("click", closeSheet);

  // Detail
  document.getElementById("detail-back").addEventListener("click", closeDetail);

  // Info modal
  const modal = document.getElementById("info-modal");
  document.getElementById("info-btn").addEventListener("click", () => {
    if (typeof modal.showModal === "function") modal.showModal();
    else modal.setAttribute("open", "");
  });
  document.getElementById("info-close").addEventListener("click", () => {
    if (typeof modal.close === "function") modal.close();
    else modal.removeAttribute("open");
  });
  modal.addEventListener("click", (e) => {
    const r = modal.getBoundingClientRect();
    const inDialog = e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    if (!inDialog && typeof modal.close === "function") modal.close();
  });

  // Esc para volver
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") {
      if (document.getElementById("detail").getAttribute("aria-hidden") === "false") closeDetail();
      else closeSheet();
    }
  });

  // Mostrar info la primera visita
  if (!localStorage.getItem("osborne_visited")) {
    setTimeout(() => {
      if (typeof modal.showModal === "function") modal.showModal();
      localStorage.setItem("osborne_visited", "1");
    }, 600);
  }
}

document.addEventListener("DOMContentLoaded", init);
