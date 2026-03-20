<template>
  <section class="card mailbox-shell patient-page">
    <header class="mailbox-head">
      <div>
        <h2>时光信箱</h2>
        <p class="hint">慢慢说，想到什么都可以。</p>
      </div>
      <div class="head-actions">
        <button class="mini" :disabled="loading" @click="resumeActiveSession">
          {{ loading ? "加载中..." : "继续上次会话" }}
        </button>
        <button class="mini" :disabled="loading" @click="startSession">
          {{ loading ? "开启中..." : "开启新会话" }}
        </button>
      </div>
    </header>

    <p v-if="sessionId" class="hint">当前会话：{{ sessionId }}（{{ sessionStatusText }}）</p>
    <p v-if="error" class="error">{{ error }}</p>

    <div class="chat-window" ref="chatWindowRef">
      <div v-if="messages.length === 0" class="chat-empty">点“开启新会话”后，我们就可以开始聊天。</div>
      <article
        v-for="msg in messages"
        :key="msg.id"
        class="chat-row"
        :class="msg.role === 'USER' ? 'chat-user' : 'chat-assistant'"
      >
        <div class="chat-bubble">
          <p class="chat-role">{{ msg.role === "USER" ? "我" : "陪伴助手" }}</p>
          <p class="chat-text">{{ msg.content }}</p>
        </div>
      </article>
      <article v-if="sending" class="chat-row chat-assistant">
        <div class="chat-bubble">
          <p class="chat-role">陪伴助手</p>
          <p class="chat-text">正在思考中...</p>
        </div>
      </article>
    </div>

    <div class="input-mode-switch" role="tablist" aria-label="输入方式选择">
      <button
        class="mode-btn"
        :class="{ active: inputMode === 'voice' }"
        :disabled="recording || transcribing"
        @click="inputMode = 'voice'"
      >
        按住说话
      </button>
      <button
        class="mode-btn"
        :class="{ active: inputMode === 'text' }"
        :disabled="recording || transcribing"
        @click="inputMode = 'text'"
      >
        文字输入
      </button>
    </div>

    <div v-if="inputMode === 'voice'" class="voice-panel">
      <input
        ref="audioCaptureInputRef"
        class="audio-capture-input"
        type="file"
        accept="audio/*"
        capture
        @change="onAudioCapturePicked"
      />
      <button
        class="voice-btn"
        :class="{ recording, busy: transcribing }"
        :disabled="completed || transcribing || sending || completing"
        @pointerdown.prevent="onVoicePressStart"
        @pointerup.prevent="onVoicePressEnd"
        @pointercancel.prevent="onVoicePressEnd"
        @pointerleave.prevent="onVoicePressLeave"
        @click.prevent="onVoiceClick"
      >
        <span v-if="transcribing">语音识别中...</span>
        <span v-else-if="recording">松开发送</span>
        <span v-else-if="webRecorderSupported">按住说话 / 点击说话</span>
        <span v-else>点击录音</span>
      </button>
      <p class="voice-hint">{{ voiceHintText }}</p>
      <button v-if="lastAssistantAudioUrl" class="mini" :disabled="recording || transcribing" @click="replayLastAssistantAudio">
        重听助手语音
      </button>
    </div>

    <div v-else class="composer">
      <textarea
        v-model="draft"
        class="composer-input"
        :disabled="!sessionId || completed"
        placeholder="比如：我想起了那次全家一起去公园..."
      />
      <div class="action-row">
        <button class="btn-send" :disabled="!sessionId || !draft.trim() || sending || completed || recording || transcribing" @click="sendTextDraft">
          {{ sending ? "发送中..." : "发送文字" }}
        </button>
      </div>
    </div>

    <div class="complete-row">
      <button class="btn-complete" :disabled="!sessionId || !canComplete || completing" @click="completeSession">
        {{ completing ? "处理中..." : "完成今天训练" }}
      </button>
    </div>

    <div v-if="snapshotId" class="result">
      <p>今日训练已完成，记录编号：{{ snapshotId }}</p>
      <router-link to="/history">查看历史记录</router-link>
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import {
  completeMailboxSession,
  createMailboxSession,
  fetchLatestActiveMailboxSession,
  fetchMailboxSession,
  sendMailboxMessage,
  transcribeMailboxAudio,
} from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const chatWindowRef = ref(null);
const sessionId = ref(0);
const draft = ref("");
const error = ref("");
const loading = ref(false);
const sending = ref(false);
const completing = ref(false);
const completed = ref(false);
const canComplete = ref(false);
const snapshotId = ref(0);
const messages = ref([]);
const sessionStatus = ref("ACTIVE");
const inputMode = ref("voice");

const recording = ref(false);
const transcribing = ref(false);
const micReady = ref(false);
const recordMimeType = ref("audio/webm");
const recordStartMs = ref(0);
const recordChunks = ref([]);
const recorder = ref(null);
const pressStarted = ref(false);
const lastAssistantAudioUrl = ref("");
const audioCaptureInputRef = ref(null);
const webRecorderSupported = ref(false);

let assistantAudio = null;

const sessionStatusText = computed(() => (sessionStatus.value === "COMPLETED" ? "已完成" : "进行中"));
const voiceHintText = computed(() => {
  if (completed.value) return "本次训练已完成。";
  if (transcribing.value) return "正在把语音转换为文字，请稍候。";
  if (!webRecorderSupported.value) return "当前环境不支持实时录音，将调用系统录音后上传。";
  if (recording.value) return "正在录音，请说完后松开。";
  if (!micReady.value) return "首次使用会请求麦克风权限。";
  return "可按住说话，也可点击开始/结束录音。";
});

function detectRecorderSupport() {
  const secureContext =
    window.isSecureContext || ["https:", "capacitor:", "file:"].includes(window.location.protocol);
  webRecorderSupported.value = Boolean(
    secureContext && window.MediaRecorder && navigator.mediaDevices?.getUserMedia
  );
}

watch(
  () => auth.patientContextId,
  () => {
    stopRecordingImmediate();
    stopAssistantAudio();
    sessionId.value = 0;
    draft.value = "";
    error.value = "";
    snapshotId.value = 0;
    completed.value = false;
    canComplete.value = false;
    messages.value = [];
    sessionStatus.value = "ACTIVE";
    lastAssistantAudioUrl.value = "";
    inputMode.value = "voice";
    resumeActiveSession();
  }
);

function appendMessage(role, content) {
  messages.value.push({
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    role,
    content,
  });
  nextTick(() => {
    const el = chatWindowRef.value;
    if (el) el.scrollTop = el.scrollHeight;
  });
}

function resolveMediaUrl(url) {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://")) return url;
  return `${window.location.origin}${url}`;
}

function stopAssistantAudio() {
  if (!assistantAudio) return;
  try {
    assistantAudio.pause();
    assistantAudio.currentTime = 0;
  } catch {
    // ignore playback cleanup errors
  }
  assistantAudio = null;
}

async function playAssistantAudio(audioUrl) {
  if (!audioUrl) return;
  const fullUrl = resolveMediaUrl(audioUrl);
  lastAssistantAudioUrl.value = fullUrl;
  stopAssistantAudio();
  assistantAudio = new Audio(fullUrl);
  assistantAudio.preload = "auto";
  try {
    await assistantAudio.play();
  } catch {
    error.value = "助手语音已生成，若未自动播放可点击“重听助手语音”。";
  }
}

function replayLastAssistantAudio() {
  if (!lastAssistantAudioUrl.value) return;
  playAssistantAudio(lastAssistantAudioUrl.value);
}

async function startSession() {
  error.value = "";
  loading.value = true;
  try {
    const data = await createMailboxSession(auth.patientContextId);
    sessionId.value = data.session_id;
    sessionStatus.value = data.status;
    messages.value = [];
    draft.value = "";
    snapshotId.value = 0;
    completed.value = false;
    canComplete.value = false;
    appendMessage("ASSISTANT", "您好，我们慢慢聊。今天最想回忆哪一件事？");
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "开启会话失败";
  } finally {
    loading.value = false;
  }
}

async function resumeActiveSession() {
  error.value = "";
  loading.value = true;
  try {
    const active = await fetchLatestActiveMailboxSession(auth.patientContextId);
    if (!active) {
      loading.value = false;
      return;
    }
    sessionId.value = active.session_id;
    await syncSession();
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "恢复会话失败";
  } finally {
    loading.value = false;
  }
}

async function syncSession() {
  if (!sessionId.value) return;
  const data = await fetchMailboxSession(sessionId.value);
  sessionStatus.value = data.status;
  messages.value = (data.messages || []).map((m, idx) => ({
    id: m.id || `history-${idx}`,
    role: m.role,
    content: m.content,
  }));
  completed.value = data.status === "COMPLETED";
  canComplete.value = messages.value.some((m) => m.role === "USER");
  await nextTick();
  const el = chatWindowRef.value;
  if (el) el.scrollTop = el.scrollHeight;
}

function mimeToExt(mimeType) {
  if (!mimeType) return "webm";
  if (mimeType.includes("ogg")) return "ogg";
  if (mimeType.includes("mp4") || mimeType.includes("m4a")) return "m4a";
  if (mimeType.includes("wav")) return "wav";
  return "webm";
}

function pickSupportedMimeType() {
  const candidates = [
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/ogg;codecs=opus",
    "audio/mp4",
  ];
  for (const type of candidates) {
    if (window.MediaRecorder?.isTypeSupported?.(type)) {
      return type;
    }
  }
  return "";
}

async function ensureMicPermission() {
  if (micReady.value) return true;
  if (!navigator.mediaDevices?.getUserMedia) {
    error.value = "当前设备不支持录音。";
    return false;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((track) => track.stop());
    micReady.value = true;
    return true;
  } catch {
    error.value = "未获得麦克风权限，请在系统设置中允许麦克风。";
    return false;
  }
}

function cleanupRecorder(target) {
  if (!target) return;
  try {
    const stream = target.stream;
    stream?.getTracks?.().forEach((track) => track.stop());
  } catch {
    // ignore cleanup errors
  }
  if (recorder.value === target) {
    recorder.value = null;
  }
}

async function beginRecording() {
  if (recording.value || transcribing.value || completed.value || sending.value || completing.value) return;
  error.value = "";

  if (!sessionId.value) {
    await startSession();
    if (!sessionId.value) return;
  }

  const granted = await ensureMicPermission();
  if (!granted) return;

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const preferredMime = pickSupportedMimeType();
    const mediaRecorder = preferredMime ? new MediaRecorder(stream, { mimeType: preferredMime }) : new MediaRecorder(stream);

    recordChunks.value = [];
    recordMimeType.value = mediaRecorder.mimeType || preferredMime || "audio/webm";
    recordStartMs.value = Date.now();
    recorder.value = mediaRecorder;

    mediaRecorder.ondataavailable = (event) => {
      if (event.data && event.data.size > 0) {
        recordChunks.value.push(event.data);
      }
    };

    mediaRecorder.onerror = () => {
      error.value = "录音失败，请重试。";
      recording.value = false;
      cleanupRecorder(mediaRecorder);
    };

    mediaRecorder.onstop = async () => {
      const elapsed = Math.max(300, Date.now() - recordStartMs.value);
      const blob = new Blob(recordChunks.value, { type: recordMimeType.value || "audio/webm" });
      recordChunks.value = [];
      cleanupRecorder(mediaRecorder);
      await processRecordedAudio(blob, elapsed);
    };

    recording.value = true;
    mediaRecorder.start();
  } catch {
    recording.value = false;
    error.value = "无法启动录音，请检查麦克风权限。";
  }
}

function stopRecording() {
  const current = recorder.value;
  if (!current || current.state === "inactive") {
    recording.value = false;
    return;
  }
  recording.value = false;
  current.stop();
}

function stopRecordingImmediate() {
  const current = recorder.value;
  recording.value = false;
  transcribing.value = false;
  if (!current) return;
  try {
    current.onstop = null;
    if (current.state !== "inactive") {
      current.stop();
    }
  } catch {
    // ignore cleanup errors
  }
  cleanupRecorder(current);
}

function openAudioCapturePicker() {
  const input = audioCaptureInputRef.value;
  if (!input || completed.value || sending.value || transcribing.value || completing.value) return;
  input.value = "";
  input.click();
}

async function onAudioCapturePicked(event) {
  const file = event?.target?.files?.[0];
  if (!file) return;
  const responseMs = 1800;
  await processRecordedAudio(file, responseMs);
}

async function processRecordedAudio(blob, responseMs) {
  if (!blob || blob.size === 0) {
    error.value = "没有录到声音，请再试一次。";
    return;
  }

  transcribing.value = true;
  error.value = "";

  try {
    const file = blob instanceof File
      ? blob
      : new File([blob], `voice-${Date.now()}.${mimeToExt(recordMimeType.value)}`, {
          type: recordMimeType.value || "audio/webm",
        });

    const asr = await transcribeMailboxAudio(file);
    const text = (asr?.text || "").trim();
    if (!text) {
      error.value = "没有识别到清晰语音，请再说一次。";
      return;
    }

    await sendMessageWithContent(text, responseMs);
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "语音识别失败";
  } finally {
    transcribing.value = false;
  }
}

async function sendMessageWithContent(content, responseMs) {
  const normalized = (content || "").trim();
  if (!sessionId.value || !normalized) return;

  error.value = "";
  sending.value = true;
  appendMessage("USER", normalized);

  if (draft.value.trim() === normalized) {
    draft.value = "";
  }

  try {
    const response = await sendMailboxMessage(sessionId.value, {
      content: normalized,
      response_ms: responseMs,
    });
    canComplete.value = true;
    if (response?.assistant_audio_url) {
      await playAssistantAudio(response.assistant_audio_url);
    }
    await syncSession();
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "发送失败";
  } finally {
    sending.value = false;
  }
}

async function sendTextDraft() {
  await sendMessageWithContent(draft.value, 1800);
}

function onVoicePressStart() {
  if (!webRecorderSupported.value) {
    return;
  }
  pressStarted.value = true;
  beginRecording();
}

function onVoicePressEnd() {
  if (!webRecorderSupported.value) {
    return;
  }
  stopRecording();
}

function onVoicePressLeave() {
  if (!webRecorderSupported.value) {
    return;
  }
  if (recording.value) {
    stopRecording();
  }
}

function onVoiceClick() {
  if (!webRecorderSupported.value) {
    openAudioCapturePicker();
    return;
  }
  if (pressStarted.value) {
    pressStarted.value = false;
    return;
  }
  if (recording.value) {
    stopRecording();
  } else {
    beginRecording();
  }
}

async function completeSession() {
  if (!sessionId.value || !canComplete.value) return;
  error.value = "";
  completing.value = true;
  try {
    const data = await completeMailboxSession(sessionId.value);
    snapshotId.value = data.snapshot_id;
    completed.value = true;
    await syncSession();
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "完成评估失败";
  } finally {
    completing.value = false;
  }
}

onMounted(() => {
  detectRecorderSupport();
  resumeActiveSession();
});

onBeforeUnmount(() => {
  stopRecordingImmediate();
  stopAssistantAudio();
});
</script>

<style scoped>
.mailbox-shell {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 120px);
  gap: 16px;
}
.mailbox-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.mailbox-head h2 {
  margin: 0 0 4px;
}
.head-actions {
  display: flex;
  gap: 10px;
}
.chat-window {
  flex: 1;
  overflow-y: auto;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 16px;
  background: #fafcfd;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.role-patient .chat-window {
  background: #fff;
  border-color: #f0e1d0;
}
.chat-empty {
  text-align: center;
  color: #888;
  margin: auto;
}
.chat-row {
  display: flex;
}
.chat-user {
  justify-content: flex-end;
}
.chat-assistant {
  justify-content: flex-start;
}
.chat-bubble {
  max-width: 80%;
  padding: 12px 16px;
  border-radius: 16px;
  line-height: 1.5;
  position: relative;
}
.chat-user .chat-bubble {
  background: var(--brand);
  color: #fff;
  border-bottom-right-radius: 4px;
}
.chat-assistant .chat-bubble {
  background: #eef3f9;
  color: var(--text);
  border-bottom-left-radius: 4px;
}
.role-patient .chat-assistant .chat-bubble {
  background: #fff5eb;
}
.chat-role {
  margin: 0 0 6px;
  font-size: 0.85em;
  opacity: 0.8;
  font-weight: bold;
}
.chat-text {
  margin: 0;
  word-wrap: break-word;
}
.input-mode-switch {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}
.mode-btn {
  min-height: 56px;
  border-radius: 14px;
  border: 1px solid #d9c9bb;
  background: #fff8f1;
  color: #5b4332;
  font-size: 1.25rem;
  font-weight: 700;
}
.mode-btn.active {
  background: linear-gradient(145deg, #f6a562 0%, #e26a2f 100%);
  color: #fff;
  border-color: #d05a25;
  box-shadow: 0 6px 14px rgba(198, 83, 31, 0.22);
}
.voice-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}
.audio-capture-input {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  pointer-events: none;
}
.voice-btn {
  width: min(210px, 58vw);
  height: min(210px, 58vw);
  border-radius: 999px;
  border: none;
  background: linear-gradient(145deg, #f17c45 0%, #d65522 100%);
  color: #fff;
  font-size: 1.5rem;
  font-weight: 700;
  letter-spacing: 1px;
  box-shadow: 0 12px 24px rgba(198, 83, 31, 0.28);
}
.voice-btn.recording {
  background: linear-gradient(145deg, #cf4630 0%, #9f2318 100%);
  box-shadow: 0 12px 24px rgba(159, 35, 24, 0.35);
}
.voice-btn.busy {
  background: linear-gradient(145deg, #f4a43b 0%, #da7f16 100%);
}
.voice-btn:disabled {
  opacity: 0.7;
}
.voice-hint {
  margin: 0;
  color: #6f5a4b;
  font-size: 1.12rem;
}
.composer {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.composer-input {
  width: 100%;
  min-height: 130px;
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: 12px;
  font-family: inherit;
  font-size: 1.32rem;
  line-height: 1.7;
  resize: vertical;
}
.role-patient .composer-input {
  font-size: 1.38rem;
  min-height: 160px;
}
.btn-send {
  flex: 1;
  min-height: 54px;
  font-size: 1.22rem;
}
.complete-row {
  display: flex;
}
.btn-complete {
  width: 100%;
  min-height: 54px;
  font-size: 1.22rem;
  background: transparent;
  color: var(--brand);
  border: 1px solid var(--brand);
}
.action-row {
  display: flex;
  gap: 12px;
}
@media (max-width: 900px) {
  .mailbox-shell {
    height: calc(100vh - 150px);
  }
  .mode-btn {
    min-height: 52px;
    font-size: 1.15rem;
  }
  .voice-btn {
    width: min(176px, 56vw);
    height: min(176px, 56vw);
    font-size: 1.3rem;
  }
  .voice-hint {
    font-size: 1.04rem;
  }
  .composer-input {
    font-size: 1.2rem;
    min-height: 130px;
  }
}
</style>
