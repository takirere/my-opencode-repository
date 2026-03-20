<template>
  <section class="card caregiver-page">
    <h2>时空放映机任务</h2>
    <div class="projector-step-card">
      <p class="step-title">步骤 1：创建放映任务</p>
      <div class="form-row">
        <label>患者ID</label>
        <input v-model.number="form.patient_user_id" type="number" min="1" />
        <label>素材ID</label>
        <input v-model.number="form.media_asset_id" type="number" min="1" />
        <label>引导文案</label>
        <input v-model="form.prompt_text" placeholder="例如：请回忆这张照片中的场景" />
        <label>音色</label>
        <input v-model="form.voice_name" placeholder="例如：Chelsie" />
        <button :disabled="loading" @click="submitTask">{{ loading ? "提交中..." : "发起任务" }}</button>
      </div>
      <p class="hint">后端基址：{{ apiBase }}</p>
    </div>

    <div v-if="result" class="projector-step-card" style="margin-top: 12px">
      <p class="step-title">步骤 2：执行与状态</p>
      <p>任务ID: {{ result.task_id }}</p>
      <p>
        状态：
        <span class="status-pill" :class="statusClass(taskStatus?.status || result.status)">
          {{ taskStatus?.status || result.status }}
        </span>
      </p>
      <p>执行模式: {{ result.mode || "mock" }}</p>
      <p>回调地址: {{ result.callback_endpoint || "/api/v1/projector/callback" }}</p>
      <div class="action-row">
        <button @click="refreshTask">刷新状态</button>
        <button v-if="taskStatus?.status === 'RUNNING'" :disabled="loading" @click="runNow">立即执行生成</button>
      </div>
      <p v-if="taskStatus">结果路径: {{ taskStatus.result_media_path || "-" }}</p>
      <p v-if="taskStatus?.error_message">失败原因: {{ taskStatus.error_message }}</p>

      <img
        v-if="taskStatus?.status === 'SUCCESS' && isImageResult(taskStatus.result_media_path)"
        :src="resolveMediaUrl(taskStatus.result_media_path)"
        alt="动态放映结果"
        class="projector-preview"
      />
      <video
        v-if="taskStatus?.status === 'SUCCESS' && isVideoResult(taskStatus.result_media_path)"
        :src="resolveMediaUrl(taskStatus.result_media_path)"
        class="projector-preview"
        controls
        playsinline
      />
    </div>

    <div v-if="result && result.mode === 'callback'" class="projector-step-card" style="margin-top: 12px">
      <p class="step-title">步骤 3：回调联调（验收调试）</p>
      <div class="form-row">
        <label>回调Token（可选）</label>
        <input v-model="callbackToken" placeholder="与 PROJECTOR_CALLBACK_TOKEN 一致" />
      </div>
      <div class="action-row">
        <button :disabled="loading" @click="simulateCallback('SUCCESS')">模拟回调成功</button>
        <button :disabled="loading" @click="simulateCallback('FAILED')">模拟回调失败</button>
      </div>
    </div>

    <div
      v-if="taskStatus?.status === 'SUCCESS' && isAudioResult(taskStatus.result_media_path)"
      class="projector-step-card"
      style="margin-top: 12px"
    >
      <p class="step-title">步骤 4：播放生成结果</p>
      <audio :src="resolveMediaUrl(taskStatus.result_media_path)" controls style="margin-top: 8px; width: 100%" />
    </div>

    <p v-if="error" class="error">{{ error }}</p>
  </section>
</template>

<script setup>
import { onUnmounted, reactive, ref, watch } from "vue";
import { createProjectorTask, executeProjectorTask, fetchProjectorTask, postProjectorCallback } from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();

const form = reactive({
  patient_user_id: auth.patientContextId,
  media_asset_id: 1,
  prompt_text: "请回忆这张照片中的场景",
  voice_name: "zh-CN-XiaoxiaoNeural",
});

const result = ref(null);
const taskStatus = ref(null);
const error = ref("");
const callbackToken = ref("");
const apiBase = import.meta.env.VITE_API_BASE || "/api/v1";
const origin = window.location.origin;
const loading = ref(false);
let timer = null;

watch(
  () => auth.patientContextId,
  (value) => {
    form.patient_user_id = value;
    result.value = null;
    taskStatus.value = null;
    error.value = "";
    stopPolling();
  }
);

function isAudioResult(path) {
  return Boolean(path) && (path.endsWith(".wav") || path.endsWith(".mp3"));
}

function isImageResult(path) {
  return Boolean(path) && (path.endsWith(".gif") || path.endsWith(".png") || path.endsWith(".jpg"));
}

function isVideoResult(path) {
  return Boolean(path) && (path.endsWith(".mp4") || path.endsWith(".webm"));
}

function resolveMediaUrl(path) {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${origin}${path}`;
}

function formatError(err) {
  if (err?.response?.data?.message) return `请求失败: ${err.response.data.message}`;
  if (err?.response?.data?.detail) return `请求失败: ${err.response.data.detail}`;
  if (err?.message) return `请求失败: ${err.message}`;
  return "请求失败: 未知错误";
}

function statusClass(status) {
  if (status === "SUCCESS") return "status-success";
  if (status === "FAILED") return "status-failed";
  if (status === "RUNNING") return "status-running";
  return "status-pending";
}

async function submitTask() {
  error.value = "";
  loading.value = true;
  try {
    form.patient_user_id = auth.patientContextId;
    result.value = await createProjectorTask(form);
    taskStatus.value = { ...result.value };
    startPolling();
  } catch (err) {
    console.error("Create task failed", err);
    error.value = formatError(err);
  } finally {
    loading.value = false;
  }
}

async function runNow() {
  if (!result.value) return;
  error.value = "";
  loading.value = true;
  try {
    taskStatus.value = await executeProjectorTask(result.value.task_id);
    if (["SUCCESS", "FAILED"].includes(taskStatus.value.status)) {
      stopPolling();
    }
  } catch (err) {
    console.error("Execute task failed", err);
    error.value = formatError(err);
  } finally {
    loading.value = false;
  }
}

async function refreshTask() {
  if (!result.value) return;
  error.value = "";
  try {
    taskStatus.value = await fetchProjectorTask(result.value.task_id);
    if (["SUCCESS", "FAILED"].includes(taskStatus.value.status)) {
      stopPolling();
    }
  } catch (err) {
    console.error("Fetch task failed", err);
    error.value = formatError(err);
  }
}

async function simulateCallback(status) {
  if (!result.value) return;
  error.value = "";
  loading.value = true;
  try {
    await postProjectorCallback(
      {
        task_id: result.value.task_id,
        status,
        error_message: status === "FAILED" ? "AIGC provider returned failed" : undefined,
      },
      callbackToken.value
    );
    await refreshTask();
  } catch (err) {
    console.error("Projector callback failed", err);
    error.value = formatError(err);
  } finally {
    loading.value = false;
  }
}

function startPolling() {
  stopPolling();
  timer = setInterval(() => {
    refreshTask();
  }, 1500);
}

function stopPolling() {
  if (timer) {
    clearInterval(timer);
    timer = null;
  }
}

onUnmounted(() => {
  stopPolling();
});
</script>
