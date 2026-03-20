<template>
  <section class="card caregiver-page">
    <h2>记忆档案室</h2>
    <div class="action-row" style="margin-bottom: 10px">
      <button class="mini" :class="{ 'switch-active': viewMode === 'table' }" @click="viewMode = 'table'">表格视图</button>
      <button class="mini" :class="{ 'switch-active': viewMode === 'card' }" @click="viewMode = 'card'">卡片视图</button>
    </div>
    <div class="form-row" style="margin-bottom: 12px">
      <label>上传素材文件</label>
      <input type="file" @change="onFileChange" />
      <label>标题</label>
      <input v-model="createForm.title" placeholder="如：老家院子合影" />
      <label>类型</label>
      <select v-model="createForm.asset_type">
        <option value="PHOTO">PHOTO</option>
        <option value="AUDIO">AUDIO</option>
      </select>
      <button :disabled="uploading" @click="uploadAndCreate">{{ uploading ? "上传中..." : "上传并建档" }}</button>
      <p v-if="uploadPath" class="hint">已上传路径：{{ uploadPath }}</p>
      <p v-if="successMessage" class="success-tip">{{ successMessage }}</p>
    </div>

    <div v-if="viewMode === 'table'" class="table-wrap">
      <table :class="{ 'table-flash': listFlash }">
        <thead>
          <tr>
            <th>ID</th>
            <th>标题</th>
            <th>类型</th>
            <th>路径</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id">
            <td>{{ item.id }}</td>
            <td>{{ item.title }}</td>
            <td>{{ item.asset_type }}</td>
            <td>{{ item.file_path }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-else class="media-card-list" :class="{ 'table-flash': listFlash }">
      <article v-for="item in items" :key="item.id" class="media-card-item">
        <p><strong>ID:</strong> {{ item.id }}</p>
        <p><strong>标题:</strong> {{ item.title || "(未命名)" }}</p>
        <p><strong>类型:</strong> {{ item.asset_type }}</p>
        <p><strong>路径:</strong> {{ item.file_path }}</p>
      </article>
    </div>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from "vue";
import { createMedia, fetchMediaList, uploadMediaFile } from "../api/client";
import { useUiStore } from "../stores/ui";
import { useAuthStore } from "../stores/auth";

const items = ref([]);
const selectedFile = ref(null);
const uploadPath = ref("");
const uploading = ref(false);
const successMessage = ref("");
const listFlash = ref(false);
const viewMode = ref(window.innerWidth <= 900 ? "card" : "table");
const ui = useUiStore();
const auth = useAuthStore();
const createForm = reactive({
  patient_user_id: auth.patientContextId,
  asset_type: "PHOTO",
  title: "",
  description: "",
  file_path: "",
  thumbnail_path: null,
  location_text: "",
});

function onFileChange(event) {
  const file = event.target.files?.[0] || null;
  selectedFile.value = file;
}

async function loadList() {
  const data = await fetchMediaList(auth.patientContextId);
  items.value = data.items;
}

watch(
  () => auth.patientContextId,
  async (value) => {
    createForm.patient_user_id = value;
    await loadList();
  }
);

function flashList() {
  listFlash.value = true;
  setTimeout(() => {
    listFlash.value = false;
  }, 800);
}

async function uploadAndCreate() {
  if (!selectedFile.value) {
    ui.showError("请先选择要上传的文件");
    return;
  }
  uploading.value = true;
  successMessage.value = "";
  ui.clearError();
  try {
    const uploadRes = await uploadMediaFile(selectedFile.value);
    uploadPath.value = uploadRes.file_path;

    await createMedia({
      ...createForm,
      patient_user_id: auth.patientContextId,
      title: createForm.title || selectedFile.value.name,
      file_path: uploadRes.file_path,
    });

    createForm.title = "";
    createForm.description = "";
    createForm.location_text = "";
    selectedFile.value = null;
    await loadList();
    flashList();
    successMessage.value = "上传并建档成功，列表已刷新。";
  } catch (error) {
    console.error("Upload and create media failed", error);
    const requestId = error?.response?.data?.request_id || error?.response?.headers?.["x-request-id"] || "";
    const msg =
      error?.response?.data?.message ||
      error?.response?.data?.detail ||
      error?.message ||
      "上传失败";
    ui.showError(msg, requestId);
  } finally {
    uploading.value = false;
  }
}

onMounted(async () => {
  try {
    await loadList();
  } catch (error) {
    console.error("Load media failed", error);
  }
});
</script>
