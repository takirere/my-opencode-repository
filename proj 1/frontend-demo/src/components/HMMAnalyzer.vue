<template>
  <div class="page">
    <el-card class="control-card" shadow="never">
      <template #header>
        <div class="header-row">
          <span class="title">工业设备隐状态分析平台（HMM）</span>
          <el-tag type="success">后端已连接</el-tag>
        </div>
      </template>

      <el-form label-position="top" class="control-form">
        <el-form-item label="数据来源">
          <el-radio-group v-model="inputMode">
            <el-radio-button label="text">文本粘贴</el-radio-button>
            <el-radio-button label="file">CSV/Excel 上传</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <template v-if="inputMode === 'text'">
          <el-form-item label="观测序列（逗号或空格分隔）">
            <el-input
              v-model="observationText"
              type="textarea"
              :rows="6"
              resize="vertical"
              placeholder="例如：50.02, 49.98, 50.21, ..."
            />
          </el-form-item>
        </template>

        <template v-else>
          <el-form-item label="上传文件（支持 .csv/.xls/.xlsx）">
            <el-upload
              drag
              :auto-upload="false"
              :show-file-list="true"
              :limit="1"
              :on-change="onFileChange"
              :on-remove="onFileRemove"
              accept=".csv,.xls,.xlsx"
            >
              <el-icon class="el-icon--upload"><upload-filled /></el-icon>
              <div class="el-upload__text">将文件拖到此处，或 <em>点击上传</em></div>
              <template #tip>
                <div class="el-upload__tip">上传后可选择工作表和列名进行分析。</div>
              </template>
            </el-upload>
          </el-form-item>

          <el-row :gutter="12">
            <el-col :xs="24" :md="12">
              <el-form-item label="工作表（Sheet）">
                <el-select
                  v-model="selectedSheet"
                  placeholder="请选择工作表"
                  :disabled="sheetOptions.length === 0"
                  @change="handleSheetChange"
                >
                  <el-option v-for="s in sheetOptions" :key="s" :label="s" :value="s" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :md="12">
              <el-form-item label="数据列（Column）">
                <el-select
                  v-model="selectedColumn"
                  placeholder="请选择数据列"
                  :disabled="columnOptions.length === 0"
                >
                  <el-option v-for="c in columnOptions" :key="c" :label="c" :value="c" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>

          <el-table v-if="previewRows.length" :data="previewRows" size="small" border max-height="220">
            <el-table-column
              v-for="col in previewColumns"
              :key="col"
              :prop="col"
              :label="col"
              min-width="110"
            />
          </el-table>
        </template>

        <div class="form-row">
          <el-form-item label="隐藏状态数量（n_components）" class="components-input">
            <el-input-number v-model="nComponents" :min="1" :max="12" controls-position="right" />
          </el-form-item>

          <el-form-item label=" " class="button-item">
            <el-button type="primary" :loading="loading" @click="analyze">开始分析</el-button>
            <el-button :disabled="!lastHiddenStates.length" @click="exportReport">导出分析报告</el-button>
          </el-form-item>
        </div>
      </el-form>
    </el-card>

    <el-row :gutter="16" class="chart-row">
      <el-col :span="24">
        <el-card class="chart-card" shadow="never">
          <template #header><div class="chart-title">结果解读（面向评委/业务人员）</div></template>
          <el-alert
            :title="riskTitle"
            :type="riskType"
            :description="summaryText"
            :closable="false"
            show-icon
          />

          <div class="insight-grid">
            <div class="insight-item">
              <div class="insight-label">当前判定状态</div>
              <div class="insight-value">{{ currentStateText }}</div>
            </div>
            <div class="insight-item">
              <div class="insight-label">下一步进入“故障临界”概率</div>
              <div class="insight-value">{{ criticalTransitionText }}</div>
            </div>
            <div class="insight-item">
              <div class="insight-label">维护建议</div>
              <div class="insight-value">{{ recommendationText }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="chart-row">
      <el-col :xs="24" :lg="16">
        <el-card class="chart-card" shadow="never">
          <template #header><div class="chart-title">时序曲线 + 隐状态背景分区</div></template>
          <div ref="seriesChartRef" class="chart" />
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="8">
        <el-card class="chart-card" shadow="never">
          <template #header><div class="chart-title">状态转移概率矩阵（热力图）</div></template>
          <div ref="matrixChartRef" class="chart" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="chart-row">
      <el-col :span="24">
        <el-card class="chart-card" shadow="never">
          <template #header><div class="chart-title">状态特征统计（均值 / 方差 / 占比）</div></template>
          <el-table :data="stateStats" border size="small">
            <el-table-column prop="state" label="状态编号" width="110" />
            <el-table-column prop="bizLabel" label="业务解释" width="150" />
            <el-table-column prop="mean" label="均值" />
            <el-table-column prop="variance" label="方差" />
            <el-table-column prop="count" label="样本点数" />
            <el-table-column prop="ratio" label="占比" />
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import axios from "axios";
import * as echarts from "echarts";
import { ElMessage } from "element-plus";
import { UploadFilled } from "@element-plus/icons-vue";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

const inputMode = ref("text");
const observationText = ref("");
const nComponents = ref(3);
const loading = ref(false);

const fileId = ref("");
const sheetOptions = ref([]);
const columnsMap = ref({});
const previewMap = ref({});
const selectedSheet = ref("");
const selectedColumn = ref("");

const lastObservations = ref([]);
const lastHiddenStates = ref([]);
const lastMeans = ref([]);
const lastVariances = ref([]);
const lastTransition = ref([]);
const lastSegments = ref([]);

const seriesChartRef = ref(null);
const matrixChartRef = ref(null);
let seriesChart = null;
let matrixChart = null;
let resizeObserver = null;

const columnOptions = computed(() => columnsMap.value[selectedSheet.value] || []);
const previewRows = computed(() => previewMap.value[selectedSheet.value] || []);
const previewColumns = computed(() => {
  if (!previewRows.value.length) return [];
  return Object.keys(previewRows.value[0]);
});

const stateBizLabelMap = computed(() => {
  if (!lastMeans.value.length) return {};
  const idxSorted = [...lastMeans.value.keys()].sort((a, b) => Number(lastMeans.value[a]) - Number(lastMeans.value[b]));
  const m = {};
  if (idxSorted[0] !== undefined) m[idxSorted[0]] = "正常运转";
  if (idxSorted[1] !== undefined) m[idxSorted[1]] = "轻微磨损";
  if (idxSorted[2] !== undefined) m[idxSorted[2]] = "故障临界";
  for (let i = 3; i < idxSorted.length; i += 1) m[idxSorted[i]] = `高风险状态${i}`;
  return m;
});

const criticalStateIndex = computed(() => {
  const entries = Object.entries(stateBizLabelMap.value);
  const hit = entries.find(([, v]) => v === "故障临界");
  return hit ? Number(hit[0]) : -1;
});

const currentStateIndex = computed(() => {
  if (!lastHiddenStates.value.length) return -1;
  return Number(lastHiddenStates.value[lastHiddenStates.value.length - 1]);
});

const pToCritical = computed(() => {
  const from = currentStateIndex.value;
  const to = criticalStateIndex.value;
  if (from < 0 || to < 0) return null;
  if (!lastTransition.value.length) return null;
  if (!lastTransition.value[from]) return null;
  return Number(lastTransition.value[from][to]);
});

const riskLevel = computed(() => {
  const p = pToCritical.value;
  if (p == null) return "未知";
  if (p >= 0.3) return "高";
  if (p >= 0.15) return "中";
  return "低";
});

const riskType = computed(() => {
  if (riskLevel.value === "高") return "error";
  if (riskLevel.value === "中") return "warning";
  if (riskLevel.value === "低") return "success";
  return "info";
});

const riskTitle = computed(() => `风险等级：${riskLevel.value}`);

const currentStateText = computed(() => {
  if (currentStateIndex.value < 0) return "暂无结果";
  const label = stateBizLabelMap.value[currentStateIndex.value] || "未命名状态";
  return `S${currentStateIndex.value}（${label}）`;
});

const criticalTransitionText = computed(() => {
  if (pToCritical.value == null) return "暂无结果";
  return `${(pToCritical.value * 100).toFixed(2)}%`;
});

const recommendationText = computed(() => {
  if (riskLevel.value === "高") return "建议立即安排检修，优先检查主轴与轴承组件。";
  if (riskLevel.value === "中") return "建议在下一维护窗口进行预防性检修，并提升监控频率。";
  if (riskLevel.value === "低") return "建议保持当前运行，按计划巡检并持续监测趋势。";
  return "请先执行分析，系统将自动给出维护建议。";
});

const summaryText = computed(() => {
  if (!lastHiddenStates.value.length) return "请先输入数据并点击“开始分析”。";
  const cs = currentStateText.value;
  const pt = criticalTransitionText.value;
  return `系统根据振动时序自动解码了设备隐状态。当前状态为 ${cs}，下一步转入“故障临界”状态的概率为 ${pt}。该结果可用于提前安排维护，避免设备突发停机。`;
});

const stateStats = computed(() => {
  if (!lastHiddenStates.value.length) return [];
  const total = lastHiddenStates.value.length;
  return lastMeans.value.map((m, idx) => {
    const count = lastHiddenStates.value.filter((s) => s === idx).length;
    return {
      state: `S${idx}`,
      bizLabel: stateBizLabelMap.value[idx] || "未命名状态",
      mean: Number(m).toFixed(6),
      variance: Number(lastVariances.value[idx] ?? 0).toFixed(6),
      count,
      ratio: `${((count / total) * 100).toFixed(2)}%`,
    };
  });
});

function downloadTextFile(filename, content, mimeType = "text/plain;charset=utf-8") {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

function buildTransitionTableHtml(matrix) {
  if (!matrix?.length) return "<p>无转移矩阵数据</p>";
  const n = matrix.length;
  let html = "<table><thead><tr><th>当前\\目标</th>";
  for (let j = 0; j < n; j += 1) html += `<th>S${j}</th>`;
  html += "</tr></thead><tbody>";
  for (let i = 0; i < n; i += 1) {
    html += `<tr><td>S${i}</td>`;
    for (let j = 0; j < n; j += 1) html += `<td>${Number(matrix[i][j]).toFixed(4)}</td>`;
    html += "</tr>";
  }
  html += "</tbody></table>";
  return html;
}

function buildStateStatsHtml() {
  if (!stateStats.value.length) return "<p>无状态统计数据</p>";
  const rows = stateStats.value
    .map(
      (r) =>
        `<tr><td>${r.state}</td><td>${r.bizLabel}</td><td>${r.mean}</td><td>${r.variance}</td><td>${r.count}</td><td>${r.ratio}</td></tr>`,
    )
    .join("");
  return `<table><thead><tr><th>状态</th><th>业务解释</th><th>均值</th><th>方差</th><th>样本点数</th><th>占比</th></tr></thead><tbody>${rows}</tbody></table>`;
}

function exportReport() {
  if (!lastHiddenStates.value.length) {
    ElMessage.warning("请先完成分析再导出报告");
    return;
  }

  const seriesImg = seriesChart?.getDataURL({ pixelRatio: 2, backgroundColor: "#ffffff" }) || "";
  const matrixImg = matrixChart?.getDataURL({ pixelRatio: 2, backgroundColor: "#ffffff" }) || "";
  const now = new Date();
  const ts = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")} ${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;

  const html = `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <title>HMM分析报告</title>
  <style>
    body { font-family: "Microsoft YaHei", "PingFang SC", sans-serif; margin: 24px; color: #111827; }
    h1, h2 { margin: 0 0 10px; }
    .meta { color: #4b5563; margin-bottom: 20px; }
    .card { border: 1px solid #e5e7eb; border-radius: 10px; padding: 14px; margin-bottom: 16px; background: #fff; }
    .kpi { display: flex; gap: 10px; flex-wrap: wrap; }
    .kpi div { padding: 8px 10px; border: 1px solid #e5e7eb; border-radius: 8px; background: #f9fafb; }
    img { width: 100%; max-width: 1100px; border: 1px solid #e5e7eb; border-radius: 8px; margin-top: 8px; }
    table { border-collapse: collapse; width: 100%; margin-top: 8px; }
    th, td { border: 1px solid #d1d5db; padding: 6px 8px; text-align: center; }
    th { background: #f3f4f6; }
  </style>
</head>
<body>
  <h1>工业设备隐状态分析报告（HMM）</h1>
  <div class="meta">导出时间：${ts}</div>

  <div class="card">
    <h2>结论摘要</h2>
    <p>${summaryText.value}</p>
    <div class="kpi">
      <div><b>当前状态：</b>${currentStateText.value}</div>
      <div><b>风险等级：</b>${riskLevel.value}</div>
      <div><b>转入故障临界概率：</b>${criticalTransitionText.value}</div>
      <div><b>维护建议：</b>${recommendationText.value}</div>
    </div>
  </div>

  <div class="card">
    <h2>图表1：时序曲线与隐状态分区</h2>
    <img src="${seriesImg}" alt="series chart" />
  </div>

  <div class="card">
    <h2>图表2：状态转移概率矩阵</h2>
    <img src="${matrixImg}" alt="matrix chart" />
    ${buildTransitionTableHtml(lastTransition.value)}
  </div>

  <div class="card">
    <h2>状态统计（均值 / 方差 / 占比）</h2>
    ${buildStateStatsHtml()}
  </div>
</body>
</html>`;

  downloadTextFile(`HMM分析报告_${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, "0")}${String(now.getDate()).padStart(2, "0")}.html`, html, "text/html;charset=utf-8");
  ElMessage.success("报告已导出（HTML）");
}

function defaultSeries() {
  const arr = [];
  for (let i = 0; i < 100; i += 1) arr.push((Math.random() - 0.5) * 0.5 + 50);
  for (let i = 0; i < 100; i += 1) arr.push((Math.random() - 0.5) * 1.2 + 52);
  for (let i = 0; i < 100; i += 1) arr.push((Math.random() - 0.5) * 2.0 + 55);
  return arr.map((v) => v.toFixed(4)).join(", ");
}

function parseTextData() {
  const arr = observationText.value
    .split(/[,\s]+/)
    .map((s) => s.trim())
    .filter(Boolean)
    .map((s) => Number(s));
  if (arr.length < 2) throw new Error("至少需要 2 个数值点");
  if (arr.some((v) => Number.isNaN(v) || !Number.isFinite(v))) throw new Error("发现非法数字，请检查输入");
  return arr;
}

function buildSegments(hiddenStates) {
  if (!hiddenStates.length) return [];
  const seg = [];
  let start = 0;
  for (let i = 1; i < hiddenStates.length; i += 1) {
    if (hiddenStates[i] !== hiddenStates[i - 1]) {
      seg.push({ state: hiddenStates[start], start, end: i - 1 });
      start = i;
    }
  }
  seg.push({ state: hiddenStates[start], start, end: hiddenStates.length - 1 });
  return seg;
}

function stateColor(i) {
  const colors = ["rgba(56, 189, 248, 0.16)", "rgba(250, 204, 21, 0.20)", "rgba(248, 113, 113, 0.18)", "rgba(167, 139, 250, 0.16)"];
  return colors[i % colors.length];
}

function drawSeries(observations, hiddenStates, segmentsFromApi) {
  const n = observations.length;
  const xData = Array.from({ length: n }, (_, i) => i);
  const segments = segmentsFromApi?.length ? segmentsFromApi : buildSegments(hiddenStates);
  const markAreaData = segments.map((s) => [
    { name: `S${s.state}`, xAxis: s.start, itemStyle: { color: stateColor(s.state) } },
    { xAxis: s.end + 1 },
  ]);

  seriesChart.setOption({
    tooltip: { trigger: "axis" },
    grid: { left: 44, right: 24, top: 28, bottom: 36 },
    xAxis: { type: "category", data: xData, boundaryGap: false, name: "时间点" },
    yAxis: { type: "value", scale: true, name: "观测值", splitLine: { lineStyle: { type: "dashed" } } },
    series: [
      {
        type: "line",
        data: observations,
        showSymbol: false,
        lineStyle: { color: "#1f2937", width: 2 },
        markArea: {
          silent: true,
          data: markAreaData,
          label: { show: true, fontSize: 10, color: "#374151", formatter: (p) => p.name },
        },
      },
    ],
  });
}

function drawMatrix(matrix) {
  if (!matrix?.length) return;
  const n = matrix.length;
  const x = Array.from({ length: n }, (_, i) => `S${i}`);
  const y = Array.from({ length: n }, (_, i) => `S${i}`);
  const data = [];
  let max = 0;
  for (let i = 0; i < n; i += 1) {
    for (let j = 0; j < n; j += 1) {
      const v = Number(matrix[i][j]);
      data.push([j, i, v]);
      if (v > max) max = v;
    }
  }

  matrixChart.setOption({
    tooltip: { formatter: (p) => `从 ${y[p.data[1]]} 转到 ${x[p.data[0]]}：${p.data[2].toFixed(4)}` },
    grid: { left: 66, right: 20, top: 16, bottom: 54 },
    xAxis: { type: "category", data: x, splitArea: { show: true }, name: "目标状态" },
    yAxis: { type: "category", data: y, splitArea: { show: true }, name: "当前状态" },
    visualMap: {
      min: 0,
      max: max || 1,
      orient: "horizontal",
      left: "center",
      bottom: 4,
      calculable: true,
      inRange: { color: ["#edf8fb", "#74add1", "#1d4e89"] },
    },
    series: [
      {
        type: "heatmap",
        data,
        label: { show: true, formatter: (p) => p.data[2].toFixed(2), color: "#111827" },
      },
    ],
  });
}

function applyAnalysisResult(data) {
  lastObservations.value = data.observations || [];
  lastHiddenStates.value = data.hidden_states || [];
  lastMeans.value = data.means || [];
  lastVariances.value = data.variances || [];
  lastTransition.value = data.transition_matrix || [];
  lastSegments.value = data.segments || [];

  drawSeries(lastObservations.value, lastHiddenStates.value, lastSegments.value);
  drawMatrix(lastTransition.value);
}

async function onFileChange(uploadFile) {
  const rawFile = uploadFile.raw;
  if (!rawFile) return;
  const form = new FormData();
  form.append("file", rawFile);

  try {
    loading.value = true;
    const { data } = await axios.post(`${API_BASE}/api/file_preview`, form, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 60000,
    });

    fileId.value = data.file_id;
    sheetOptions.value = data.sheets || [];
    columnsMap.value = data.columns_map || {};
    previewMap.value = data.preview_map || {};

    selectedSheet.value = sheetOptions.value[0] || "";
    selectedColumn.value = (columnsMap.value[selectedSheet.value] || [])[0] || "";
    ElMessage.success("文件解析成功，请选择工作表和列名");
  } catch (err) {
    const msg = err?.response?.data?.detail || err.message || "文件预览失败";
    ElMessage.error(String(msg));
    onFileRemove();
  } finally {
    loading.value = false;
  }
}

function onFileRemove() {
  fileId.value = "";
  sheetOptions.value = [];
  columnsMap.value = {};
  previewMap.value = {};
  selectedSheet.value = "";
  selectedColumn.value = "";
}

function handleSheetChange() {
  selectedColumn.value = (columnsMap.value[selectedSheet.value] || [])[0] || "";
}

async function analyze() {
  loading.value = true;
  try {
    let res;
    if (inputMode.value === "text") {
      const observations = parseTextData();
      if (nComponents.value > observations.length) throw new Error("隐藏状态数量不能超过数据点数量");
      res = await axios.post(
        `${API_BASE}/api/analyze_sequence`,
        { observations, n_components: Number(nComponents.value) || 3 },
        { timeout: 60000 },
      );
    } else {
      if (!fileId.value) throw new Error("请先上传文件");
      if (!selectedSheet.value) throw new Error("请选择工作表");
      if (!selectedColumn.value) throw new Error("请选择数据列");
      res = await axios.post(
        `${API_BASE}/api/analyze_file`,
        {
          file_id: fileId.value,
          sheet_name: selectedSheet.value,
          column_name: selectedColumn.value,
          n_components: Number(nComponents.value) || 3,
        },
        { timeout: 60000 },
      );
    }

    applyAnalysisResult(res.data);
    ElMessage.success("分析完成");
  } catch (err) {
    const msg = err?.response?.data?.detail || err.message || "分析失败";
    ElMessage.error(String(msg));
  } finally {
    loading.value = false;
  }
}

onMounted(async () => {
  observationText.value = defaultSeries();
  await nextTick();

  if (seriesChartRef.value) seriesChart = echarts.init(seriesChartRef.value);
  if (matrixChartRef.value) matrixChart = echarts.init(matrixChartRef.value);

  resizeObserver = new ResizeObserver(() => {
    seriesChart?.resize();
    matrixChart?.resize();
  });

  if (seriesChartRef.value) resizeObserver.observe(seriesChartRef.value);
  if (matrixChartRef.value) resizeObserver.observe(matrixChartRef.value);

  await analyze();
});

onBeforeUnmount(() => {
  resizeObserver?.disconnect();
  seriesChart?.dispose();
  matrixChart?.dispose();
});
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 16px;
  background: radial-gradient(circle at top right, #eff7ff 0%, #f5f8fc 45%, #f8fafc 100%);
}

.control-card,
.chart-card {
  border-radius: 12px;
}

.header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.title {
  font-size: 18px;
  font-weight: 700;
  color: #1f2937;
}

.control-form {
  margin-top: 4px;
}

.form-row {
  display: flex;
  gap: 12px;
  align-items: flex-end;
  margin-top: 8px;
}

.components-input,
.button-item {
  margin-bottom: 0;
}

.chart-row {
  margin-top: 16px;
}

.chart-title {
  font-weight: 600;
  color: #374151;
}

.insight-grid {
  margin-top: 12px;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.insight-item {
  background: #f8fbff;
  border: 1px solid #e5eef9;
  border-radius: 10px;
  padding: 10px;
}

.insight-label {
  color: #6b7280;
  font-size: 12px;
  margin-bottom: 6px;
}

.insight-value {
  color: #111827;
  font-weight: 600;
}

.chart {
  width: 100%;
  height: 430px;
}

@media (max-width: 1024px) {
  .chart {
    height: 360px;
  }

  .insight-grid {
    grid-template-columns: repeat(1, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .page {
    padding: 10px;
  }

  .header-row {
    flex-direction: column;
    align-items: flex-start;
  }

  .form-row {
    flex-wrap: wrap;
  }

  .chart {
    height: 300px;
  }
}
</style>
