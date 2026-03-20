<template>
  <div class="page">
    <el-card class="control-card" shadow="never">
      <template #header>
        <div class="header-row">
          <span class="title">HMM Regime Analyzer</span>
          <el-tag type="success">API Ready</el-tag>
        </div>
      </template>

      <el-form label-position="top" class="control-form">
        <el-form-item label="Data Source">
          <el-radio-group v-model="inputMode">
            <el-radio-button label="text">Text</el-radio-button>
            <el-radio-button label="file">CSV/Excel Upload</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <template v-if="inputMode === 'text'">
          <el-form-item label="Observations (comma / whitespace separated)">
            <el-input
              v-model="observationText"
              type="textarea"
              :rows="6"
              resize="vertical"
              placeholder="e.g. 0.01, -0.02, 0.03, ..."
            />
          </el-form-item>
        </template>

        <template v-else>
          <el-form-item label="Upload CSV/XLS/XLSX">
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
              <div class="el-upload__text">Drop file here or <em>click to upload</em></div>
              <template #tip>
                <div class="el-upload__tip">Supports csv/xls/xlsx, choose sheet and column after preview.</div>
              </template>
            </el-upload>
          </el-form-item>

          <el-row :gutter="12">
            <el-col :xs="24" :md="12">
              <el-form-item label="Sheet">
                <el-select v-model="selectedSheet" placeholder="Select sheet" :disabled="sheetOptions.length === 0" @change="handleSheetChange">
                  <el-option v-for="s in sheetOptions" :key="s" :label="s" :value="s" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :xs="24" :md="12">
              <el-form-item label="Column">
                <el-select v-model="selectedColumn" placeholder="Select column" :disabled="columnOptions.length === 0">
                  <el-option v-for="c in columnOptions" :key="c" :label="c" :value="c" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>

          <el-table v-if="previewRows.length" :data="previewRows" size="small" border max-height="220">
            <el-table-column v-for="col in previewColumns" :key="col" :prop="col" :label="col" min-width="110" />
          </el-table>
        </template>

        <div class="form-row">
          <el-form-item label="Hidden States (n_components)" class="components-input">
            <el-input-number v-model="nComponents" :min="1" :max="12" controls-position="right" />
          </el-form-item>

          <el-form-item label=" " class="button-item">
            <el-button type="primary" :loading="loading" @click="analyze">Analyze</el-button>
          </el-form-item>
        </div>
      </el-form>
    </el-card>

    <el-row :gutter="16" class="chart-row">
      <el-col :xs="24" :lg="16">
        <el-card class="chart-card" shadow="never">
          <template #header><div class="chart-title">Observation Series with Hidden-State Background</div></template>
          <div ref="seriesChartRef" class="chart" />
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="8">
        <el-card class="chart-card" shadow="never">
          <template #header><div class="chart-title">Transition Matrix</div></template>
          <div ref="matrixChartRef" class="chart" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="chart-row">
      <el-col :span="24">
        <el-card class="chart-card" shadow="never">
          <template #header><div class="chart-title">State Statistics (Means / Variances)</div></template>
          <el-table :data="stateStats" border size="small">
            <el-table-column prop="state" label="State" width="100" />
            <el-table-column prop="mean" label="Mean" />
            <el-table-column prop="variance" label="Variance" />
            <el-table-column prop="count" label="Count" />
            <el-table-column prop="ratio" label="Ratio" />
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

const API_BASE = "http://localhost:8000";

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

const stateStats = computed(() => {
  if (!lastHiddenStates.value.length) return [];
  const total = lastHiddenStates.value.length;
  return lastMeans.value.map((m, idx) => {
    const count = lastHiddenStates.value.filter((s) => s === idx).length;
    return {
      state: `S${idx}`,
      mean: Number(m).toFixed(6),
      variance: Number(lastVariances.value[idx] ?? 0).toFixed(6),
      count,
      ratio: `${((count / total) * 100).toFixed(2)}%`,
    };
  });
});

function defaultSeries() {
  const arr = [];
  for (let i = 0; i < 100; i += 1) arr.push((Math.random() - 0.5) * 0.02);
  for (let i = 0; i < 100; i += 1) arr.push((Math.random() - 0.5) * 0.08);
  for (let i = 0; i < 100; i += 1) arr.push(0.02 + (Math.random() - 0.5) * 0.03);
  return arr.map((v) => v.toFixed(4)).join(", ");
}

function parseTextData() {
  const arr = observationText.value
    .split(/[,\s]+/)
    .map((s) => s.trim())
    .filter(Boolean)
    .map((s) => Number(s));
  if (arr.length < 2) throw new Error("Need at least 2 values");
  if (arr.some((v) => Number.isNaN(v) || !Number.isFinite(v))) throw new Error("Invalid numeric values found");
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
  const colors = ["rgba(42, 157, 143, 0.18)", "rgba(244, 162, 97, 0.18)", "rgba(230, 57, 70, 0.18)", "rgba(69, 123, 157, 0.18)"];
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
    xAxis: { type: "category", data: xData, boundaryGap: false, name: "t" },
    yAxis: { type: "value", scale: true, name: "obs", splitLine: { lineStyle: { type: "dashed" } } },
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
    tooltip: { formatter: (p) => `From ${y[p.data[1]]} -> To ${x[p.data[0]]}: ${p.data[2].toFixed(4)}` },
    grid: { left: 66, right: 20, top: 16, bottom: 54 },
    xAxis: { type: "category", data: x, splitArea: { show: true } },
    yAxis: { type: "category", data: y, splitArea: { show: true } },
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

  drawSeries(lastObservations.value, lastHiddenStates.value, data.segments || []);
  drawMatrix(data.transition_matrix || []);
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
    ElMessage.success("File parsed successfully");
  } catch (err) {
    const msg = err?.response?.data?.detail || err.message || "File preview failed";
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
      if (nComponents.value > observations.length) throw new Error("n_components cannot exceed series length");
      res = await axios.post(
        `${API_BASE}/api/analyze_sequence`,
        { observations, n_components: Number(nComponents.value) || 3 },
        { timeout: 60000 },
      );
    } else {
      if (!fileId.value) throw new Error("Please upload a file first");
      if (!selectedSheet.value) throw new Error("Please select sheet");
      if (!selectedColumn.value) throw new Error("Please select column");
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
    ElMessage.success("Analysis completed");
  } catch (err) {
    const msg = err?.response?.data?.detail || err.message || "Analyze failed";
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

.chart {
  width: 100%;
  height: 430px;
}

@media (max-width: 1024px) {
  .chart {
    height: 360px;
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
