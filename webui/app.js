const W_MAN = 1 << 0;
const W_D_SER = 1 << 1;

const state = {
  config: null,
  analysis: null,
  view: null,
  currentIndex: -1,
  typeVisibility: new Map(),
  viewRequestId: 0,
};

const elements = {
  tpbPath: document.getElementById("tpb-path"),
  sampleList: document.getElementById("sample-tpbs"),
  sampleBtn: document.getElementById("sample-btn"),
  analyzeBtn: document.getElementById("analyze-btn"),
  statusText: document.getElementById("status-text"),
  elapsedText: document.getElementById("elapsed-text"),
  typeTableBody: document.getElementById("type-table-body"),
  checkAll: document.getElementById("check-all"),
  mainCanvas: document.getElementById("main-canvas"),
  zoomCanvas: document.getElementById("zoom-canvas"),
  resultOld: document.getElementById("result-old"),
  resultCaption: document.getElementById("result-caption"),
  resultDetail: document.getElementById("result-detail"),
  prevBtn: document.getElementById("prev-btn"),
  nextBtn: document.getElementById("next-btn"),
  downloadJsonBtn: document.getElementById("download-json-btn"),
  downloadCsvBtn: document.getElementById("download-csv-btn"),
  fieldWoundCount: document.getElementById("field-wound-count"),
  fieldAlarmCount: document.getElementById("field-alarm-count"),
  fieldSection: document.getElementById("field-section"),
  fieldTotalWork: document.getElementById("field-totalwork"),
  fieldDataType: document.getElementById("field-data-type"),
  fieldBlock: document.getElementById("field-block"),
  fieldStep: document.getElementById("field-step"),
  fieldWalk: document.getElementById("field-walk"),
  fieldProgress: document.getElementById("field-progress"),
};

function setStatus(text) {
  elements.statusText.textContent = text;
}

function setElapsed(value) {
  elements.elapsedText.textContent = value;
}

function setField(element, value) {
  element.value = value ?? "";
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
    .map((sample) => `<option value="${sample.replaceAll('"', "&quot;")}"></option>`)
    .join("");
}

function currentWound() {
  if (!state.analysis || state.currentIndex < 0) {
    return null;
  }
  return state.analysis.wounds[state.currentIndex] || null;
}

function typeVisible(typeCode) {
  return state.typeVisibility.get(Number(typeCode)) !== false;
}

function syncCheckAll() {
  const rows = state.analysis?.type_rows || [];
  const checked = rows.every((row) => typeVisible(row.type_code));
  elements.checkAll.checked = checked;
}

function renderTypeRows() {
  const rows = state.analysis?.type_rows || [];
  if (!rows.length) {
    elements.typeTableBody.innerHTML =
      '<tr><td colspan="2" class="empty-cell">等待解析</td></tr>';
    return;
  }

  elements.typeTableBody.innerHTML = rows
    .map(
      (row) => `
        <tr>
          <td>
            <label class="type-checkbox">
              <input type="checkbox" data-type-code="${row.type_code}" ${
                typeVisible(row.type_code) ? "checked" : ""
              } />
              <span>${row.label}</span>
            </label>
          </td>
          <td class="type-count">${row.count}</td>
        </tr>
      `,
    )
    .join("");

  elements.typeTableBody.querySelectorAll("input[data-type-code]").forEach((input) => {
    input.addEventListener("change", () => {
      state.typeVisibility.set(Number(input.dataset.typeCode), input.checked);
      syncCheckAll();
    });
  });
}

function updateStaticFields() {
  const file = state.analysis?.file;
  setField(elements.fieldWoundCount, file ? String(file.cpp_wound_count) : "");
  setField(elements.fieldAlarmCount, file ? String(file.alarm_count) : "");
  setField(elements.fieldSection, file ? file.section_label : "");
  setField(elements.fieldTotalWork, file ? file.total_work_label : "");
  setField(elements.fieldDataType, file ? file.data_type_label : "");
}

function updateDynamicFields() {
  const wound = currentWound();
  if (!wound || !state.analysis) {
    setField(elements.fieldBlock, "");
    setField(elements.fieldStep, "");
    setField(elements.fieldWalk, "");
    setField(elements.fieldProgress, "");
    elements.resultOld.textContent = "等待解析";
    elements.resultCaption.textContent = "伤损类型";
    elements.resultDetail.value = "等待解析";
    return;
  }

  setField(elements.fieldBlock, wound.block_label);
  setField(elements.fieldStep, String(wound.step_in_block));
  setField(elements.fieldWalk, wound.walk_display);
  setField(elements.fieldProgress, `${wound.progress}/${state.analysis.wounds.length}`);
  elements.resultOld.textContent = wound.result_summary;
  elements.resultCaption.textContent = "伤损类型";
  elements.resultDetail.value = wound.detail_text;
}

function updateButtons() {
  const hasAnalysis = Boolean(state.analysis && state.analysis.wounds.length);
  elements.prevBtn.disabled = !hasAnalysis;
  elements.nextBtn.disabled = !hasAnalysis;
  elements.downloadJsonBtn.disabled = !state.analysis;
  elements.downloadCsvBtn.disabled = !state.analysis;
}

function prepareCanvas(canvas) {
  const rect = canvas.getBoundingClientRect();
  const width = Math.max(1, rect.width);
  const height = Math.max(1, rect.height);
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.max(1, Math.floor(width * dpr));
  canvas.height = Math.max(1, Math.floor(height * dpr));
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);
  return { ctx, width, height };
}

function drawPlaceholder(canvas, text) {
  const { ctx, width, height } = prepareCanvas(canvas);
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, width, height);
  ctx.fillStyle = "#8f8f8f";
  ctx.font = '12px "SimSun", sans-serif';
  ctx.fillText(text, 10, 18);
}

function drawLineWoundMarker(ctx, x, yMark, markBits) {
  if (!(markBits & W_MAN)) {
    return;
  }
  ctx.strokeStyle = "#ff0000";
  ctx.fillStyle = "#ff0000";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x, yMark);
  ctx.lineTo(x - 4, yMark + 7);
  ctx.lineTo(x + 4, yMark + 7);
  ctx.closePath();
  if (markBits & W_D_SER) {
    ctx.fill();
  } else {
    ctx.stroke();
  }
}

function drawWaveScene(canvas, options) {
  const view = state.view;
  if (!view) {
    drawPlaceholder(canvas, "等待选择伤损");
    return;
  }

  const startIndex = options.startIndex ?? 0;
  const endIndex = options.endIndex ?? (view.steps.length - 1);
  if (startIndex > endIndex) {
    drawPlaceholder(canvas, "没有可显示的数据");
    return;
  }

  const { ctx, width, height } = prepareCanvas(canvas);
  const rowCount = view.row_count || 66;
  const stepCount = endIndex - startIndex + 1;
  const dx = stepCount > 1 ? width / (stepCount - 1) : width;
  const dy = (height - 10) / 65;
  const beginStep = view.steps[startIndex].logical_step;
  const endStep = view.steps[endIndex].logical_step;
  const channelOrder = state.analysis?.channels?.order || [];
  const channelColors = state.analysis?.channels?.colors || [];

  ctx.fillStyle = "#000000";
  ctx.fillRect(0, 0, width, height);
  ctx.font = '10px "SimSun", sans-serif';

  for (let relativeIndex = 0; relativeIndex < stepCount; relativeIndex += 1) {
    const stepIndex = startIndex + relativeIndex;
    const step = view.steps[stepIndex];
    const x = width - dx * relativeIndex;

    for (let row = 0; row < rowCount; row += 1) {
      const bits = view.draw1_bits[row][stepIndex];
      if (!bits) {
        continue;
      }
      for (let orderIndex = 0; orderIndex < channelOrder.length; orderIndex += 1) {
        const channel = channelOrder[orderIndex];
        if ((bits & (1 << channel)) !== 0) {
          ctx.fillStyle = channelColors[orderIndex] || "#ffffff";
          ctx.fillRect(x, row * dy, Math.ceil(dx + 0.5), Math.ceil(dy + 0.5));
        }
      }
    }

    if (!options.zoom && step.mark_label) {
      ctx.fillStyle = "#8f8f8f";
      ctx.fillText(step.mark_label, x, height - 18);
    }

    if (!options.zoom && step.line_wound_mark_bits) {
      drawLineWoundMarker(ctx, x, height - 20, step.line_wound_mark_bits);
    }
  }

  ctx.strokeStyle = "#8f8f8f";
  ctx.setLineDash([2, 2]);
  ctx.beginPath();
  ctx.moveTo(0, 13 * dy);
  ctx.lineTo(width, 13 * dy);
  ctx.stroke();

  if (!options.zoom) {
    for (const block of view.blocks) {
      const boundary = block.end_index - startIndex;
      if (boundary <= 0 || boundary >= stepCount) {
        continue;
      }
      const x = width - dx * boundary;
      ctx.beginPath();
      ctx.moveTo(x, height - 18);
      ctx.lineTo(x, height);
      ctx.stroke();

      const centerIndex = ((block.begin_index + block.end_index - 1) / 2) - startIndex;
      const labelX = width - dx * centerIndex;
      ctx.fillStyle = "#8f8f8f";
      ctx.fillText(block.label, labelX - 4, height - 4);
    }
  }

  const selectedRelative = view.selected_step_index - startIndex;
  if (selectedRelative >= 0 && selectedRelative < stepCount) {
    const selectedX = width - dx * selectedRelative;
    ctx.strokeStyle = options.zoom ? "#8f8f8f" : "#8f0000";
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(selectedX, 0);
    ctx.lineTo(selectedX, height);
    ctx.stroke();

    if (!options.zoom && view.current_top_text) {
      ctx.fillStyle = "#8f8f8f";
      const offset = view.current_top_mode === "curve" ? 20 : -5;
      ctx.fillText(view.current_top_text, selectedX + offset, 10);
    }
  }

  ctx.setLineDash([]);
  const boxes = options.zoom ? [view.selected_wound] : view.wounds_in_view;
  for (const wound of boxes) {
    if (!wound || wound.manual) {
      continue;
    }
    if (wound.step2 > endStep || wound.step_left < beginStep) {
      continue;
    }

    const x = width - dx * (wound.step_left - beginStep + 2);
    const y = (wound.row1 - 1) * dy;
    const boxWidth = dx * (wound.step_left - wound.step2 + 4);
    const boxHeight = dy * (wound.row2 - wound.row1 + 3);
    ctx.strokeStyle = "#ff0000";
    ctx.lineWidth = wound.wound_index === view.selected_wound.wound_index ? 2 : 1;
    ctx.strokeRect(x, y, boxWidth, boxHeight);
  }
}

function drawMainCanvas() {
  drawWaveScene(elements.mainCanvas, { zoom: false });
}

function drawZoomCanvas() {
  if (!state.view) {
    drawPlaceholder(elements.zoomCanvas, "等待定位");
    return;
  }
  const startIndex = Math.max(0, state.view.selected_step_index - 50);
  const endIndex = Math.min(state.view.steps.length - 1, state.view.selected_step_index + 50);
  drawWaveScene(elements.zoomCanvas, { zoom: true, startIndex, endIndex });
}

function renderAll() {
  updateStaticFields();
  updateDynamicFields();
  updateButtons();
  drawMainCanvas();
  drawZoomCanvas();
}

function findVisibleIndex(startIndex, direction) {
  if (!state.analysis) {
    return -1;
  }
  const wounds = state.analysis.wounds;
  let index = startIndex;
  while (index >= 0 && index < wounds.length) {
    if (typeVisible(wounds[index].type_code)) {
      return index;
    }
    index += direction;
  }
  return -1;
}

async function loadWound(index) {
  if (!state.analysis || index < 0 || index >= state.analysis.wounds.length) {
    return;
  }

  state.currentIndex = index;
  state.view = null;
  updateDynamicFields();
  drawMainCanvas();
  drawZoomCanvas();

  const requestId = ++state.viewRequestId;
  const wound = currentWound();
  setStatus(`定位第 ${wound.progress} 条伤损`);
  try {
    const payload = await fetchJson("/api/window", {
      method: "POST",
      body: JSON.stringify({
        tpb_path: state.analysis.file.tpb,
        wound_index: index,
      }),
    });
    if (requestId !== state.viewRequestId) {
      return;
    }
    state.view = payload.view;
    renderAll();
    setStatus(`已定位 ${wound.progress}/${state.analysis.wounds.length}`);
  } catch (error) {
    if (requestId !== state.viewRequestId) {
      return;
    }
    setStatus(error.message);
  }
}

async function moveNatural(direction) {
  if (!state.analysis) {
    return;
  }
  const start = state.currentIndex + direction;
  const target = findVisibleIndex(start, direction);
  if (target !== -1) {
    await loadWound(target);
  }
}

async function moveOriginal(direction) {
  if (!state.analysis) {
    return;
  }
  const base = state.currentIndex === -1 ? (direction > 0 ? 0 : state.analysis.wounds.length - 1) : state.currentIndex + direction;
  const target = findVisibleIndex(base, direction);
  if (target !== -1) {
    await loadWound(target);
  }
}

async function analyze() {
  const tpbPath = elements.tpbPath.value.trim();
  if (!tpbPath) {
    setStatus("请先输入 tpB / ptB 路径");
    return;
  }

  elements.analyzeBtn.disabled = true;
  setStatus("正在解析");
  setElapsed("--");
  try {
    const payload = await fetchJson("/api/analyze", {
      method: "POST",
      body: JSON.stringify({ tpb_path: tpbPath }),
    });
    state.analysis = payload;
    state.view = null;
    state.currentIndex = -1;
    state.typeVisibility = new Map(payload.type_rows.map((row) => [row.type_code, true]));
    renderTypeRows();
    syncCheckAll();
    setElapsed(`${payload.file.analysis_seconds.toFixed(2)} s`);
    renderAll();

    if (payload.wounds.length) {
      const firstVisible = findVisibleIndex(0, 1);
      await loadWound(firstVisible === -1 ? 0 : firstVisible);
      setStatus(`解析完成，共 ${payload.file.cpp_wound_count} 条伤损`);
    } else {
      setStatus("解析完成，但没有正式伤损");
    }
  } catch (error) {
    setStatus(error.message);
  } finally {
    elements.analyzeBtn.disabled = false;
    updateButtons();
  }
}

async function bootstrap() {
  setStatus("加载配置");
  try {
    state.config = await fetchJson("/api/config");
    renderSamples(state.config.sample_tpbs || []);
    if (state.config.default_tpb) {
      elements.tpbPath.value = state.config.default_tpb;
    }
    setStatus("准备就绪");
  } catch (error) {
    setStatus(error.message);
  }
}

elements.sampleBtn.addEventListener("click", () => {
  if (state.config?.default_tpb) {
    elements.tpbPath.value = state.config.default_tpb;
    setStatus("已载入样例路径");
  }
});

elements.analyzeBtn.addEventListener("click", analyze);

elements.prevBtn.addEventListener("click", () => {
  moveNatural(-1);
});

elements.nextBtn.addEventListener("click", () => {
  moveNatural(1);
});

elements.downloadJsonBtn.addEventListener("click", () => {
  const url = downloadUrl("json");
  if (url) {
    window.open(url, "_blank");
  }
});

elements.downloadCsvBtn.addEventListener("click", () => {
  const url = downloadUrl("csv");
  if (url) {
    window.open(url, "_blank");
  }
});

elements.checkAll.addEventListener("change", () => {
  if (!state.analysis) {
    return;
  }
  state.analysis.type_rows.forEach((row) => {
    state.typeVisibility.set(row.type_code, elements.checkAll.checked);
  });
  renderTypeRows();
  syncCheckAll();
});

window.addEventListener("keyup", (event) => {
  if (!state.analysis) {
    return;
  }

  const activeTag = document.activeElement?.tagName;
  const isTypingTarget =
    activeTag === "INPUT" &&
    document.activeElement !== elements.fieldWoundCount &&
    document.activeElement !== elements.fieldAlarmCount &&
    document.activeElement !== elements.fieldSection &&
    document.activeElement !== elements.fieldTotalWork &&
    document.activeElement !== elements.fieldDataType &&
    document.activeElement !== elements.fieldBlock &&
    document.activeElement !== elements.fieldStep &&
    document.activeElement !== elements.fieldWalk &&
    document.activeElement !== elements.fieldProgress;
  if (isTypingTarget || activeTag === "TEXTAREA") {
    return;
  }

  if (event.key === " " || event.key === "ArrowLeft") {
    event.preventDefault();
    moveOriginal(1);
  } else if (event.key === "ArrowRight") {
    event.preventDefault();
    moveOriginal(-1);
  }
});

window.addEventListener("resize", () => {
  drawMainCanvas();
  drawZoomCanvas();
});

renderAll();
bootstrap();
