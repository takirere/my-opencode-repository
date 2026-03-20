<template>
  <section class="card patient-page">
    <header class="mailbox-head">
      <div>
        <h2>记忆影像干预</h2>
        <p class="hint">上传一张老照片，生成动态回忆短视频。</p>
      </div>
    </header>

    <div class="projector-step-card" style="margin-top: 12px">
      <p class="step-title" style="font-size: 1.2rem; font-weight: bold; margin-bottom: 12px;">步骤 1：上传老照片</p>
      <div class="form-row">
        <label style="font-size: 1.1rem; font-weight: 500;">照片文件</label>
        <input type="file" accept=".jpg,.jpeg,.png,.webp" @change="onFileChange" style="font-size: 1rem; padding: 8px;" />
        <label style="font-size: 1.1rem; font-weight: 500; margin-top: 8px;">照片标题</label>
        <input v-model="form.title" placeholder="例如：年轻时全家福" style="font-size: 1.1rem; padding: 10px;" />
        <label style="font-size: 1.1rem; font-weight: 500; margin-top: 8px;">视频引导语（可选）</label>
        <input v-model="form.prompt_text" placeholder="例如：请让人物自然微笑" style="font-size: 1.1rem; padding: 10px;" />
        <button :disabled="generating" @click="submitTask" class="primary-btn" style="font-size: 1.2rem; padding: 12px 24px; margin-top: 16px; width: 100%;">
          {{ generating ? "生成中，请耐心等待..." : "开始生成动态视频" }}
        </button>
      </div>
    </div>

    <div v-if="result && taskStatus?.status !== 'SUCCESS'" class="projector-step-card" style="margin-top: 12px">
      <p class="step-title" style="font-size: 1.2rem; font-weight: bold; margin-bottom: 12px;">步骤 2：任务进度</p>
      <div style="font-size: 1.1rem; line-height: 1.6;">
        <p>任务状态：
          <span class="status-pill" :class="statusClass(taskStatus?.status || result.status)" style="font-size: 1rem; padding: 4px 8px;">
            {{ translateStatus(taskStatus?.status || result.status) }}
          </span>
        </p>
        <p v-if="taskStatus?.error_message" class="error" style="color: #d32f2f; margin-top: 8px;">失败原因：{{ taskStatus.error_message }}</p>
      </div>
      
      <div class="action-row" style="margin-top: 16px;">
        <button class="mini" :disabled="refreshing || generating" @click="refreshTask" style="font-size: 1.1rem; padding: 10px 20px;">
          {{ refreshing ? "刷新中..." : "刷新状态" }}
        </button>
        <button v-if="taskStatus?.status === 'FAILED'" class="mini" :disabled="generating" @click="runNow" style="font-size: 1.1rem; padding: 10px 20px; background-color: #ff9800; color: white; border: none; border-radius: 4px;">重新执行</button>
      </div>
    </div>

    <div v-if="taskStatus?.status === 'SUCCESS'" class="projector-step-card" style="margin-top: 12px; text-align: center;">
      <p class="step-title" style="font-size: 1.2rem; font-weight: bold; margin-bottom: 16px; color: #4caf50;">✓ 生成成功，请观看视频</p>
      <video
        v-if="isVideoResult(taskStatus.result_media_path)"
        :src="resolveMediaUrl(taskStatus.result_media_path)"
        class="projector-preview"
        controls
        playsinline
        style="width: 100%; max-width: 600px; border-radius: 12px; box-shadow: 0 6px 12px rgba(0,0,0,0.15);"
      />
      <img
        v-else-if="isImageResult(taskStatus.result_media_path)"
        :src="resolveMediaUrl(taskStatus.result_media_path)"
        alt="回忆影像"
        class="projector-preview"
        style="width: 100%; max-width: 600px; border-radius: 12px; box-shadow: 0 6px 12px rgba(0,0,0,0.15);"
      />
      <div style="margin-top: 16px;">
         <button @click="resetState" style="font-size: 1.1rem; padding: 10px 24px; background-color: #f5f5f5; border: 1px solid #ddd; border-radius: 8px;">制作下一个视频</button>
      </div>
    </div>

    <p v-if="successMessage" class="success-tip" style="font-size: 1.1rem; padding: 12px; background-color: #e8f5e9; color: #2e7d32; border-radius: 8px; margin-top: 16px;">{{ successMessage }}</p>
    <p v-if="error" class="error" style="font-size: 1.1rem; padding: 12px; background-color: #ffebee; color: #c62828; border-radius: 8px; margin-top: 16px;">{{ error }}</p>
  </section>
</template>

<script setup>
import { onUnmounted, reactive, ref, watch } from "vue";
import {
  createMedia,
  createProjectorTask,
  executeProjectorTask,
  fetchProjectorTask,
  uploadMediaFile,
} from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const origin = window.location.origin;

const form = reactive({
  title: "",
  prompt_text: "请让照片中的人物和场景自然动态化，画面温和稳定。",
});

const selectedFile = ref(null);
const uploadPath = ref("");
const mediaAssetId = ref(0);
const result = ref(null);
const taskStatus = ref(null);
const generating = ref(false);
const refreshing = ref(false);
const error = ref("");
const successMessage = ref("");
let timer = null;

watch(
  () => auth.patientContextId,
  () => {
    resetState();
  }
);

function resetState() {
  uploadPath.value = "";
  mediaAssetId.value = 0;
  result.value = null;
  taskStatus.value = null;
  error.value = "";
  successMessage.value = "";
  stopPolling();
}

function onFileChange(event) {
  selectedFile.value = event.target.files?.[0] || null;
  if (!form.title && selectedFile.value?.name) {
    form.title = selectedFile.value.name;
  }
}

function resolveMediaUrl(path) {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${origin}${path}`;
}

function isVideoResult(path) {
  return Boolean(path) && (path.endsWith(".mp4") || path.endsWith(".webm"));
}

function isImageResult(path) {
  return Boolean(path) && (path.endsWith(".gif") || path.endsWith(".png") || path.endsWith(".jpg"));
}

function translateStatus(status) {
  const map = {
    "PENDING": "排队中",
    "RUNNING": "正在生成，请稍候...",
    "SUCCESS": "生成成功",
    "FAILED": "生成失败"
  };
  return map[status] || status;
}

function statusClass(status) {
  if (status === "SUCCESS") return "status-success";
  if (status === "FAILED") return "status-failed";
  if (status === "RUNNING") return "status-running";
  return "status-pending";
}

function formatError(err) {
  if (err?.code === "ECONNABORTED" || /timeout/i.test(err?.message || "")) {
    return "请求超时：任务可能仍在后台生成中，请稍后点“刷新状态”。";
  }
  if (err?.response?.data?.message) return `请求失败: ${err.response.data.message}`;
  if (err?.response?.data?.detail) return `请求失败: ${err.response.data.detail}`;
  if (err?.message) return `请求失败: ${err.message}`;
  return "请求失败: 未知错误";
}

function startPolling() {
  stopPolling();
  timer = setInterval(() => {
    refreshTask();
  }, 5000);
}

function stopPolling() {
  if (timer) {
    clearInterval(timer);
    timer = null;
  }
}

async function refreshTask() {
  if (!result.value?.task_id || refreshing.value) return;
  refreshing.value = true;
  try {
    taskStatus.value = await fetchProjectorTask(result.value.task_id);
    if (["SUCCESS", "FAILED"].includes(taskStatus.value.status)) {
      stopPolling();
    }
  } catch (err) {
    error.value = formatError(err);
    stopPolling();
  } finally {
    // Add a slight delay so the user can see the "refreshing..." text even if the API is fast
    setTimeout(() => {
      refreshing.value = false;
    }, 500);
  }
}

async function runNow() {
  if (!result.value?.task_id) return;

  const currentStatus = taskStatus.value?.status || result.value?.status;
  if (currentStatus === "RUNNING") {
    error.value = "";
    successMessage.value = "任务已在后台生成中，无需重复执行；可点击“刷新状态”查看最新进度。";
    await refreshTask();
    return;
  }

  generating.value = true;
  error.value = "";
  successMessage.value = "已重新提交生成请求，请耐心等待...";
  try {
    taskStatus.value = await executeProjectorTask(result.value.task_id);
    startPolling();
  } catch (err) {
    error.value = formatError(err);
  } finally {
    generating.value = false;
  }
}

async function submitTask() {
  if (!selectedFile.value) {
    error.value = "请先选择一张照片。";
    return;
  }

  generating.value = true;
  error.value = "";
  successMessage.value = "";

  try {
    const uploadRes = await uploadMediaFile(selectedFile.value);
    uploadPath.value = uploadRes.file_path;

    const mediaRes = await createMedia({
      patient_user_id: auth.patientContextId,
      asset_type: "PHOTO",
      title: form.title?.trim() || selectedFile.value.name,
      description: "",
      file_path: uploadRes.file_path,
      thumbnail_path: null,
      location_text: "",
    });
    mediaAssetId.value = mediaRes.id;

    result.value = await createProjectorTask({
      patient_user_id: auth.patientContextId,
      media_asset_id: mediaRes.id,
      prompt_text: form.prompt_text?.trim() || undefined,
      voice_name: "Chelsie",
    });
    taskStatus.value = { ...result.value };
    successMessage.value = "任务已提交，系统正在生成视频。";
    startPolling();
  } catch (err) {
    error.value = formatError(err);
  } finally {
    generating.value = false;
  }
}

onUnmounted(() => {
  stopPolling();
});
</script>

<style scoped>
.projector-preview {
  max-width: 100%;
  height: auto;
  border-radius: 8px;
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
  display: block;
  margin: 0 auto;
}
</style>
