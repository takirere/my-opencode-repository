<template>
  <section class="card caregiver-page care-dashboard">
    <div class="section-head">
      <h2>家属数据看板</h2>
      <div class="action-row">
        <button class="mini" :disabled="loading" @click="loadAll">{{ loading ? "刷新中..." : "刷新" }}</button>
      </div>
    </div>

    <p class="hint">查看老人训练打卡、评分走势与当日详细记录。</p>
    <p v-if="error" class="error">{{ error }}</p>

    <div class="panel-grid">
      <article class="panel-card">
        <div class="panel-head">
          <h3>认知评分走势</h3>
          <select v-model.number="seriesDays" @change="loadScoreSeries">
            <option :value="30">近30天</option>
            <option :value="90">近90天</option>
            <option :value="180">近180天</option>
          </select>
        </div>
        <v-chart class="score-chart" :option="chartOption" autoresize />
      </article>

      <article class="panel-card">
        <div class="panel-head">
          <h3>打卡日历</h3>
          <div class="calendar-month-switch">
            <button class="mini" @click="goMonth(-1)">上月</button>
            <strong>{{ calendarYear }}-{{ String(calendarMonth).padStart(2, "0") }}</strong>
            <button class="mini" @click="goMonth(1)">下月</button>
          </div>
        </div>

        <VCalendar
          expanded
          :attributes="calendarAttrs"
          :model-value="selectedDateObj"
          @update:model-value="onCalendarPick"
        />
      </article>
    </div>

    <article class="panel-card day-report" v-if="dayDetail.date">
      <div class="panel-head">
        <h3>当日训练报告（{{ dayDetail.date }}）</h3>
      </div>

      <div class="report-kpis">
        <div class="kpi-mini">
          <span>会话数</span>
          <strong>{{ dayDetail.session_count }}</strong>
        </div>
        <div class="kpi-mini">
          <span>用户发言</span>
          <strong>{{ dayDetail.user_message_count }}</strong>
        </div>
        <div class="kpi-mini">
          <span>助手发言</span>
          <strong>{{ dayDetail.assistant_message_count }}</strong>
        </div>
        <div class="kpi-mini">
          <span>平均总分</span>
          <strong>{{ dayDetail.avg_total_score ?? "-" }}</strong>
        </div>
      </div>

      <p class="report-summary">{{ dayDetail.summary_text }}</p>

      <div class="table-wrap" v-if="dayDetail.scores?.length">
        <table class="trend-table">
          <thead>
            <tr>
              <th>时间</th>
              <th>总分</th>
              <th>记忆</th>
              <th>定向</th>
              <th>语言</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="score in dayDetail.scores" :key="score.snapshot_id">
              <td>{{ formatDateTime(score.created_at) }}</td>
              <td>{{ score.total_score }}</td>
              <td>{{ score.memory_score }}</td>
              <td>{{ score.orientation_score }}</td>
              <td>{{ score.language_score }}</td>
              <td>{{ score.mood_tag || "-" }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="history-chat" v-if="dayDetail.messages?.length">
        <div
          v-for="msg in dayDetail.messages.slice(-12)"
          :key="msg.id"
          class="history-msg"
          :class="msg.role === 'USER' ? 'msg-user' : 'msg-bot'"
        >
          <span class="role-label">{{ msg.role === "USER" ? "我" : "陪伴助手" }}</span>
          <p>{{ msg.content }}</p>
        </div>
      </div>
    </article>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { LineChart } from "echarts/charts";
import { GridComponent, LegendComponent, TooltipComponent } from "echarts/components";
import VChart from "vue-echarts";

import {
  fetchDashboardCalendar,
  fetchDashboardDayDetail,
  fetchDashboardScoreSeries,
} from "../api/client";
import { useAuthStore } from "../stores/auth";

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent, LegendComponent]);

const auth = useAuthStore();
const loading = ref(false);
const error = ref("");
const seriesDays = ref(90);

const now = new Date();
const calendarYear = ref(now.getFullYear());
const calendarMonth = ref(now.getMonth() + 1);
const selectedDate = ref(`${calendarYear.value}-${String(calendarMonth.value).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`);

const series = reactive({ points: [] });
const calendarDays = ref([]);
const dayDetail = reactive({
  date: "",
  session_count: 0,
  user_message_count: 0,
  assistant_message_count: 0,
  avg_total_score: null,
  summary_text: "",
  scores: [],
  messages: [],
});

const chartOption = computed(() => ({
  tooltip: { trigger: "axis" },
  legend: { data: ["平均总分", "会话数"] },
  grid: { left: 42, right: 24, top: 42, bottom: 36 },
  xAxis: {
    type: "category",
    boundaryGap: false,
    data: series.points.map((p) => p.date),
  },
  yAxis: [
    { type: "value", name: "平均总分", min: 0, max: 100 },
    { type: "value", name: "会话数", minInterval: 1 },
  ],
  series: [
    {
      name: "平均总分",
      type: "line",
      smooth: true,
      symbolSize: 8,
      data: series.points.map((p) => p.avg_total_score),
      areaStyle: { opacity: 0.16 },
    },
    {
      name: "会话数",
      type: "line",
      yAxisIndex: 1,
      smooth: true,
      symbolSize: 6,
      data: series.points.map((p) => p.session_count),
    },
  ],
}));

const calendarAttrs = computed(() => {
  return (calendarDays.value || [])
    .filter((d) => d.has_checkin)
    .map((d) => ({
      key: d.date,
      dates: new Date(`${d.date}T00:00:00`),
      dot: {
        color: d.avg_total_score != null && d.avg_total_score >= 75 ? "#2f855a" : "#d97746",
      },
      popover: {
        label: `打卡 ${d.session_count} 次，均分 ${d.avg_total_score ?? "-"}`,
      },
    }));
});

const selectedDateObj = computed(() => {
  if (!selectedDate.value) return null;
  return new Date(`${selectedDate.value}T00:00:00`);
});

function toDateText(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function formatDateTime(value) {
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "-";
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  const hh = String(d.getHours()).padStart(2, "0");
  const mm = String(d.getMinutes()).padStart(2, "0");
  return `${y}-${m}-${day} ${hh}:${mm}`;
}

async function loadScoreSeries() {
  const data = await fetchDashboardScoreSeries(auth.patientContextId, seriesDays.value);
  series.points = data.points || [];
}

async function loadCalendar() {
  const data = await fetchDashboardCalendar(auth.patientContextId, calendarYear.value, calendarMonth.value);
  calendarDays.value = data.days || [];
}

async function loadDayDetail() {
  const data = await fetchDashboardDayDetail(auth.patientContextId, selectedDate.value);
  Object.assign(dayDetail, data);
}

function onCalendarPick(day) {
  if (!day) return;
  selectedDate.value = toDateText(new Date(day));
  loadDayDetail().catch((e) => {
    error.value = e?.response?.data?.detail || e?.message || "加载日详情失败";
  });
}

function goMonth(offset) {
  const base = new Date(calendarYear.value, calendarMonth.value - 1, 1);
  base.setMonth(base.getMonth() + offset);
  calendarYear.value = base.getFullYear();
  calendarMonth.value = base.getMonth() + 1;
  loadCalendar().catch((e) => {
    error.value = e?.response?.data?.detail || e?.message || "加载月历失败";
  });
}

async function loadAll() {
  loading.value = true;
  error.value = "";
  try {
    await Promise.all([loadScoreSeries(), loadCalendar(), loadDayDetail()]);
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "加载看板失败";
  } finally {
    loading.value = false;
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

<style scoped>
.care-dashboard {
  display: grid;
  gap: 14px;
}
.panel-grid {
  display: grid;
  grid-template-columns: 1.25fr 1fr;
  gap: 14px;
}
.panel-card {
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 12px;
  background: #fbfdff;
}
.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}
.panel-head h3 {
  margin: 0;
}
.score-chart {
  width: 100%;
  height: 300px;
}
.calendar-month-switch {
  display: flex;
  align-items: center;
  gap: 8px;
}
.day-report {
  margin-top: 4px;
}
.report-kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 10px;
}
.kpi-mini {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 8px;
  background: #fff;
}
.kpi-mini span {
  display: block;
  color: #5f7390;
  font-size: 12px;
}
.kpi-mini strong {
  font-size: 18px;
  color: #1f4e7e;
}
.report-summary {
  margin: 8px 0 12px;
}
.history-chat {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 320px;
  overflow-y: auto;
  padding: 12px;
  background: #fbfbfb;
  border-radius: 8px;
  border: 1px solid var(--line);
}
.history-msg {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.history-msg.msg-bot {
  color: var(--brand);
}
.role-label {
  font-size: 0.85em;
  font-weight: bold;
  opacity: 0.8;
}
.history-msg p {
  margin: 0;
  line-height: 1.5;
  background: #fff;
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid var(--line);
}
@media (max-width: 1100px) {
  .panel-grid {
    grid-template-columns: 1fr;
  }
  .report-kpis {
    grid-template-columns: 1fr 1fr;
  }
}
</style>
