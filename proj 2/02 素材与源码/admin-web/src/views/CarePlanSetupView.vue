<template>
  <section class="card caregiver-page careplan-page">
    <div class="section-head">
      <h2>老人档案与干预策略</h2>
      <button class="mini" :disabled="loading" @click="loadData">{{ loading ? "刷新中..." : "刷新" }}</button>
    </div>

    <p class="hint">请先由家属录入老人档案，再生成首周专属对话策略。</p>
    <p v-if="error" class="error">{{ error }}</p>
    <p v-if="successTip" class="success-tip">{{ successTip }}</p>

    <div class="careplan-grid">
      <article class="careplan-card">
        <h3>1) 老人档案（家属提前设置）</h3>
        <p class="hint">建议先写完整档案，再点击“保存并生成首周策略”。后续只需按周演进。</p>
        <textarea
          v-model="profileText"
          class="profile-input"
          placeholder="请描述：老人过往经历、重要亲友、常住地点、喜欢话题、容易焦虑触发点、禁忌话题等..."
        />
        <div class="action-row">
          <button :disabled="savingProfile || !profileText.trim()" @click="saveProfileOnly">
            {{ savingProfile ? "保存中..." : "仅保存档案" }}
          </button>
          <button :disabled="bootstrapping || !profileText.trim()" @click="generateInitialStrategy">
            {{ bootstrapping ? "生成中..." : "保存并生成首周策略" }}
          </button>
        </div>
      </article>

      <article class="careplan-card">
        <h3>2) 当前生效策略</h3>
        <p class="hint">若已存在策略，再次点击“生成首周策略”不会覆盖旧策略，会直接返回当前策略。</p>
        <p><strong>周次：</strong>{{ currentStrategy?.week_index || "-" }}</p>
        <p><strong>来源：</strong>{{ currentStrategy?.llm_source || "-" }}</p>
        <p><strong>更新时间：</strong>{{ formatDate(currentStrategy?.updated_at) }}</p>
        <p><strong>摘要：</strong>{{ currentStrategy?.summary_note || "-" }}</p>
        <div class="result strategy-text">
          {{ currentStrategy?.strategy_prompt || "暂无策略，请先保存档案并生成首周策略。" }}
        </div>
        <div class="action-row">
          <button :disabled="refreshing" @click="refreshWeekly">
            {{ refreshing ? "演进中..." : "触发周度演进（近7天）" }}
          </button>
        </div>
      </article>
    </div>
  </section>
</template>

<script setup>
import { onMounted, ref, watch } from "vue";
import {
  bootstrapCarePlan,
  fetchCarePlanProfile,
  fetchCurrentCarePlan,
  refreshWeeklyCarePlan,
  saveCarePlanProfile,
} from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const loading = ref(false);
const savingProfile = ref(false);
const bootstrapping = ref(false);
const refreshing = ref(false);
const error = ref("");
const successTip = ref("");

const profileText = ref("");
const currentStrategy = ref(null);

function formatDate(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "-";
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  const hh = String(d.getHours()).padStart(2, "0");
  const mm = String(d.getMinutes()).padStart(2, "0");
  return `${y}-${m}-${day} ${hh}:${mm}`;
}

async function loadData() {
  loading.value = true;
  error.value = "";
  successTip.value = "";
  try {
    const [profileRes, strategyRes] = await Promise.all([
      fetchCarePlanProfile(auth.patientContextId),
      fetchCurrentCarePlan(auth.patientContextId),
    ]);
    profileText.value = profileRes?.profile?.profile_text || "";
    currentStrategy.value = strategyRes?.strategy || null;
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "加载档案与策略失败";
  } finally {
    loading.value = false;
  }
}

async function saveProfileOnly() {
  savingProfile.value = true;
  error.value = "";
  successTip.value = "";
  try {
    await saveCarePlanProfile({
      patient_user_id: auth.patientContextId,
      profile_text: profileText.value,
    });
    successTip.value = "老人档案已保存。";
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "保存档案失败";
  } finally {
    savingProfile.value = false;
  }
}

async function generateInitialStrategy() {
  bootstrapping.value = true;
  error.value = "";
  successTip.value = "";
  try {
    const res = await bootstrapCarePlan({
      patient_user_id: auth.patientContextId,
      profile_text: profileText.value,
    });
    currentStrategy.value = res.strategy;
    successTip.value = "首周策略已生成。";
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "生成首周策略失败";
  } finally {
    bootstrapping.value = false;
  }
}

async function refreshWeekly() {
  refreshing.value = true;
  error.value = "";
  successTip.value = "";
  try {
    const res = await refreshWeeklyCarePlan({
      patient_user_id: auth.patientContextId,
      days: 7,
    });
    currentStrategy.value = res.strategy;
    successTip.value = "已生成下一周策略。";
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "周度演进失败";
  } finally {
    refreshing.value = false;
  }
}

watch(
  () => auth.patientContextId,
  () => {
    loadData();
  }
);

onMounted(loadData);
</script>

<style scoped>
.careplan-page {
  display: grid;
  gap: 12px;
}
.careplan-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}
.careplan-card {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 12px;
  background: #fbfdff;
}
.careplan-card h3 {
  margin: 0 0 10px;
}
.profile-input {
  width: 100%;
  min-height: 220px;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 12px;
  font-size: 15px;
  line-height: 1.6;
  resize: vertical;
  font-family: inherit;
}
.strategy-text {
  white-space: pre-wrap;
  line-height: 1.7;
  min-height: 180px;
}
@media (max-width: 1100px) {
  .careplan-grid {
    grid-template-columns: 1fr;
  }
}
</style>
