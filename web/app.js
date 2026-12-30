/* Datos Bolivia — Public Ecosystem Metrics Dashboard Client */

const FMT_INT = new Intl.NumberFormat("es-BO");
const COLLATOR = new Intl.Collator("es", { numeric: true, sensitivity: "base" });

const SERIES_META = {
  pypi_downloads: {
    label: "Descargas PyPI (sin espejos)",
    colorVar: "--primary",
    fallbackColor: "#1a4d7a",
    unit: "descargas",
  },
  github_views: {
    label: "Vistas GitHub (tráfico diario)",
    colorVar: "--accent-views",
    fallbackColor: "#007934",
    unit: "vistas",
  },
  github_clones: {
    label: "Clones GitHub (tráfico diario)",
    colorVar: "--accent-clones",
    fallbackColor: "#b45309",
    unit: "clones",
  },
  zenodo_downloads: {
    label: "Descargas Zenodo DOI (acumulado)",
    colorVar: "--accent-zenodo",
    fallbackColor: "#7c3aed",
    unit: "descargas",
  },
};

const state = {
  data: null,
  range: "all",
  series: "pypi_downloads",
  search: "",
  roleFilter: "all",
};

function fmtInt(n) {
  return FMT_INT.format(Number(n) || 0);
}

function fmtBytes(bytes) {
  const b = Number(bytes) || 0;
  if (b >= 1024 * 1024) return `${(b / (1024 * 1024)).toFixed(2)} MB`;
  if (b >= 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${b} B`;
}

function getSystemScheme() {
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function getRenderedScheme() {
  const meta = document.querySelector('meta[name="color-scheme"]');
  const content = meta?.content;
  if (content === "dark" || content === "light") return content;
  return getSystemScheme();
}

function applyScheme(value) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {
    meta.content = value ?? "light dark";
  }
}

function setupThemeToggle() {
  const btn = document.getElementById("theme-toggle");
  if (!btn) return;

  btn.addEventListener("click", () => {
    const rendered = getRenderedScheme();
    const target = rendered === "dark" ? "light" : "dark";
    const system = getSystemScheme();

    if (target === system) {
      try {
        localStorage.removeItem("color-scheme");
      } catch {}
      applyScheme(null);
    } else {
      try {
        localStorage.setItem("color-scheme", target);
      } catch {}
      applyScheme(target);
    }
    if (state.data) renderChart();
  });

  window.addEventListener("storage", (e) => {
    if (e.key === "color-scheme") {
      applyScheme(e.newValue);
      if (state.data) renderChart();
    }
  });
}

function getFilteredSeries() {
  const all = state.data?.daily_series ?? [];
  if (state.range === "all" || all.length === 0) return all;
  const days = state.range === "7d" ? 7 : state.range === "30d" ? 30 : 90;
  const latestStr = all[all.length - 1].date;
  const latestTs = Date.parse(`${latestStr}T00:00:00Z`);
  if (Number.isNaN(latestTs)) return all.slice(-days);
  const cutoff = latestTs - (days - 1) * 86400_000;
  const filtered = all.filter((pt) => Date.parse(`${pt.date}T00:00:00Z`) >= cutoff);
  return filtered.length > 0 ? filtered : all.slice(-days);
}

function resolveCssColor(varName, fallback) {
  const computed = getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
  return computed || fallback;
}

function renderChart() {
  const svg = document.getElementById("evolution-chart");
  const footnote = document.getElementById("chart-footnote");
  if (!svg || !state.data) return;

  const points = getFilteredSeries();
  const meta = SERIES_META[state.series] || SERIES_META.pypi_downloads;
  const strokeColor = resolveCssColor(meta.colorVar, meta.fallbackColor);
  const gridColor = resolveCssColor("--border", "#d8e0e8");
  const textColor = resolveCssColor("--text-muted", "#526071");
  const mainText = resolveCssColor("--text-main", "#1a2332");

  const W = 880;
  const H = 280;
  const padL = 56;
  const padR = 24;
  const padT = 22;
  const padB = 42;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const values = points.map((p) => Number(p[state.series]) || 0);
  const maxVal = Math.max(1, ...values);
  const totalInRange = values.reduce((a, b) => a + b, 0);

  const parts = [];
  parts.push(`<title>${meta.label}</title>`);

  // Horizontal grid lines
  [0, 0.25, 0.5, 0.75, 1].forEach((frac) => {
    const y = padT + plotH - frac * plotH;
    const labelVal = Math.round(maxVal * frac);
    parts.push(
      `<line x1="${padL}" x2="${W - padR}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" stroke="${gridColor}" stroke-width="1" stroke-dasharray="${frac === 0 ? "none" : "3 3"}" />`
    );
    parts.push(
      `<text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="${textColor}" font-family="Lato, system-ui, sans-serif">${fmtInt(labelVal)}</text>`
    );
  });

  if (points.length === 0) {
    parts.push(
      `<text x="${W / 2}" y="${H / 2}" text-anchor="middle" font-size="13" fill="${textColor}">Sin registros disponibles para este rango.</text>`
    );
  } else {
    const slot = plotW / Math.max(1, points.length);
    const barW = Math.max(6, Math.min(28, slot * 0.64));
    const labelStep = Math.max(1, Math.ceil(points.length / 8));

    points.forEach((pt, idx) => {
      const val = Number(pt[state.series]) || 0;
      const x = padL + idx * slot + (slot - barW) / 2;
      const h = val > 0 ? Math.max(3, (val / maxVal) * plotH) : 1.5;
      const y = padT + plotH - h;
      const opacity = val > 0 ? "0.9" : "0.25";
      parts.push(
        `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${strokeColor}" fill-opacity="${opacity}"><title>${pt.date}: ${fmtInt(val)} ${meta.unit}</title></rect>`
      );

      if (idx === 0 || idx === points.length - 1 || idx % labelStep === 0) {
        parts.push(
          `<text x="${(x + barW / 2).toFixed(1)}" y="${H - 16}" text-anchor="middle" font-size="11" fill="${textColor}" font-family="Lato, system-ui, sans-serif">${pt.date.slice(5)}</text>`
        );
      }
    });

    if (totalInRange === 0 && (state.series === "github_views" || state.series === "github_clones")) {
      parts.push(
        `<text x="${W / 2}" y="${padT + plotH / 2}" text-anchor="middle" font-size="12.5" font-weight="600" fill="${mainText}" font-family="Lato, system-ui, sans-serif">Tráfico GitHub en espera de token con permiso Administration: Read (0 registrados en este corte)</text>`
      );
    }
  }

  svg.innerHTML = parts.join("");

  if (footnote) {
    const start = points[0]?.date ?? "—";
    const end = points[points.length - 1]?.date ?? "—";
    const summaryText =
      state.series === "zenodo_downloads"
        ? `Último acumulado Zenodo DOI (${state.data.summary.zenodo_doi}): ${fmtInt(state.data.summary.zenodo_downloads_total)} descargas · ${fmtInt(state.data.summary.zenodo_views_total)} vistas`
        : `Total en rango (${start} — ${end}): ${fmtInt(totalInRange)} ${meta.unit}`;
    footnote.innerHTML = `<span>${summaryText}</span><span>${points.length} fechas en ventana seleccionada</span>`;
  }
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function exportCsv() {
  const points = getFilteredSeries();
  const header = "date,pypi_downloads,github_views,github_clones,zenodo_downloads,zenodo_views";
  const rows = points.map(
    (p) =>
      `${p.date},${p.pypi_downloads},${p.github_views},${p.github_clones},${p.zenodo_downloads},${p.zenodo_views}`
  );
  const csv = [header, ...rows].join("\n") + "\n";
  downloadBlob(
    new Blob([csv], { type: "text/csv;charset=utf-8" }),
    `datos-bo-stats-evolucion-${state.range}.csv`
  );
}

function buildStandaloneSvgString() {
  const svg = document.getElementById("evolution-chart");
  if (!svg) return "";
  const bg = resolveCssColor("--bg-sheet", "#ffffff");
  const clone = svg.cloneNode(true);
  clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  clone.setAttribute("width", "880");
  clone.setAttribute("height", "280");
  const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
  rect.setAttribute("width", "880");
  rect.setAttribute("height", "280");
  rect.setAttribute("fill", bg);
  clone.insertBefore(rect, clone.firstChild);
  return new XMLSerializer().serializeToString(clone);
}

function exportSvg() {
  const svgText = buildStandaloneSvgString();
  if (!svgText) return;
  downloadBlob(
    new Blob([svgText], { type: "image/svg+xml;charset=utf-8" }),
    `datos-bo-stats-${state.series}-${state.range}.svg`
  );
}

function exportPng() {
  const svgText = buildStandaloneSvgString();
  if (!svgText) return;
  const img = new Image();
  const svgBlob = new Blob([svgText], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(svgBlob);
  img.onload = () => {
    const scale = 2;
    const canvas = document.createElement("canvas");
    canvas.width = 880 * scale;
    canvas.height = 280 * scale;
    const ctx = canvas.getContext("2d");
    if (ctx) {
      ctx.scale(scale, scale);
      ctx.drawImage(img, 0, 0, 880, 280);
      canvas.toBlob((pngBlob) => {
        if (pngBlob) {
          downloadBlob(pngBlob, `datos-bo-stats-${state.series}-${state.range}.png`);
        }
      }, "image/png");
    }
    URL.revokeObjectURL(url);
  };
  img.src = url;
}

function buildReposTable(repos) {
  const tbody = document.getElementById("repos-tbody");
  if (!tbody) return;
  tbody.innerHTML = "";

  for (const r of repos) {
    const tr = document.createElement("tr");
    tr.dataset.role = r.ecosystem_role;
    tr.dataset.search = `${r.repo_id} ${r.owner} ${r.language} ${r.role_label} ${r.bundle_ids}`.toLowerCase();

    const tdRepo = document.createElement("td");
    tdRepo.dataset.value = r.repo_id;
    const link = document.createElement("a");
    link.href = r.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.className = "repo-link";
    link.textContent = r.repo_id;
    tdRepo.appendChild(link);

    if (r.has_pages) {
      const pagesBadge = document.createElement("span");
      pagesBadge.className = "badge badge-pages";
      pagesBadge.textContent = "Pages";
      tdRepo.appendChild(pagesBadge);
    }
    if (r.extraction_status !== "ok") {
      const warnBadge = document.createElement("span");
      warnBadge.className = "badge badge-warn";
      warnBadge.textContent = r.extraction_status;
      tdRepo.appendChild(warnBadge);
    }

    const tdRole = document.createElement("td");
    tdRole.dataset.value = r.role_label;
    const roleSpan = document.createElement("span");
    roleSpan.className = "badge";
    roleSpan.textContent = r.role_label;
    tdRole.appendChild(roleSpan);

    const tdStars = document.createElement("td");
    tdStars.className = "num-col";
    tdStars.dataset.value = String(r.stars);
    tdStars.textContent = fmtInt(r.stars);

    const tdForks = document.createElement("td");
    tdForks.className = "num-col";
    tdForks.dataset.value = String(r.forks);
    tdForks.textContent = fmtInt(r.forks);

    const tdDownloads = document.createElement("td");
    tdDownloads.className = "num-col";
    tdDownloads.dataset.value = String(r.release_downloads);
    tdDownloads.textContent = fmtInt(r.release_downloads);

    const tdViews = document.createElement("td");
    tdViews.className = "num-col";
    tdViews.dataset.value = String(r.views_14d);
    tdViews.textContent = r.views_14d > 0 ? fmtInt(r.views_14d) : "—";

    const tdPushed = document.createElement("td");
    tdPushed.dataset.value = r.pushed_date || "";
    tdPushed.textContent = r.pushed_date || "—";

    const tdLang = document.createElement("td");
    tdLang.dataset.value = r.language || "—";
    tdLang.textContent = r.language || "—";

    tr.append(tdRepo, tdRole, tdStars, tdForks, tdDownloads, tdViews, tdPushed, tdLang);
    tbody.appendChild(tr);
  }
  applyRepoFilters();
}

function applyRepoFilters() {
  const tbody = document.getElementById("repos-tbody");
  const countEl = document.getElementById("ranking-count");
  if (!tbody) return;

  const q = state.search.trim().toLowerCase();
  let visible = 0;
  const total = tbody.rows.length;

  for (const row of tbody.rows) {
    const role = row.dataset.role || "";
    const roleMatch =
      state.roleFilter === "all" ||
      (state.roleFilter === "core" ? role.startsWith("core_") : role === state.roleFilter);
    const queryMatch = !q || (row.dataset.search || "").includes(q);
    const show = roleMatch && queryMatch;
    row.hidden = !show;
    if (show) visible += 1;
  }

  if (countEl) {
    countEl.textContent = `${fmtInt(visible)} de ${fmtInt(total)} repositorios`;
  }
}

function setupSortableTable() {
  const table = document.getElementById("repos-table");
  const tbody = document.getElementById("repos-tbody");
  const statusEl = document.getElementById("table-status");
  if (!table || !tbody) return;

  function sortBy(button) {
    const th = button.closest("th");
    if (!th) return;
    const prev = th.getAttribute("aria-sort");
    const direction = prev === "ascending" ? "descending" : "ascending";

    for (const header of table.tHead.rows[0].cells) {
      header.removeAttribute("aria-sort");
    }
    th.setAttribute("aria-sort", direction);

    const index = th.cellIndex;
    const type = th.dataset.type || "string";
    const factor = direction === "ascending" ? 1 : -1;

    const rows = [...tbody.rows];
    rows.sort((a, b) => {
      const va = a.cells[index]?.dataset.value ?? a.cells[index]?.textContent?.trim() ?? "";
      const vb = b.cells[index]?.dataset.value ?? b.cells[index]?.textContent?.trim() ?? "";
      if (type === "number") {
        return factor * ((Number(va) || 0) - (Number(vb) || 0));
      }
      return factor * COLLATOR.compare(va, vb);
    });

    for (const row of rows) {
      if (typeof tbody.moveBefore === "function") {
        tbody.moveBefore(row, null);
      } else {
        tbody.appendChild(row);
      }
    }

    if (statusEl) {
      const label = button.textContent.trim();
      const dirEs = direction === "ascending" ? "ascendente" : "descendente";
      statusEl.textContent = `Ordenado por ${label}, ${dirEs}, ${rows.length} filas`;
    }
  }

  table.addEventListener("command", (event) => {
    if (event.command === "--sort" && event.source) {
      sortBy(event.source);
    }
  });

  if (!("commandForElement" in HTMLButtonElement.prototype)) {
    for (const button of table.tHead.querySelectorAll('button[command="--sort"]')) {
      button.addEventListener("click", () => sortBy(button));
    }
  }
}

function renderHealth(data) {
  const s = data.summary;
  const h = data.health;
  const cardsEl = document.getElementById("health-cards");
  const rolesEl = document.getElementById("role-breakdown");
  const driftPill = document.getElementById("drift-pill");

  if (driftPill) {
    const ok = h.drifted_count === 0 && h.error_count === 0;
    driftPill.className = `status-pill ${ok ? "status-ok" : "status-warn"}`;
    driftPill.textContent = ok
      ? `Deriva: 0 de ${fmtInt(h.concepts_checked)} conceptos`
      : `Deriva detectada: ${fmtInt(h.drifted_count)}`;
  }

  if (cardsEl) {
    const cards = [
      {
        label: "Actores externos únicos (sin bots)",
        val: fmtInt(s.unique_external_actors),
        sub: `${fmtInt(s.unique_actors_all)} totales · ${fmtInt(s.bots_excluded)} bots excluidos`,
      },
      {
        label: "Colaboración multirrepositorio",
        val: fmtInt(s.multi_repo_external_actors_2plus),
        sub: `2+ repos (${fmtInt(s.multi_repo_external_actors_3plus)} en 3+ repos) · ${fmtInt(s.unique_contributors)} contribuidores`,
      },
      {
        label: "Cobertura de repositorios",
        val: `${fmtInt(s.repos_available)} / ${fmtInt(s.repos_tracked)}`,
        sub: h.zero_silent_drops_verified
          ? `0 bajas silenciosas verificadas · ${fmtInt(h.anomalies_count)} anomalías auditadas`
          : `${fmtInt(h.anomalies_count)} anomalías registradas`,
      },
      {
        label: "Paridad y volumen verificado",
        val: `${fmtInt(h.observed_rows_total)} filas`,
        sub: `${fmtBytes(h.observed_bytes_total)} CSV · paridad Parquet ${fmtInt(h.parquet_tables_verified)}/${fmtInt(h.parquet_tables_total)}`,
      },
    ];

    cardsEl.innerHTML = cards
      .map(
        (c) => `
        <div class="health-card">
          <span class="h-label">${c.label}</span>
          <strong class="h-val">${c.val}</strong>
          <span class="h-sub">${c.sub}</span>
        </div>`
      )
      .join("");
  }

  if (rolesEl) {
    rolesEl.innerHTML = (data.role_breakdown || [])
      .map(
        (r) => `
        <div class="role-card">
          <div class="role-card-title">${r.label}</div>
          <div class="role-card-meta">
            ${fmtInt(r.repos_available)}/${fmtInt(r.repos_tracked)} repos activos ·
            ${fmtInt(r.stars_sum)} estrellas ·
            ${fmtInt(r.forks_sum)} forks
          </div>
          <div class="role-card-meta">
            ${fmtInt(r.unique_external_actors)} actores externos únicos ·
            ${fmtInt(r.bots_excluded)} bots excluidos
          </div>
        </div>`
      )
      .join("");
  }
}

function renderSummary(data) {
  const s = data.summary;
  const set = (id, text) => {
    const el = document.getElementById(id);
    if (el) el.textContent = text;
  };

  set("snapshot-badge", `Corte ${data.snapshot_date || "reciente"}`);
  set("kpi-pypi", fmtInt(s.pypi_downloads_total));
  const pkgEntries = Object.entries(s.pypi_by_package || {})
    .map(([k, v]) => `${k}: ${fmtInt(v)}`)
    .join(" · ");
  set("kpi-pypi-sub", pkgEntries || "Librerías Python sin espejos");

  set("kpi-actors", fmtInt(s.unique_external_actors));
  set(
    "kpi-actors-sub",
    `${fmtInt(s.bots_excluded)} bots excluidos · ${fmtInt(s.unique_forkers)} forkers`
  );

  set("kpi-repos", `${fmtInt(s.repos_available)} / ${fmtInt(s.repos_tracked)}`);
  set(
    "kpi-repos-sub",
    `${fmtInt(s.stars_sum)} estrellas · ${fmtInt(s.forks_sum)} forks · ${fmtInt(s.release_downloads_sum)} descargas releases`
  );

  set("kpi-zenodo", fmtInt(s.zenodo_downloads_total));
  set(
    "kpi-zenodo-sub",
    `${fmtInt(s.zenodo_views_total)} vistas · DOI ${s.zenodo_doi || "10.5281/zenodo.22986311"}`
  );

  set(
    "footer-generated",
    `Corte ${data.snapshot_date || "—"} · Generado ${data.generated_at || ""}`
  );
}

function setupControls() {
  document.querySelectorAll("[data-range]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.range = btn.dataset.range || "all";
      document.querySelectorAll("[data-range]").forEach((b) => {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      renderChart();
    });
  });

  document.querySelectorAll("[data-series]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.series = btn.dataset.series || "pypi_downloads";
      document.querySelectorAll("[data-series]").forEach((b) => {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      renderChart();
    });
  });

  document.getElementById("btn-export-csv")?.addEventListener("click", exportCsv);
  document.getElementById("btn-export-png")?.addEventListener("click", exportPng);
  document.getElementById("btn-export-svg")?.addEventListener("click", exportSvg);

  document.getElementById("repo-search")?.addEventListener("input", (e) => {
    state.search = e.target.value || "";
    applyRepoFilters();
  });

  document.querySelectorAll("[data-role]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.roleFilter = btn.dataset.role || "all";
      document.querySelectorAll("[data-role]").forEach((b) => {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      applyRepoFilters();
    });
  });
}

async function init() {
  setupThemeToggle();
  setupControls();
  setupSortableTable();

  const res = await fetch("./data/metrics.json", { cache: "no-cache" });
  if (!res.ok) {
    throw new Error(`No se pudo cargar data/metrics.json (HTTP ${res.status})`);
  }
  state.data = await res.json();
  renderSummary(state.data);
  renderChart();
  buildReposTable(state.data.repositories || []);
  renderHealth(state.data);
}

init().catch((err) => {
  console.error(err);
  const badge = document.getElementById("snapshot-badge");
  if (badge) badge.textContent = "Error al cargar datos";
});
