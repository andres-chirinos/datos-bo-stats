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

const PORTAL_PACKAGES_BASE = "https://www.andreschirinos.com/datos-bo/paquetes";

const PARTICIPATION_METRICS = {
  nodes: { label: "Conceptos", unit: "conceptos", shareKey: "share_nodes_pct", isBytes: false },
  datasets: { label: "Datasets", unit: "datasets", shareKey: "share_datasets_pct", isBytes: false },
  variables: { label: "Variables", unit: "variables", shareKey: "share_variables_pct", isBytes: false },
  views: { label: "Gráficas", unit: "gráficas", shareKey: null, isBytes: false },
  effective_rows: { label: "Filas observadas", unit: "filas", shareKey: "share_rows_pct", isBytes: false },
  byte_size: { label: "Volumen (MB)", unit: "MB", shareKey: "share_bytes_pct", isBytes: true },
};

const state = {
  data: null,
  range: "all",
  series: "pypi_downloads",
  search: "",
  roleFilter: "all",
  partMetric: "nodes",
  partSearch: "",
  graphMode: "all",
  graphEntity: "all",
  graphSelectedNode: null,
  instTab: "publishers",
};

function fmtInt(n) {
  return FMT_INT.format(Number(n) || 0);
}

function fmtPct(val) {
  const num = Number(val) || 0;
  return `${num.toFixed(1)}%`;
}

function fmtBytes(bytes) {
  const b = Number(bytes) || 0;
  if (b >= 1024 * 1024) return `${(b / (1024 * 1024)).toFixed(2)} MB`;
  if (b >= 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${b} B`;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function safeHttpUrl(url) {
  const raw = String(url ?? "").trim();
  if (!raw) return "";
  try {
    const parsed = new URL(raw);
    return parsed.protocol === "https:" || parsed.protocol === "http:" ? parsed.href : "";
  } catch {
    return "";
  }
}

function packageUrl(slug) {
  return `${PORTAL_PACKAGES_BASE}/${encodeURIComponent(String(slug || ""))}`;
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

function rerenderSvgBlocks() {
  if (!state.data) return;
  renderChart();
  renderParticipationChart();
  renderRelationshipGraphSvg();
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
    rerenderSvgBlocks();
  });

  window.addEventListener("storage", (e) => {
    if (e.key === "color-scheme") {
      applyScheme(e.newValue);
      rerenderSvgBlocks();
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

/* --------------------------------------------------------------------------
 * Generic Sortable Table Helper (used by Bloque 5 & Bloque 7)
 * -------------------------------------------------------------------------- */
function attachSimpleSortableTable(tableId, tbodyId, statusId) {
  const table = document.getElementById(tableId);
  const tbody = document.getElementById(tbodyId);
  const statusEl = document.getElementById(statusId);
  if (!table || !tbody) return;

  table.addEventListener("click", (event) => {
    const button = event.target.closest('button[data-sort-btn="true"]');
    if (!button || !table.tHead?.contains(button)) return;
    const th = button.closest("th");
    if (!th) return;

    const prev = th.getAttribute("aria-sort");
    const direction = prev === "descending" ? "ascending" : "descending";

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
  });
}

/* --------------------------------------------------------------------------
 * BLOQUE 4: Quality Metrics
 * -------------------------------------------------------------------------- */
function renderQuality(data) {
  const q = data.quality;
  const section = document.getElementById("quality-section");
  if (!q || !section) return;

  const pill = document.getElementById("quality-summary-pill");
  if (pill) {
    pill.textContent = `${fmtInt(q.bundles_total)} paquetes · ${fmtInt(q.nodes_total)} conceptos`;
  }

  const pctOf = (num, den) => (den > 0 ? Math.min(100, (Number(num) / Number(den)) * 100) : 0);

  const hasVars = Number(q.variables_total) > 0;
  const dictNum = hasVars ? q.variables_documented : q.nodes_with_schema;
  const dictDen = hasVars ? q.variables_total : q.nodes_total;
  const dictSub = hasVars
    ? `${fmtInt(q.variables_documented)} de ${fmtInt(q.variables_total)} variables documentadas · ${fmtInt(q.nodes_with_schema)} recursos con esquema`
    : `${fmtInt(q.nodes_with_schema)} de ${fmtInt(q.nodes_total)} recursos con esquema`;

  const scoreItems = [
    {
      label: "Validación sin errores",
      pct: pctOf(q.bundles_validated_ok, q.bundles_total),
      meta: `${fmtInt(q.bundles_validated_ok)} de ${fmtInt(q.bundles_total)} paquetes · ${fmtInt(q.bundles_with_warnings)} advertencias`,
      tone: "fill-ok",
    },
    {
      label: "Licencia abierta explícita",
      pct: pctOf(q.bundles_with_explicit_license, q.bundles_total),
      meta: `${fmtInt(q.bundles_with_explicit_license)} de ${fmtInt(q.bundles_total)} paquetes · ${fmtInt(q.repos_with_license)}/${fmtInt(q.repos_tracked)} repositorios con licencia`,
      tone: "fill-ok",
    },
    {
      label: "Diccionario de variables",
      pct: pctOf(dictNum, dictDen),
      meta: dictSub,
      tone: "",
    },
    {
      label: "Descargas verificadas",
      pct: pctOf(q.nodes_with_download, q.nodes_total),
      meta: `${fmtInt(q.nodes_with_download)} de ${fmtInt(q.nodes_total)} recursos descargables · ${fmtInt(q.nodes_public_open)} públicos abiertos`,
      tone: "",
    },
    {
      label: "Perfiles observados y frescura",
      pct: pctOf(q.nodes_with_observed_profile, q.nodes_total),
      meta: `${fmtInt(q.nodes_with_observed_profile)} perfiles · ${fmtInt(q.nodes_drift_ok)} sin cambios inesperados · ${fmtInt(q.repos_active_90d)}/${fmtInt(q.repos_tracked)} repos activos 90d`,
      tone: "fill-warn",
    },
    {
      label: "Firmas digitales verificadas",
      pct: pctOf(q.nodes_verified_signature, q.nodes_total),
      meta: `${fmtInt(q.nodes_verified_signature)} de ${fmtInt(q.nodes_total)} recursos con firma criptográfica`,
      tone: q.nodes_verified_signature > 0 ? "fill-ok" : "fill-muted",
    },
  ];

  const scorecardEl = document.getElementById("quality-scorecard");
  if (scorecardEl) {
    scorecardEl.innerHTML = scoreItems
      .map(
        (item) => `
        <div class="score-card">
          <div class="score-card-top">
            <span class="score-card-label">${escapeHtml(item.label)}</span>
            <span class="score-card-pct">${fmtPct(item.pct)}</span>
          </div>
          <div class="progress-track" role="progressbar" aria-label="${escapeHtml(item.label)}" aria-valuenow="${Math.round(item.pct)}" aria-valuemin="0" aria-valuemax="100">
            <div class="progress-fill ${item.tone}" style="width: ${item.pct.toFixed(1)}%"></div>
          </div>
          <span class="score-card-meta">${escapeHtml(item.meta)}</span>
        </div>`
      )
      .join("");
  }

  const buckets = q.quality_score_buckets || [];
  const totalBucketNodes = buckets.reduce((acc, b) => acc + (Number(b.nodes) || 0), 0);
  const bucketsTotalEl = document.getElementById("quality-buckets-total");
  if (bucketsTotalEl) {
    bucketsTotalEl.textContent = `${fmtInt(totalBucketNodes)} recursos evaluados`;
  }

  const barEl = document.getElementById("quality-stacked-bar");
  const legendEl = document.getElementById("quality-buckets-legend");
  if (barEl && legendEl) {
    barEl.innerHTML = buckets
      .filter((b) => Number(b.nodes) > 0)
      .map((b) => {
        const w = totalBucketNodes > 0 ? (Number(b.nodes) / totalBucketNodes) * 100 : 0;
        return `<span class="stacked-seg bucket-s${Number(b.score)}" style="width: ${w.toFixed(2)}%" title="${escapeHtml(b.label)}: ${fmtInt(b.nodes)} (${fmtPct(w)})"></span>`;
      })
      .join("");

    legendEl.innerHTML = buckets
      .map((b) => {
        const pct = totalBucketNodes > 0 ? (Number(b.nodes) / totalBucketNodes) * 100 : 0;
        return `
          <span class="legend-chip">
            <span class="swatch bucket-s${Number(b.score)}" aria-hidden="true"></span>
            <span>${escapeHtml(b.label)}</span>
            <strong>${fmtInt(b.nodes)}</strong>
            <span class="muted-note">(${fmtPct(pct)})</span>
          </span>`;
      })
      .join("");
  }

  const licEl = document.getElementById("quality-licenses");
  if (licEl) {
    licEl.innerHTML = (q.licenses_distribution || [])
      .map(
        (l) => `
        <span class="license-pill">
          <strong>${escapeHtml(l.license)}</strong>
          <span class="license-pill-count">${fmtInt(l.bundles)} paquetes (${fmtPct(l.pct)})</span>
        </span>`
      )
      .join("");
  }
}

/* --------------------------------------------------------------------------
 * BLOQUE 5: Package Participation
 * -------------------------------------------------------------------------- */
function getPartMetricValue(item, metricKey) {
  return Number(item?.[metricKey]) || 0;
}

function getPartMetricShare(item, metricKey, total) {
  const meta = PARTICIPATION_METRICS[metricKey] || PARTICIPATION_METRICS.nodes;
  if (meta.shareKey && typeof item[meta.shareKey] === "number" && total > 0) {
    return item[meta.shareKey];
  }
  return total > 0 ? (getPartMetricValue(item, metricKey) / total) * 100 : 0;
}

function fmtPartValue(val, metricKey) {
  const meta = PARTICIPATION_METRICS[metricKey] || PARTICIPATION_METRICS.nodes;
  if (meta.isBytes) return fmtBytes(val);
  return fmtInt(val);
}

function renderParticipationChart() {
  const p = state.data?.package_participation;
  const svg = document.getElementById("participation-chart");
  if (!p || !svg) return;

  const metricKey = state.partMetric;
  const meta = PARTICIPATION_METRICS[metricKey] || PARTICIPATION_METRICS.nodes;
  const items = p.items || [];
  const total = items.reduce((acc, it) => acc + getPartMetricValue(it, metricKey), 0);

  const sorted = [...items].sort(
    (a, b) =>
      getPartMetricValue(b, metricKey) - getPartMetricValue(a, metricKey) ||
      COLLATOR.compare(a.bundle_slug, b.bundle_slug)
  );
  const top12 = sorted.slice(0, 12);
  const maxVal = Math.max(1, ...top12.map((it) => getPartMetricValue(it, metricKey)));

  // Concentration KPIs
  const kpisEl = document.getElementById("participation-kpis");
  if (kpisEl) {
    const top5Sum = sorted.slice(0, 5).reduce((acc, it) => acc + getPartMetricValue(it, metricKey), 0);
    const top5Pct = total > 0 ? (top5Sum / total) * 100 : 0;
    const localCount = items.filter((it) => it.kind === "local").length;
    const fedCount = items.length - localCount;
    const nonZeroCount = items.filter((it) => getPartMetricValue(it, metricKey) > 0).length;

    kpisEl.innerHTML = `
      <div class="mini-kpi">
        <span class="mini-kpi-label">Total · ${escapeHtml(meta.label)}</span>
        <strong class="mini-kpi-val">${escapeHtml(fmtPartValue(total, metricKey))}</strong>
        <span class="mini-kpi-sub">${fmtInt(nonZeroCount)} de ${fmtInt(items.length)} paquetes con aporte</span>
      </div>
      <div class="mini-kpi">
        <span class="mini-kpi-label">Concentración Top 5</span>
        <strong class="mini-kpi-val">${fmtPct(top5Pct)}</strong>
        <span class="mini-kpi-sub">${escapeHtml(fmtPartValue(top5Sum, metricKey))} en los 5 principales</span>
      </div>
      <div class="mini-kpi">
        <span class="mini-kpi-label">Composición de paquetes</span>
        <strong class="mini-kpi-val">${fmtInt(fedCount)} fed. · ${fmtInt(localCount)} loc.</strong>
        <span class="mini-kpi-sub">${fmtInt(items.length)} paquetes activos en catálogo</span>
      </div>
      <div class="mini-kpi">
        <span class="mini-kpi-label">Paquete líder</span>
        <strong class="mini-kpi-val">${escapeHtml(sorted[0]?.bundle_slug || "—")}</strong>
        <span class="mini-kpi-sub">${sorted[0] ? `${escapeHtml(fmtPartValue(getPartMetricValue(sorted[0], metricKey), metricKey))} (${fmtPct(getPartMetricShare(sorted[0], metricKey, total))})` : "Sin datos"}</span>
      </div>
    `;
  }

  const primaryColor = resolveCssColor("--primary", "#1a4d7a");
  const fedColor = resolveCssColor("--accent-views", "#007934");
  const trackColor = resolveCssColor("--border-subtle", "#e7ecf1");
  const textColor = resolveCssColor("--text-main", "#1a2332");
  const mutedColor = resolveCssColor("--text-muted", "#526071");

  const W = 880;
  const rowH = 30;
  const padT = 14;
  const padB = 14;
  const labelW = 235;
  const valueW = 145;
  const barMaxW = W - labelW - valueW - 24;
  const H = padT + padB + Math.max(1, top12.length) * rowH;

  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);

  const parts = [`<title>Top 12 paquetes por ${escapeHtml(meta.label)}</title>`];
  top12.forEach((it, idx) => {
    const val = getPartMetricValue(it, metricKey);
    const share = getPartMetricShare(it, metricKey, total);
    const y = padT + idx * rowH;
    const barW = val > 0 ? Math.max(4, (val / maxVal) * barMaxW) : 2;
    const fill = it.kind === "local" ? primaryColor : fedColor;
    const shortTitle = it.title.length > 30 ? `${it.title.slice(0, 29)}…` : it.title;
    const href = packageUrl(it.bundle_slug);

    parts.push(
      `<a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">` +
        `<text x="${labelW - 10}" y="${y + 18}" text-anchor="end" font-size="11.5" font-weight="600" fill="${textColor}" font-family="Lato, system-ui, sans-serif">${escapeHtml(shortTitle)}</text>` +
        `<rect x="${labelW}" y="${y + 6}" width="${barMaxW}" height="15" rx="2" fill="${trackColor}" />` +
        `<rect x="${labelW}" y="${y + 6}" width="${barW.toFixed(1)}" height="15" rx="2" fill="${fill}" fill-opacity="0.9"><title>${escapeHtml(it.title)}: ${escapeHtml(fmtPartValue(val, metricKey))} (${fmtPct(share)})</title></rect>` +
        `<text x="${labelW + barMaxW + 10}" y="${y + 18}" text-anchor="start" font-size="11" fill="${mutedColor}" font-family="Lato, system-ui, sans-serif">${escapeHtml(fmtPartValue(val, metricKey))} (${fmtPct(share)})</text>` +
      `</a>`
    );
  });

  svg.innerHTML = parts.join("");
}

function buildParticipationTable() {
  const p = state.data?.package_participation;
  const tbody = document.getElementById("participation-tbody");
  const countPill = document.getElementById("participation-count");
  if (!p || !tbody) return;

  const items = p.items || [];
  if (countPill) {
    countPill.textContent = `${fmtInt(items.length)} paquetes`;
  }

  const metricKey = state.partMetric;
  const total = items.reduce((acc, it) => acc + getPartMetricValue(it, metricKey), 0);
  const sorted = [...items].sort(
    (a, b) =>
      getPartMetricValue(b, metricKey) - getPartMetricValue(a, metricKey) ||
      COLLATOR.compare(a.bundle_slug, b.bundle_slug)
  );

  tbody.innerHTML = "";
  for (const it of sorted) {
    const tr = document.createElement("tr");
    tr.dataset.search = `${it.bundle_slug} ${it.title} ${it.publisher} ${it.curator} ${it.kind}`.toLowerCase();

    const tdPkg = document.createElement("td");
    tdPkg.dataset.value = it.title;
    const a = document.createElement("a");
    a.href = packageUrl(it.bundle_slug);
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.className = "repo-link";
    a.textContent = it.bundle_slug;
    const titleSpan = document.createElement("div");
    titleSpan.className = "muted-note";
    titleSpan.textContent = it.title;
    tdPkg.append(a, titleSpan);

    const tdKind = document.createElement("td");
    const kindLabel = it.kind === "local" ? "Local" : "Federado";
    tdKind.dataset.value = kindLabel;
    const badge = document.createElement("span");
    badge.className = `badge ${it.kind === "local" ? "" : "badge-pages"}`;
    badge.textContent = kindLabel;
    tdKind.appendChild(badge);

    const makeNumTd = (val, text) => {
      const td = document.createElement("td");
      td.className = "num-col";
      td.dataset.value = String(val);
      td.textContent = text;
      return td;
    };

    const share = getPartMetricShare(it, metricKey, total);
    const tdShare = document.createElement("td");
    tdShare.className = "num-col";
    tdShare.dataset.value = String(share.toFixed(4));
    tdShare.innerHTML = `<span class="share-cell"><span class="share-mini-track" aria-hidden="true"><span class="share-mini-fill" style="width:${Math.min(100, share).toFixed(1)}%"></span></span><span>${fmtPct(share)}</span></span>`;

    tr.append(
      tdPkg,
      tdKind,
      makeNumTd(it.nodes, fmtInt(it.nodes)),
      makeNumTd(it.datasets, fmtInt(it.datasets)),
      makeNumTd(it.variables, fmtInt(it.variables)),
      makeNumTd(it.views, fmtInt(it.views)),
      makeNumTd(it.effective_rows, fmtInt(it.effective_rows)),
      makeNumTd(it.byte_size, fmtBytes(it.byte_size)),
      tdShare
    );
    tbody.appendChild(tr);
  }
  applyParticipationFilter();
}

function applyParticipationFilter() {
  const tbody = document.getElementById("participation-tbody");
  const noteEl = document.getElementById("participation-filter-note");
  if (!tbody) return;

  const q = state.partSearch.trim().toLowerCase();
  let visible = 0;
  const total = tbody.rows.length;
  for (const row of tbody.rows) {
    const show = !q || (row.dataset.search || "").includes(q);
    row.hidden = !show;
    if (show) visible += 1;
  }
  if (noteEl) {
    noteEl.textContent = `Mostrando ${fmtInt(visible)} de ${fmtInt(total)} paquetes`;
  }
}

function renderParticipation(data) {
  if (!data?.package_participation) return;
  renderParticipationChart();
  buildParticipationTable();
}

/* --------------------------------------------------------------------------
 * BLOQUE 6: Interactive Package & Entity Relationship Graph (Pure Inline SVG)
 * -------------------------------------------------------------------------- */
function getFilteredGraph() {
  const g = state.data?.relationship_graph;
  if (!g) return { nodes: [], edges: [], nodeById: new Map(), bridgingByKey: new Map() };

  const bridgingByKey = new Map();
  for (const b of g.bridging_entities || []) {
    bridgingByKey.set(b.classification_key, b);
  }

  const edges = (g.edges || []).filter((e) => {
    const hasShared = (e.shared_classifications || []).length > 0 || (e.join_pairs || 0) > 0;
    const hasDirect = (e.direct_links || 0) > 0;
    if (state.graphMode === "shared" && !hasShared) return false;
    if (state.graphMode === "direct" && !hasDirect) return false;
    if (state.graphEntity !== "all") {
      if (!(e.shared_classifications || []).includes(state.graphEntity)) return false;
    }
    return true;
  });

  const activeIds = new Set();
  for (const e of edges) {
    activeIds.add(e.source);
    activeIds.add(e.target);
  }

  const allNodes = g.nodes || [];
  const filteredNodes = allNodes.filter((n) => activeIds.has(n.id));
  const degreeMap = new Map();
  for (const e of edges) {
    degreeMap.set(e.source, (degreeMap.get(e.source) || 0) + 1);
    degreeMap.set(e.target, (degreeMap.get(e.target) || 0) + 1);
  }

  const nodes = filteredNodes
    .map((n) => ({ ...n, activeDegree: degreeMap.get(n.id) || 0 }))
    .sort((a, b) => b.activeDegree - a.activeDegree || COLLATOR.compare(a.id, b.id));

  const nodeById = new Map(nodes.map((n) => [n.id, n]));
  return { nodes, edges, nodeById, bridgingByKey };
}

function renderGraphInspector(filtered) {
  const inspector = document.getElementById("graph-inspector");
  if (!inspector) return;

  const selectedId = state.graphSelectedNode;
  if (!selectedId || !filtered.nodeById.has(selectedId)) {
    const topHub = filtered.nodes[0];
    inspector.innerHTML = `
      <div class="inspector-empty">
        <p style="margin:0 0 0.5rem"><strong>Explorador de relaciones</strong></p>
        <p style="margin:0 0 0.65rem">Haz clic o pulsa Enter sobre cualquier paquete en el grafo para destacar su red directa y consultar las entidades compartidas.</p>
        ${
          topHub
            ? `<p style="margin:0">Nodo central actual: <strong>${escapeHtml(topHub.id)}</strong> (${fmtInt(topHub.activeDegree)} conexiones visibles).</p>`
            : `<p style="margin:0">No hay conexiones visibles para el filtro actual.</p>`
        }
      </div>`;
    return;
  }

  const node = filtered.nodeById.get(selectedId);
  const neighbors = [];
  for (const e of filtered.edges) {
    if (e.source === selectedId || e.target === selectedId) {
      const peerId = e.source === selectedId ? e.target : e.source;
      const peer = filtered.nodeById.get(peerId);
      if (peer) {
        neighbors.push({ peer, edge: e });
      }
    }
  }
  neighbors.sort((a, b) => b.edge.weight - a.edge.weight || COLLATOR.compare(a.peer.id, b.peer.id));

  const kindLabel = node.kind === "local" ? "Local" : "Federado";
  const neighborHtml = neighbors
    .map(({ peer, edge }) => {
      const clsNames = (edge.shared_classifications || []).map(
        (k) => filtered.bridgingByKey.get(k)?.label || k
      );
      const parts = [];
      if (edge.direct_links > 0) parts.push(`${fmtInt(edge.direct_links)} enlaces directos`);
      if (clsNames.length > 0) parts.push(clsNames.slice(0, 2).join(", "));
      return `
        <button type="button" class="neighbor-btn" data-focus-node="${escapeHtml(peer.id)}">
          <span class="neighbor-row-top">
            <span>${escapeHtml(peer.id)}</span>
            <span>peso ${fmtInt(edge.weight)}</span>
          </span>
          <span class="neighbor-meta">${escapeHtml(parts.join(" · ") || "Conexión semántica")}</span>
        </button>`;
    })
    .join("");

  inspector.innerHTML = `
    <div class="inspector-header">
      <div>
        <h3 class="inspector-title">${escapeHtml(node.label)}</h3>
        <div class="inspector-meta">
          <span class="badge ${node.kind === "local" ? "" : "badge-pages"}">${kindLabel}</span>
          <span>${fmtInt(neighbors.length)} conexiones</span>
          <span>${fmtInt(node.node_count)} conceptos</span>
        </div>
      </div>
      <button type="button" id="btn-clear-graph-node" class="export-btn" title="Limpiar selección">✕</button>
    </div>
    ${
      node.publisher
        ? `<div class="inspector-meta"><span>Institución: <strong>${escapeHtml(node.publisher)}</strong></span></div>`
        : ""
    }
    <div>
      <a href="${escapeHtml(packageUrl(node.id))}" class="btn-link" target="_blank" rel="noopener noreferrer">
        Ver paquete en Datos Bolivia ↗
      </a>
    </div>
    <div>
      <div class="sub-heading" style="margin-bottom:0.4rem">Paquetes conectados (${fmtInt(neighbors.length)})</div>
      <div class="inspector-neighbors">${neighborHtml}</div>
    </div>
  `;

  inspector.querySelector("#btn-clear-graph-node")?.addEventListener("click", () => {
    state.graphSelectedNode = null;
    renderRelationshipGraphSvg();
  });

  inspector.querySelectorAll("[data-focus-node]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.graphSelectedNode = btn.dataset.focusNode || null;
      renderRelationshipGraphSvg();
    });
  });
}

function renderRelationshipGraphSvg() {
  const g = state.data?.relationship_graph;
  const svg = document.getElementById("relationship-graph-svg");
  const statsPill = document.getElementById("graph-stats-pill");
  if (!g || !svg) return;

  const filtered = getFilteredGraph();
  if (state.graphSelectedNode && !filtered.nodeById.has(state.graphSelectedNode)) {
    state.graphSelectedNode = null;
  }

  if (statsPill) {
    statsPill.textContent = `${fmtInt(filtered.nodes.length)} de ${fmtInt(g.stats?.total_bundles || filtered.nodes.length)} paquetes · ${fmtInt(filtered.edges.length)} conexiones`;
  }

  const W = 760;
  const H = 520;
  const cx = W / 2;
  const cy = H / 2;

  const localColor = resolveCssColor("--primary", "#1a4d7a");
  const fedColor = resolveCssColor("--accent-views", "#007934");
  const directStroke = resolveCssColor("--primary", "#1a4d7a");
  const sharedStroke = resolveCssColor("--accent-clones", "#b45309");
  const textColor = resolveCssColor("--text-main", "#1a2332");
  const bgSheet = resolveCssColor("--bg-sheet", "#ffffff");

  if (filtered.nodes.length === 0) {
    svg.innerHTML = `<text x="${cx}" y="${cy}" text-anchor="middle" font-size="13" fill="${textColor}" font-family="Lato, system-ui, sans-serif">No hay conexiones para el filtro seleccionado.</text>`;
    renderGraphInspector(filtered);
    return;
  }

  // Deterministic hub-and-spoke / concentric ring layout
  const pos = new Map();
  const n = filtered.nodes.length;
  if (n === 1) {
    pos.set(filtered.nodes[0].id, { x: cx, y: cy });
  } else {
    // Place #1 hub at center; inner ring up to 8 high-degree nodes; outer ring for remainder
    const hub = filtered.nodes[0];
    pos.set(hub.id, { x: cx, y: cy });

    const rest = filtered.nodes.slice(1);
    const innerCount = rest.length > 10 ? Math.min(8, Math.ceil(rest.length * 0.32)) : rest.length;
    const inner = rest.slice(0, innerCount);
    const outer = rest.slice(innerCount);

    const rInner = outer.length > 0 ? 128 : 185;
    const rOuter = 222;

    inner.forEach((nd, i) => {
      const angle = (2 * Math.PI * i) / inner.length - Math.PI / 2;
      pos.set(nd.id, {
        x: cx + rInner * Math.cos(angle) * 1.18,
        y: cy + rInner * Math.sin(angle) * 0.92,
      });
    });

    outer.forEach((nd, i) => {
      const angle = (2 * Math.PI * i) / outer.length - Math.PI / 2 + Math.PI / Math.max(2, outer.length);
      pos.set(nd.id, {
        x: cx + rOuter * Math.cos(angle) * 1.32,
        y: cy + rOuter * Math.sin(angle) * 0.95,
      });
    });
  }

  const sel = state.graphSelectedNode;
  const egoSet = new Set();
  if (sel) {
    egoSet.add(sel);
    for (const e of filtered.edges) {
      if (e.source === sel) egoSet.add(e.target);
      if (e.target === sel) egoSet.add(e.source);
    }
  }

  const parts = [
    `<title>Red de relaciones entre paquetes del catálogo Datos Bolivia</title>`,
    `<rect x="0" y="0" width="${W}" height="${H}" fill="transparent" data-graph-bg="true" />`,
  ];

  // Edges
  for (const e of filtered.edges) {
    const p1 = pos.get(e.source);
    const p2 = pos.get(e.target);
    if (!p1 || !p2) continue;
    const isDirect = (e.direct_links || 0) > 0;
    const isEgo = !sel || e.source === sel || e.target === sel;
    const opacity = sel ? (isEgo ? 0.85 : 0.08) : 0.38;
    const strokeW = Math.min(4, 1 + Math.log2(1 + (e.weight || 1)) * 0.65);
    const stroke = isDirect ? directStroke : sharedStroke;
    const dash = isDirect ? "" : ' stroke-dasharray="4 3"';

    parts.push(
      `<line x1="${p1.x.toFixed(1)}" y1="${p1.y.toFixed(1)}" x2="${p2.x.toFixed(1)}" y2="${p2.y.toFixed(1)}" stroke="${stroke}" stroke-width="${strokeW.toFixed(1)}" stroke-opacity="${opacity}"${dash}><title>${escapeHtml(e.source)} ↔ ${escapeHtml(e.target)} (peso ${fmtInt(e.weight)})</title></line>`
    );
  }

  // Nodes
  for (const nd of filtered.nodes) {
    const p = pos.get(nd.id);
    if (!p) continue;
    const isSelected = sel === nd.id;
    const isEgo = !sel || egoSet.has(nd.id);
    const radius = Math.min(18, Math.max(7, 6 + Math.sqrt(nd.activeDegree) * 2.5));
    const fill = nd.kind === "local" ? localColor : fedColor;
    const opacity = isEgo ? 1 : 0.22;
    const showLabel = isSelected || nd.activeDegree >= 5 || filtered.nodes.length <= 16 || (sel && isEgo);

    parts.push(
      `<g class="graph-node" tabindex="0" role="button" data-node-id="${escapeHtml(nd.id)}" aria-label="${escapeHtml(nd.label)}, ${fmtInt(nd.activeDegree)} conexiones" aria-pressed="${isSelected ? "true" : "false"}" opacity="${opacity}">` +
        `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${radius.toFixed(1)}" fill="${fill}" stroke="${isSelected ? textColor : bgSheet}" stroke-width="${isSelected ? 2.8 : 1.8}"><title>${escapeHtml(nd.label)} (${fmtInt(nd.activeDegree)} conexiones)</title></circle>` +
        (showLabel
          ? `<text x="${p.x.toFixed(1)}" y="${(p.y + radius + 12).toFixed(1)}" text-anchor="middle" font-size="${isSelected ? "11" : "10"}" font-weight="${isSelected ? "700" : "600"}" fill="${textColor}" font-family="Lato, system-ui, sans-serif">${escapeHtml(nd.id)}</text>`
          : "") +
      `</g>`
    );
  }

  svg.innerHTML = parts.join("");

  svg.querySelector('[data-graph-bg="true"]')?.addEventListener("click", () => {
    if (state.graphSelectedNode) {
      state.graphSelectedNode = null;
      renderRelationshipGraphSvg();
    }
  });

  svg.querySelectorAll(".graph-node").forEach((nodeEl) => {
    const activate = () => {
      const id = nodeEl.dataset.nodeId || null;
      state.graphSelectedNode = state.graphSelectedNode === id ? null : id;
      renderRelationshipGraphSvg();
    };
    nodeEl.addEventListener("click", (ev) => {
      ev.stopPropagation();
      activate();
    });
    nodeEl.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        activate();
      }
    });
  });

  renderGraphInspector(filtered);
}

function renderRelationshipGraph(data) {
  const g = data?.relationship_graph;
  if (!g) return;

  const select = document.getElementById("graph-entity-filter");
  const strip = document.getElementById("graph-bridging-strip");
  const entities = g.bridging_entities || [];

  if (select) {
    select.innerHTML = `<option value="all">Todas las entidades puente (${fmtInt(entities.length)})</option>`;
    for (const ent of entities) {
      const opt = document.createElement("option");
      opt.value = ent.classification_key;
      opt.textContent = `${ent.label} (${fmtInt(ent.bundle_count)} paquetes)`;
      select.appendChild(opt);
    }
    select.value = state.graphEntity;
  }

  if (strip) {
    strip.innerHTML = entities
      .slice(0, 8)
      .map(
        (ent) => `
        <button type="button" class="bridging-btn" data-bridge-key="${escapeHtml(ent.classification_key)}" aria-pressed="${state.graphEntity === ent.classification_key ? "true" : "false"}">
          <span>${escapeHtml(ent.label)}</span>
          <span class="muted-note">· ${fmtInt(ent.bundle_count)} paquetes</span>
        </button>`
      )
      .join("");

    strip.querySelectorAll("[data-bridge-key]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.bridgeKey || "all";
        state.graphEntity = state.graphEntity === key ? "all" : key;
        if (select) select.value = state.graphEntity;
        strip.querySelectorAll("[data-bridge-key]").forEach((b) => {
          b.setAttribute("aria-pressed", String(b.dataset.bridgeKey === state.graphEntity));
        });
        renderRelationshipGraphSvg();
      });
    });
  }

  renderRelationshipGraphSvg();
}

/* --------------------------------------------------------------------------
 * BLOQUE 7: Publishers, Curators & Repository Owners
 * -------------------------------------------------------------------------- */
function renderInstitutions(data) {
  const inst = data?.institutions_and_authors;
  if (!inst) return;

  const pill = document.getElementById("institutions-summary-pill");
  if (pill) {
    const t = inst.totals || {};
    pill.textContent = `${fmtInt(t.unique_publishers)} publicadoras · ${fmtInt(t.unique_curators)} curadores · ${fmtInt(t.unique_repo_owners)} propietarios`;
  }

  const tab = state.instTab;
  const panel = document.getElementById("inst-panel");
  const barsEl = document.getElementById("inst-bars");
  const thead = document.getElementById("inst-thead");
  const tbody = document.getElementById("inst-tbody");
  if (!barsEl || !thead || !tbody) return;

  const activeTabBtn = document.querySelector(`[data-inst-tab="${tab}"]`);
  if (panel && activeTabBtn) {
    panel.setAttribute("aria-labelledby", activeTabBtn.id);
  }

  if (tab === "repo_owners") {
    const owners = inst.repo_owners || [];
    const maxRepos = Math.max(1, ...owners.map((o) => Number(o.repos_count) || 0));

    barsEl.innerHTML = owners
      .slice(0, 10)
      .map((o) => {
        const pct = ((Number(o.repos_count) || 0) / maxRepos) * 100;
        return `
          <div class="inst-bar-row">
            <span class="inst-bar-name">${escapeHtml(o.owner)}</span>
            <div class="inst-bar-track"><div class="inst-bar-fill" style="width:${pct.toFixed(1)}%"></div></div>
            <span class="inst-bar-val">${fmtInt(o.repos_count)} repos · ${fmtInt(o.stars_sum)} ★</span>
          </div>`;
      })
      .join("");

    thead.innerHTML = `
      <tr>
        <th scope="col" data-type="string"><button type="button" data-sort-btn="true">Propietario <span class="sort-indicator" aria-hidden="true"></span></button></th>
        <th scope="col" data-type="number" class="num-col" aria-sort="descending"><button type="button" data-sort-btn="true">Repositorios <span class="sort-indicator" aria-hidden="true"></span></button></th>
        <th scope="col" data-type="number" class="num-col"><button type="button" data-sort-btn="true">Estrellas <span class="sort-indicator" aria-hidden="true"></span></button></th>
        <th scope="col" data-type="number" class="num-col"><button type="button" data-sort-btn="true">Forks <span class="sort-indicator" aria-hidden="true"></span></button></th>
        <th scope="col" data-type="number" class="num-col"><button type="button" data-sort-btn="true">Descargas releases <span class="sort-indicator" aria-hidden="true"></span></button></th>
        <th scope="col" data-type="number" class="num-col"><button type="button" data-sort-btn="true">Actores externos <span class="sort-indicator" aria-hidden="true"></span></button></th>
      </tr>`;

    tbody.innerHTML = "";
    for (const o of owners) {
      const tr = document.createElement("tr");
      const tdOwner = document.createElement("td");
      tdOwner.dataset.value = o.owner;
      const safeUrl = safeHttpUrl(o.url);
      if (safeUrl) {
        const a = document.createElement("a");
        a.href = safeUrl;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.className = "repo-link";
        a.textContent = o.owner;
        tdOwner.appendChild(a);
      } else {
        tdOwner.textContent = o.owner;
      }

      const numCell = (v) => {
        const td = document.createElement("td");
        td.className = "num-col";
        td.dataset.value = String(v);
        td.textContent = fmtInt(v);
        return td;
      };

      tr.append(
        tdOwner,
        numCell(o.repos_count),
        numCell(o.stars_sum),
        numCell(o.forks_sum),
        numCell(o.release_downloads_sum),
        numCell(o.unique_external_actors)
      );
      tbody.appendChild(tr);
    }
    return;
  }

  const rows = tab === "curators" ? inst.curators || [] : inst.publishers || [];
  const maxBundles = Math.max(1, ...rows.map((r) => Number(r.bundles_count) || 0));

  barsEl.innerHTML = rows
    .slice(0, 10)
    .map((r) => {
      const pct = ((Number(r.bundles_count) || 0) / maxBundles) * 100;
      return `
        <div class="inst-bar-row">
          <span class="inst-bar-name" title="${escapeHtml(r.name)}">${escapeHtml(r.name)}</span>
          <div class="inst-bar-track"><div class="inst-bar-fill" style="width:${pct.toFixed(1)}%"></div></div>
          <span class="inst-bar-val">${fmtInt(r.bundles_count)} paq. · ${fmtInt(r.nodes_count)} conceptos</span>
        </div>`;
    })
    .join("");

  const entityColLabel = tab === "curators" ? "Curador / Autor" : "Institución publicadora";
  thead.innerHTML = `
    <tr>
      <th scope="col" data-type="string"><button type="button" data-sort-btn="true">${entityColLabel} <span class="sort-indicator" aria-hidden="true"></span></button></th>
      <th scope="col" data-type="number" class="num-col" aria-sort="descending"><button type="button" data-sort-btn="true">Paquetes <span class="sort-indicator" aria-hidden="true"></span></button></th>
      <th scope="col" data-type="number" class="num-col"><button type="button" data-sort-btn="true">Conceptos <span class="sort-indicator" aria-hidden="true"></span></button></th>
      <th scope="col" data-type="number" class="num-col"><button type="button" data-sort-btn="true">Datasets <span class="sort-indicator" aria-hidden="true"></span></button></th>
      <th scope="col" data-type="number" class="num-col"><button type="button" data-sort-btn="true">Variables <span class="sort-indicator" aria-hidden="true"></span></button></th>
      <th scope="col" data-type="number" class="num-col"><button type="button" data-sort-btn="true">Filas obs. <span class="sort-indicator" aria-hidden="true"></span></button></th>
      <th scope="col" data-type="string">Paquetes vinculados</th>
    </tr>`;

  tbody.innerHTML = "";
  for (const r of rows) {
    const tr = document.createElement("tr");

    const tdName = document.createElement("td");
    tdName.dataset.value = r.name;
    const safeUrl = safeHttpUrl(r.uri);
    if (safeUrl) {
      const a = document.createElement("a");
      a.href = safeUrl;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.className = "repo-link";
      a.textContent = r.name;
      tdName.appendChild(a);
    } else {
      tdName.textContent = r.name;
    }

    const numCell = (v) => {
      const td = document.createElement("td");
      td.className = "num-col";
      td.dataset.value = String(v);
      td.textContent = fmtInt(v);
      return td;
    };

    const tdChips = document.createElement("td");
    const slugs = r.bundle_slugs || [];
    tdChips.dataset.value = slugs.join(" ");
    const wrap = document.createElement("div");
    wrap.className = "pkg-chips";
    slugs.slice(0, 4).forEach((slug) => {
      const chip = document.createElement("a");
      chip.href = packageUrl(slug);
      chip.target = "_blank";
      chip.rel = "noopener noreferrer";
      chip.className = "pkg-chip";
      chip.textContent = slug;
      wrap.appendChild(chip);
    });
    if (slugs.length > 4) {
      const more = document.createElement("span");
      more.className = "pkg-chip pkg-chip-more";
      more.textContent = `+${fmtInt(slugs.length - 4)} más`;
      wrap.appendChild(more);
    }
    tdChips.appendChild(wrap);

    tr.append(
      tdName,
      numCell(r.bundles_count),
      numCell(r.nodes_count),
      numCell(r.datasets_count),
      numCell(r.variables_count),
      numCell(r.effective_rows),
      tdChips
    );
    tbody.appendChild(tr);
  }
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

  // Bloque 5: Participation metric switcher & search
  document.querySelectorAll("[data-part-metric]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.partMetric = btn.dataset.partMetric || "nodes";
      document.querySelectorAll("[data-part-metric]").forEach((b) => {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      renderParticipation(state.data);
    });
  });

  document.getElementById("participation-search")?.addEventListener("input", (e) => {
    state.partSearch = e.target.value || "";
    applyParticipationFilter();
  });

  // Bloque 6: Relationship graph filters
  document.querySelectorAll("[data-graph-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.graphMode = btn.dataset.graphMode || "all";
      document.querySelectorAll("[data-graph-mode]").forEach((b) => {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      renderRelationshipGraphSvg();
    });
  });

  document.getElementById("graph-entity-filter")?.addEventListener("change", (e) => {
    state.graphEntity = e.target.value || "all";
    document.querySelectorAll("[data-bridge-key]").forEach((b) => {
      b.setAttribute("aria-pressed", String(b.dataset.bridgeKey === state.graphEntity));
    });
    renderRelationshipGraphSvg();
  });

  // Bloque 7: Institutions ARIA tablist with arrow-key support
  const instTabs = [...document.querySelectorAll("[data-inst-tab]")];
  const activateInstTab = (tabBtn, moveFocus = false) => {
    state.instTab = tabBtn.dataset.instTab || "publishers";
    instTabs.forEach((b) => {
      const selected = b === tabBtn;
      b.setAttribute("aria-selected", String(selected));
      b.tabIndex = selected ? 0 : -1;
    });
    if (moveFocus) tabBtn.focus();
    renderInstitutions(state.data);
  };

  instTabs.forEach((btn, idx) => {
    btn.addEventListener("click", () => activateInstTab(btn, false));
    btn.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") {
        e.preventDefault();
        activateInstTab(instTabs[(idx + 1) % instTabs.length], true);
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        activateInstTab(instTabs[(idx - 1 + instTabs.length) % instTabs.length], true);
      } else if (e.key === "Home") {
        e.preventDefault();
        activateInstTab(instTabs[0], true);
      } else if (e.key === "End") {
        e.preventDefault();
        activateInstTab(instTabs[instTabs.length - 1], true);
      }
    });
  });
}

async function init() {
  setupThemeToggle();
  setupControls();
  setupSortableTable();
  attachSimpleSortableTable("participation-table", "participation-tbody", "participation-table-status");
  attachSimpleSortableTable("inst-table", "inst-tbody", "inst-table-status");

  const res = await fetch("./data/metrics.json", { cache: "no-cache" });
  if (!res.ok) {
    throw new Error(`No se pudo cargar data/metrics.json (HTTP ${res.status})`);
  }
  state.data = await res.json();
  renderSummary(state.data);
  renderChart();
  buildReposTable(state.data.repositories || []);
  renderHealth(state.data);
  renderQuality(state.data);
  renderParticipation(state.data);
  renderRelationshipGraph(state.data);
  renderInstitutions(state.data);
}

init().catch((err) => {
  console.error(err);
  const badge = document.getElementById("snapshot-badge");
  if (badge) badge.textContent = "Error al cargar datos";
});
