const state = {
  config: null,
  analysis: null,
  selectedWound: null,
  selectedLayer: "draw1",
  windowData: null,
};

const elements = {
  tpbPath: document.getElementById("tpb-path"),
  sampleList: document.getElementById("sample-tpbs"),
  statusPill: document.getElementById("status-pill"),
  analyzeBtn: document.getElementById("analyze-btn"),
  sampleBtn: document.getElementById("sample-btn"),
  downloadJsonBtn: document.getElementById("download-json-btn"),
  downloadCsvBtn: document.getElementById("download-csv-btn"),
  radiusInput: document.getElementById("radius-input"),
  summaryGrid: document.getElementById("summary-grid"),
  degreeStats: document.getElementById("degree-stats"),
  typeStats: document.getElementById("type-stats"),
  envStats: document.getElementById("env-stats"),
  tableBody: document.getElementById("wound-table-body"),
  detailCard: document.getElementById("detail-card"),
  detailJson: document.getElementById("detail-json"),
  filterInput: document.getElementById("filter-input"),
  timelineCanvas: document.getElementById("timeline-canvas"),
  heatmapCanvas: document.getElementById("heatmap-canvas"),
  layerTabs: document.getElementById("layer-tabs"),
};

function setStatus(text, tone = "idle") {
  elements.statusPill.textContent = text;
  elements.statusPill.dataset.tone = tone;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json();
  if (!response.ok || payload.error) {
    throw new Error(payload.error || `Request failed: ${response.status}`);
  }
  return payload;
}

function downloadUrl(kind) {
  if (!state.analysis) {
    return "";
  }
  const params = new URLSearchParams({ tpb_path: state.analysis.file.tpb });
  return `/api/export/${kind}?${params.toString()}`;
}

function renderSamples(samples) {
  elements.sampleList.innerHTML = samples
    .map((sample) => `<option value="${escapeHtml(sample)}"></option>`)
    .join("");
}

function renderSummary(file) {
  const cards = [
    ["文件名", file.name],
    ["设备编号", file.device_num],
    ["PT 数据", file.is_pt ? "是" : "否"],
    ["数据块数", file.block_count],
    ["逻辑步数", file.logical_step_count],
    ["命中伤损", file.embedded_wound_count],
  ];
  elements.summaryGrid.classList.remove("empty-state");
  elements.summaryGrid.innerHTML = cards
    .map(
      ([label, value]) =>
        `<article class="summary-card"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></article>`,
    )
    .join("");
}

function renderBarList(container, rows) {
  if (!rows.length) {
    container.innerHTML = '<div class="empty-state">无数据</div>';
    return;
  }
  const maxValue = Math.max(...rows.map((row) => row.value), 1);
  container.innerHTML = rows
    .map(
      (row) => `
        <div class="stat-row">
          <div>
            <div>${escapeHtml(row.label)}</div>
            <div class="bar"><span style="width:${(row.value / maxValue) * 100}%"></span></div>
          </div>
          <strong>${row.value}</strong>
        </div>
      `,
    )
    .join("");
}

function renderChipList(container, rows) {
  container.innerHTML = rows
    .map((row) => `<span>${escapeHtml(row.label)} ${row.value}</span>`)
    .join("");
}

function filteredWounds() {
  if (!state.analysis) {
    return [];
  }
  const needle = elements.filterInput.value.trim().toLowerCase();
  if (!needle) {
    return state.analysis.wounds;
  }
  return state.analysis.wounds.filter((wound) =>
    [
      wound.place_label,
      wound.type_label,
      wound.degree_label,
      wound.walk,
      wound.indexL,
      wound.block,
    ]
      .join(" ")
      .toLowerCase()
      .includes(needle),
  );
}

function renderTable() {
  const wounds = filteredWounds();
  if (!wounds.length) {
    elements.tableBody.innerHTML = '<tr><td colspan="6" class="empty-row">没有匹配的伤损记录</td></tr>';
    return;
  }

  elements.tableBody.innerHTML = wounds
    .map((wound) => {
      const env = [
        wound.is_curve ? "曲线" : "",
        wound.is_bridge ? "桥梁" : "",
        wound.is_tunnel ? "隧道" : "",
        wound.is_fork ? "道岔" : "",
      ]
        .filter(Boolean)
        .join(" / ") || "普通";
      const isActive =
        state.selectedWound &&
        state.selectedWound.block === wound.block &&
        state.selectedWound.step_in_block === wound.step_in_block;
      return `
        <tr data-block="${wound.block}" data-step="${wound.step_in_block}" class="${isActive ? "active" : ""}">
          <td>${wound.indexL}</td>
          <td>${wound.walk.toFixed(6)}</td>
          <td>${escapeHtml(wound.place_label)}</td>
          <td>${escapeHtml(wound.type_label || "未标注")}</td>
          <td>${escapeHtml(wound.degree_label)}</td>
          <td>${escapeHtml(env)}</td>
        </tr>
      `;
    })
    .join("");

  [...elements.tableBody.querySelectorAll("tr[data-block]")].forEach((row) => {
    row.addEventListener("click", () => {
      const block = Number(row.dataset.block);
      const step = Number(row.dataset.step);
      const wound = state.analysis.wounds.find(
        (item) => item.block === block && item.step_in_block === step,
      );
      if (wound) {
        selectWound(wound);
      }
    });
  });
}

function degreeColor(label) {
  const map = {
    疑似: "#ffd166",
    不到轻伤: "#8ecae6",
    轻伤: "#42b983",
    轻发: "#ff9f1c",
    重伤: "#ef476f",
    折断: "#d90429",
    正常: "#9aa8b4",
    未知: "#9aa8b4",
  };
  return map[label] || "#9aa8b4";
}

function renderTimeline() {
  const canvas = elements.timelineCanvas;
  const ctx = canvas.getContext("2d");
  const wounds = state.analysis ? state.analysis.wounds : [];
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.floor(rect.width * dpr);
  canvas.height = Math.floor(rect.height * dpr);
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, rect.width, rect.height);

  ctx.fillStyle = "#dce7ef";
  ctx.font = "12px IBM Plex Sans, sans-serif";

  if (!wounds.length) {
    ctx.fillText("分析后显示伤损分布", 20, 30);
    return;
  }

  const margin = { top: 20, right: 20, bottom: 30, left: 24 };
  const width = rect.width - margin.left - margin.right;
  const height = rect.height - margin.top - margin.bottom;
  const minWalk = Math.min(...wounds.map((w) => w.walk));
  const maxWalk = Math.max(...wounds.map((w) => w.walk));

  ctx.strokeStyle = "rgba(255,255,255,0.08)";
  for (let i = 0; i <= 4; i += 1) {
    const y = margin.top + (height / 4) * i;
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(rect.width - margin.right, y);
    ctx.stroke();
  }

  wounds.forEach((wound, index) => {
    const xRatio = maxWalk === minWalk ? 0.5 : (wound.walk - minWalk) / (maxWalk - minWalk);
    const x = margin.left + width * xRatio;
    const y = margin.top + height * ((index % 11) / 10);
    ctx.fillStyle = degreeColor(wound.degree_label);
    ctx.beginPath();
    ctx.arc(x, y, state.selectedWound && state.selectedWound.indexL === wound.indexL ? 5 : 3, 0, Math.PI * 2);
    ctx.fill();
  });

  ctx.fillStyle = "#dce7ef";
  ctx.fillText(minWalk.toFixed(6), margin.left, rect.height - 8);
  ctx.fillText(maxWalk.toFixed(6), rect.width - margin.right - 56, rect.height - 8);
}

function renderDetailCard(windowPayload) {
  const center = windowPayload.center_step;
  const exportFields = center.wound_export || {};
  const items = [
    ["中心步", center.logical_step],
    ["里程", center.walk.toFixed(6)],
    ["位置", exportFields.place_label || "未知"],
    ["类型", exportFields.type_label || "未标注"],
    ["程度", exportFields.degree_label || "未知"],
    ["块 / 步内索引", `${windowPayload.block} / ${center.step_in_block}`],
  ];
  elements.detailCard.classList.remove("empty-state");
  elements.detailCard.innerHTML = `
    <div class="detail-card-grid">
      ${items
        .map(
          ([label, value]) => `
            <div class="detail-item">
              <span class="label">${escapeHtml(label)}</span>
              <span class="value">${escapeHtml(value)}</span>
            </div>
          `,
        )
        .join("")}
    </div>
  `;
}

function rawLayerMax(windowPayload, layer) {
  const map = {
    draw1: windowPayload.max_draw1,
    draw2: windowPayload.max_draw2,
    alarm: windowPayload.max_alarm,
    weight: 255,
    wound_bits: 255,
  };
  return map[layer] ?? 0;
}

function layerMax(windowPayload, layer) {
  return Math.max(rawLayerMax(windowPayload, layer), 1);
}

function preferredLayer(windowPayload) {
  const order = ["draw1", "draw2", "alarm", "weight", "wound_bits"];
  return order.find((layer) => rawLayerMax(windowPayload, layer) > 0) || "wound_bits";
}

function syncLayerTabs() {
  elements.layerTabs.querySelectorAll("button").forEach((item) => {
    item.classList.toggle("active", item.dataset.layer === state.selectedLayer);
  });
}

function cellColor(value, layer, maxValue) {
  if (layer === "wound_bits") {
    if (!value) {
      return "rgba(23, 38, 52, 1)";
    }
    return "rgba(255, 159, 28, 1)";
  }
  const ratio = Math.max(0, Math.min(1, value / maxValue));
  const hue = 210 - ratio * 185;
  const light = 16 + ratio * 56;
  return `hsl(${hue} 88% ${light}%)`;
}

function renderHeatmap(windowPayload, layer) {
  const matrix = windowPayload.matrices[layer];
  const woundBits = windowPayload.matrices.wound_bits;
  const canvas = elements.heatmapCanvas;
  const ctx = canvas.getContext("2d");
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.floor(rect.width * dpr);
  canvas.height = Math.floor(rect.height * dpr);
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, rect.width, rect.height);

  if (!matrix || !matrix.length) {
    ctx.fillStyle = "#dce7ef";
    ctx.fillText("没有可渲染的数据", 20, 30);
    return;
  }

  const rows = matrix.length;
  const cols = matrix[0].length;
  const margin = { top: 16, right: 16, bottom: 26, left: 34 };
  const plotWidth = rect.width - margin.left - margin.right;
  const plotHeight = rect.height - margin.top - margin.bottom;
  const cellWidth = plotWidth / cols;
  const cellHeight = plotHeight / rows;
  const maxValue = layerMax(windowPayload, layer);

  for (let row = 0; row < rows; row += 1) {
    for (let col = 0; col < cols; col += 1) {
      ctx.fillStyle = cellColor(matrix[row][col], layer, maxValue);
      ctx.fillRect(
        margin.left + col * cellWidth,
        margin.top + row * cellHeight,
        Math.ceil(cellWidth + 0.25),
        Math.ceil(cellHeight + 0.25),
      );
      if (woundBits[row][col]) {
        ctx.strokeStyle = "rgba(84, 229, 215, 0.8)";
        ctx.lineWidth = 1;
        ctx.strokeRect(
          margin.left + col * cellWidth + 0.5,
          margin.top + row * cellHeight + 0.5,
          Math.max(1, cellWidth - 1),
          Math.max(1, cellHeight - 1),
        );
      }
    }
  }

  const centerColumn = windowPayload.center_step.step_in_block - windowPayload.step_in_block_start;
  ctx.strokeStyle = "#ff9344";
  ctx.lineWidth = 2;
  const x = margin.left + centerColumn * cellWidth + cellWidth / 2;
  ctx.beginPath();
  ctx.moveTo(x, margin.top);
  ctx.lineTo(x, margin.top + plotHeight);
  ctx.stroke();

  ctx.fillStyle = "#dce7ef";
  ctx.font = "12px IBM Plex Sans, sans-serif";
  ctx.fillText(String(windowPayload.logical_step_start), margin.left, rect.height - 8);
  ctx.fillText(String(windowPayload.logical_step_end), rect.width - margin.right - 56, rect.height - 8);
  ctx.save();
  ctx.translate(12, rect.height / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.fillText("Row", 0, 0);
  ctx.restore();
}

function renderDetailJson(windowPayload) {
  const compact = {
    block: windowPayload.block,
    step_in_block_center: windowPayload.step_in_block_center,
    logical_step_range: [windowPayload.logical_step_start, windowPayload.logical_step_end],
    row_count: windowPayload.row_count,
    row_hit_count: windowPayload.row_hit_count,
    center_step: windowPayload.center_step,
  };
  elements.detailJson.textContent = JSON.stringify(compact, null, 2);
}

async function selectWound(wound) {
  state.selectedWound = wound;
  renderTable();
  renderTimeline();
  setStatus(`加载 block ${wound.block} / step ${wound.step_in_block} 细节`, "busy");
  try {
    const payload = await fetchJson("/api/window", {
      method: "POST",
      body: JSON.stringify({
        tpb_path: state.analysis.file.tpb,
        block: wound.block,
        step_in_block: wound.step_in_block,
        radius: Number(elements.radiusInput.value || 48),
      }),
    });
    state.windowData = payload.window;
    if (rawLayerMax(payload.window, state.selectedLayer) === 0) {
      state.selectedLayer = preferredLayer(payload.window);
      syncLayerTabs();
    }
    renderDetailCard(payload.window);
    renderHeatmap(payload.window, state.selectedLayer);
    renderDetailJson(payload.window);
    setStatus(`已定位 indexL ${wound.indexL}`, "success");
  } catch (error) {
    setStatus(error.message, "error");
  }
}

async function analyze() {
  const tpbPath = elements.tpbPath.value.trim();
  if (!tpbPath) {
    setStatus("请先输入 tpB / ptB 路径", "error");
    return;
  }
  setStatus("正在分析文件", "busy");
  elements.analyzeBtn.disabled = true;
  try {
    state.analysis = await fetchJson("/api/analyze", {
      method: "POST",
      body: JSON.stringify({ tpb_path: tpbPath }),
    });
    renderSummary(state.analysis.file);
    renderBarList(elements.degreeStats, state.analysis.stats.degree_counts);
    renderBarList(elements.typeStats, state.analysis.stats.type_counts);
    renderChipList(elements.envStats, state.analysis.stats.environment_counts);
    elements.downloadJsonBtn.disabled = false;
    elements.downloadCsvBtn.disabled = false;
    renderTable();
    renderTimeline();
    if (state.analysis.wounds.length) {
      await selectWound(state.analysis.wounds[0]);
    } else {
      elements.detailCard.textContent = "当前文件未检出伤损记录";
      elements.detailJson.textContent = "当前文件未检出伤损记录";
      setStatus("分析完成，但没有伤损记录", "success");
    }
    setStatus(`分析完成，共 ${state.analysis.file.embedded_wound_count} 条伤损`, "success");
  } catch (error) {
    setStatus(error.message, "error");
  } finally {
    elements.analyzeBtn.disabled = false;
  }
}

async function bootstrap() {
  setStatus("加载配置中", "busy");
  try {
    state.config = await fetchJson("/api/config");
    renderSamples(state.config.sample_tpbs || []);
    if (state.config.default_tpb) {
      elements.tpbPath.value = state.config.default_tpb;
    }
    elements.radiusInput.value = state.config.default_window_radius || 48;
    setStatus("准备就绪", "success");
  } catch (error) {
    setStatus(error.message, "error");
  }
}

elements.analyzeBtn.addEventListener("click", analyze);
elements.sampleBtn.addEventListener("click", () => {
  if (state.config?.default_tpb) {
    elements.tpbPath.value = state.config.default_tpb;
    setStatus("已载入默认样例路径", "success");
  }
});
elements.downloadJsonBtn.addEventListener("click", () => {
  if (state.analysis) {
    window.open(downloadUrl("json"), "_blank");
  }
});
elements.downloadCsvBtn.addEventListener("click", () => {
  if (state.analysis) {
    window.open(downloadUrl("csv"), "_blank");
  }
});
elements.filterInput.addEventListener("input", renderTable);
elements.radiusInput.addEventListener("change", () => {
  if (state.selectedWound) {
    selectWound(state.selectedWound);
  }
});
elements.layerTabs.querySelectorAll("button[data-layer]").forEach((button) => {
  button.addEventListener("click", () => {
    state.selectedLayer = button.dataset.layer;
    syncLayerTabs();
    if (state.windowData) {
      renderHeatmap(state.windowData, state.selectedLayer);
    }
  });
});
window.addEventListener("resize", () => {
  renderTimeline();
  if (state.windowData) {
    renderHeatmap(state.windowData, state.selectedLayer);
  }
});

bootstrap();
syncLayerTabs();
