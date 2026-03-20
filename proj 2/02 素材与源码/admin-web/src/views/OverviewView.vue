<template>
  <section class="card caregiver-page">
    <div class="section-head">
      <h2>认知状态概览</h2>
      <router-link to="/care-plan" class="mini quick-link">档案与策略设置</router-link>
    </div>
    <div class="kpi-grid">
      <article class="kpi-card">
        <p class="kpi-label">患者数</p>
        <p class="kpi-value">{{ overview.patient_count }}</p>
      </article>
      <article class="kpi-card">
        <p class="kpi-label">素材数</p>
        <p class="kpi-value">{{ overview.media_count }}</p>
      </article>
      <article class="kpi-card">
        <p class="kpi-label">评估记录</p>
        <p class="kpi-value">{{ overview.assessment_count }}</p>
      </article>
      <article class="kpi-card">
        <p class="kpi-label">放映成功</p>
        <p class="kpi-value">{{ overview.projector_success_count }}</p>
      </article>
      <article class="kpi-card">
        <p class="kpi-label">放映失败</p>
        <p class="kpi-value">{{ overview.projector_failed_count }}</p>
      </article>
      <article class="kpi-card">
        <p class="kpi-label">LLM直连次数</p>
        <p class="kpi-value">{{ overview.llm_source_qwen_count }}</p>
      </article>
    </div>

    <div class="trend-box">
      <div class="trend-head">
        <h3>素材类型分布</h3>
      </div>
      <div class="bar-list">
        <div v-for="item in distribution.media_type_distribution" :key="`media-${item.label}`" class="bar-item">
          <div class="bar-meta">
            <span>{{ item.label }}</span>
            <strong>{{ item.value }}</strong>
          </div>
          <div class="bar-track">
            <div class="bar-fill" :style="barWidth(item.value, maxMediaValue)" />
          </div>
        </div>
      </div>
    </div>

    <div class="trend-box">
      <div class="trend-head">
        <h3>放映任务状态分布</h3>
      </div>
      <div class="bar-list">
        <div
          v-for="item in distribution.projector_status_distribution"
          :key="`projector-${item.label}`"
          class="bar-item"
        >
          <div class="bar-meta">
            <span>{{ item.label }}</span>
            <strong>{{ item.value }}</strong>
          </div>
          <div class="bar-track">
            <div class="bar-fill" :style="barWidth(item.value, maxProjectorValue)" />
          </div>
        </div>
      </div>
    </div>

    <div class="trend-box">
      <div class="trend-head">
        <h3>趋势（{{ granularityLabel }}）</h3>
        <div class="action-row">
          <button class="mini" :class="{ 'switch-active': trend.granularity === 'day' }" @click="loadTrend('day')">日</button>
          <button class="mini" :class="{ 'switch-active': trend.granularity === 'week' }" @click="loadTrend('week')">周</button>
        </div>
      </div>
      <div class="table-wrap">
        <table class="trend-table">
          <thead>
            <tr>
              <th>日期</th>
              <th>平均分</th>
              <th>会话数</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in trend.points" :key="p.date">
              <td>{{ p.date }}</td>
              <td>{{ p.avg_total_score }}</td>
              <td>{{ p.session_count }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, watch } from "vue";
import { fetchDistribution, fetchOverview, fetchTrend } from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();

const overview = reactive({
  patient_count: 0,
  media_count: 0,
  assessment_count: 0,
  projector_success_count: 0,
  projector_failed_count: 0,
  llm_source_qwen_count: 0,
  llm_source_fallback_count: 0,
});

const trend = reactive({
  granularity: "day",
  points: [],
});

const distribution = reactive({
  media_type_distribution: [],
  projector_status_distribution: [],
});

const granularityLabel = computed(() => (trend.granularity === "week" ? "周" : "日"));
const maxMediaValue = computed(() => Math.max(1, ...distribution.media_type_distribution.map((x) => x.value || 0)));
const maxProjectorValue = computed(() =>
  Math.max(1, ...distribution.projector_status_distribution.map((x) => x.value || 0))
);

function barWidth(value, maxValue) {
  const pct = Math.max(6, Math.round(((value || 0) / (maxValue || 1)) * 100));
  return { width: `${pct}%` };
}

async function loadTrend(granularity) {
  try {
    const data = await fetchTrend(auth.patientContextId, granularity);
    trend.granularity = data.granularity;
    trend.points = data.points;
  } catch (error) {
    console.error("Load trend failed", error);
  }
}

async function loadAll() {
  try {
    const data = await fetchOverview();
    Object.assign(overview, data);
    const dist = await fetchDistribution(auth.patientContextId);
    distribution.media_type_distribution = dist.media_type_distribution;
    distribution.projector_status_distribution = dist.projector_status_distribution;
    await loadTrend("day");
  } catch (error) {
    console.error("Load overview failed", error);
  }
}

watch(
  () => auth.patientContextId,
  () => {
    loadAll();
  }
);

onMounted(loadAll);
</script>
