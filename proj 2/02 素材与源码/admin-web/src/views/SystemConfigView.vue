<template>
  <section class="card caregiver-page">
    <h2>AI 服务配置</h2>
    <p class="hint">后端基址：{{ apiBase }}</p>

    <div class="config-section-card">
      <div class="section-head">
        <h3>LLM 配置与测试</h3>
        <button class="mini" @click="toggleSection('llm')">{{ sections.llm ? "收起" : "展开" }}</button>
      </div>
      <div v-if="sections.llm" class="form-row">
        <label>Provider</label>
        <select v-model="form.provider">
          <option value="mock">mock</option>
          <option value="qwen">qwen</option>
        </select>

        <label>API Base</label>
        <input v-model="form.api_base" placeholder="https://dashscope.aliyuncs.com/compatible-mode/v1" />

        <label>Model</label>
        <input v-model="form.model" placeholder="qwen-turbo" />

        <label>API Key</label>
        <input v-model="form.api_key" type="password" placeholder="sk-..." />

        <button @click="save">保存配置</button>
        <label>连通性测试</label>
        <input v-model="testText" placeholder="输入一段测试文本" />
        <button @click="runTest">测试回复</button>
      </div>
      <div class="result" v-if="sections.llm && current">
        <p>当前 Provider: {{ current.provider }}</p>
        <p>当前 Model: {{ current.model }}</p>
        <p>API Key: {{ current.api_key_masked || "(未设置)" }}</p>
        <p>状态: {{ current.enabled ? "已启用" : "未启用" }}</p>
      </div>
      <div class="result" v-if="sections.llm && testReply">
        <p>测试回复: {{ testReply }}</p>
      </div>
    </div>

    <div class="config-section-card">
      <div class="section-head">
        <h3>系统健康检查</h3>
        <button class="mini" @click="toggleSection('health')">{{ sections.health ? "收起" : "展开" }}</button>
      </div>
      <div v-if="sections.health" class="form-row">
        <button :disabled="healthLoading" @click="runHealthCheck">
          {{ healthLoading ? "检查中..." : "检查 MySQL / Neo4j / LLM / TTS" }}
        </button>
      </div>
      <div v-if="sections.health && health" class="result">
        <p>
          MySQL：<span :class="health.mysql ? 'status-ok' : 'status-bad'">{{ health.mysql ? "正常" : "异常" }}</span>
        </p>
        <p>
          Neo4j：<span :class="health.neo4j ? 'status-ok' : 'status-bad'">{{ health.neo4j ? "正常" : "异常" }}</span>
        </p>
        <p>
          LLM：<span :class="health.llm ? 'status-ok' : 'status-bad'">{{ health.llm ? "正常" : "异常" }}</span>
          （{{ health.llm_detail }}）
        </p>
        <p>
          TTS：<span :class="health.tts ? 'status-ok' : 'status-bad'">{{ health.tts ? "正常" : "异常" }}</span>
          （{{ health.tts_detail }}）
        </p>
      </div>
    </div>

    <div class="config-section-card">
      <div class="section-head">
        <h3>TTS 配置与测试</h3>
        <button class="mini" @click="toggleSection('tts')">{{ sections.tts ? "收起" : "展开" }}</button>
      </div>
      <div v-if="sections.tts" class="form-row">
        <label>Provider</label>
        <select v-model="ttsForm.provider">
          <option value="mock">mock</option>
          <option value="qwen">qwen</option>
        </select>

        <label>API Base</label>
        <input v-model="ttsForm.api_base" placeholder="https://dashscope.aliyuncs.com/compatible-mode/v1" />

        <label>Model</label>
        <input v-model="ttsForm.model" placeholder="qwen-omni-turbo" />

        <label>Voice Name</label>
        <input v-model="ttsForm.voice_name" placeholder="Chelsie" />

        <label>API Key</label>
        <input v-model="ttsForm.api_key" type="password" placeholder="sk-..." />

        <button @click="saveTTS">保存 TTS 配置</button>
        <label>TTS 测试</label>
        <input v-model="ttsTestText" placeholder="输入一段要合成的文本" />
        <button @click="runTTS">测试语音合成</button>
      </div>
      <div class="result" v-if="sections.tts && ttsCurrent">
        <p>当前 Provider: {{ ttsCurrent.provider }}</p>
        <p>当前 Model: {{ ttsCurrent.model }}</p>
        <p>当前 Voice: {{ ttsCurrent.voice_name }}</p>
        <p>API Key: {{ ttsCurrent.api_key_masked || "(未设置)" }}</p>
        <p>状态: {{ ttsCurrent.enabled ? "已启用" : "未启用" }}</p>
      </div>
      <div class="result" v-if="sections.tts && ttsResult">
        <p>来源: {{ ttsResult.source }}</p>
        <p>音频路径: {{ ttsResult.audio_url || "-" }}</p>
        <p>说明: {{ ttsResult.note }}</p>
      </div>
    </div>

    <p v-if="error" class="error">{{ error }}</p>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import {
  checkSystemHealth,
  fetchLLMConfig,
  fetchTTSConfig,
  testLLM,
  testTTS,
  updateLLMConfig,
  updateTTSConfig,
} from "../api/client";

const current = ref(null);
const form = reactive({
  provider: "mock",
  api_base: "https://dashscope.aliyuncs.com/compatible-mode/v1",
  model: "qwen-turbo",
  api_key: "",
});
const testText = ref("请帮我引导患者回忆照片中的场景");
const testReply = ref("");
const ttsCurrent = ref(null);
const ttsForm = reactive({
  provider: "mock",
  api_base: "https://dashscope.aliyuncs.com/compatible-mode/v1",
  model: "qwen-omni-turbo",
  voice_name: "Chelsie",
  api_key: "",
});
const ttsTestText = ref("请看向照片中的人物，并说出他的名字。");
const ttsResult = ref(null);
const error = ref("");
const health = ref(null);
const healthLoading = ref(false);
const apiBase = import.meta.env.VITE_API_BASE || "/api/v1";
const sections = reactive({
  llm: true,
  health: false,
  tts: false,
});

function toggleSection(key) {
  sections[key] = !sections[key];
}

function formatError(err) {
  if (err?.response?.data?.message) return `请求失败: ${err.response.data.message}`;
  if (err?.response?.data?.detail) return `请求失败: ${err.response.data.detail}`;
  if (err?.message) return `请求失败: ${err.message}`;
  return "请求失败: 未知错误";
}

async function loadCurrent() {
  error.value = "";
  try {
    current.value = await fetchLLMConfig();
    form.provider = current.value.provider;
    form.api_base = current.value.api_base;
    form.model = current.value.model;
  } catch (error) {
    console.error("Load LLM config failed", error);
    error.value = formatError(error);
  }

  try {
    ttsCurrent.value = await fetchTTSConfig();
    ttsForm.provider = ttsCurrent.value.provider;
    ttsForm.api_base = ttsCurrent.value.api_base;
    ttsForm.model = ttsCurrent.value.model;
    ttsForm.voice_name = ttsCurrent.value.voice_name;
  } catch (err) {
    console.error("Load TTS config failed", err);
    error.value = formatError(err);
  }
}

async function save() {
  error.value = "";
  testReply.value = "";
  try {
    current.value = await updateLLMConfig({ ...form });
    testReply.value = "配置已保存，请点击测试回复验证。";
  } catch (err) {
    console.error("Save LLM config failed", err);
    error.value = formatError(err);
  }
}

async function saveTTS() {
  error.value = "";
  ttsResult.value = null;
  try {
    ttsCurrent.value = await updateTTSConfig({ ...ttsForm });
    ttsResult.value = {
      source: "system",
      audio_url: "",
      note: "TTS 配置已保存，请点击测试语音合成验证。",
    };
  } catch (err) {
    console.error("Save TTS config failed", err);
    error.value = formatError(err);
  }
}

async function runTest() {
  error.value = "";
  testReply.value = "";
  try {
    const data = await testLLM(testText.value);
    testReply.value = data.reply;
  } catch (err) {
    console.error("LLM test failed", err);
    error.value = formatError(err);
  }
}

async function runTTS() {
  error.value = "";
  ttsResult.value = null;
  try {
    ttsResult.value = await testTTS({ text: ttsTestText.value, voice_name: ttsForm.voice_name });
  } catch (err) {
    console.error("TTS test failed", err);
    error.value = formatError(err);
  }
}

async function runHealthCheck() {
  error.value = "";
  healthLoading.value = true;
  try {
    health.value = await checkSystemHealth();
  } catch (err) {
    console.error("Health check failed", err);
    error.value = formatError(err);
  } finally {
    healthLoading.value = false;
  }
}

onMounted(loadCurrent);
</script>
