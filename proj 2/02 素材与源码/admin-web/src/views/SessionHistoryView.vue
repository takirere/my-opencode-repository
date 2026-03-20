<template>
  <section class="card patient-page">
    <div class="section-head">
      <h2>训练记录</h2>
      <div class="action-row">
        <button class="mini" :disabled="loading" @click="loadHistory">
          {{ loading ? "刷新中..." : "刷新" }}
        </button>
      </div>
    </div>

    <p class="hint">按时间查看会话历史，点击可回看完整对话。</p>
    <p v-if="error" class="error">{{ error }}</p>

    <div v-if="!loading && items.length === 0" class="result">暂无历史记录，请先完成一次训练。</div>

    <div v-for="item in items" :key="item.session_id" class="projector-step-card" style="margin-top: 10px">
      <div class="section-head">
        <strong>会话 #{{ item.session_id }}</strong>
        <span class="status-pill" :class="item.status === 'COMPLETED' ? 'status-success' : 'status-running'">
          {{ item.status === "COMPLETED" ? "已完成" : "进行中" }}
        </span>
      </div>
      <p>开始时间：{{ formatDate(item.started_at) }}</p>
      <p>结束时间：{{ item.ended_at ? formatDate(item.ended_at) : "-" }}</p>
      <p>消息数：{{ item.message_count }}</p>
      <button class="mini" @click="openDetail(item.session_id)">查看完整对话</button>
    </div>

    <div v-if="detail.sessionId" class="result" style="margin-top: 14px">
      <div class="section-head">
        <p style="margin:0"><strong>会话 #{{ detail.sessionId }} 对话详情</strong></p>
        <button class="mini" @click="detail.sessionId = 0">关闭</button>
      </div>
      <div class="history-chat">
        <div v-for="msg in detail.messages" :key="msg.id" class="history-msg" :class="msg.role === 'USER' ? 'msg-user' : 'msg-bot'">
          <span class="role-label">{{ msg.role === "USER" ? "我" : "陪伴助手" }}</span>
          <p>{{ msg.content }}</p>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from "vue";
import { fetchMailboxSession, fetchMailboxSessions } from "../api/client";
import { useAuthStore } from "../stores/auth";

const auth = useAuthStore();
const loading = ref(false);
const error = ref("");
const items = ref([]);
const detail = reactive({
  sessionId: 0,
  messages: [],
});

function formatDate(value) {
  if (!value) return "-";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "-";
  const y = d.getFullYear();
  const m = `${d.getMonth() + 1}`.padStart(2, "0");
  const day = `${d.getDate()}`.padStart(2, "0");
  const hh = `${d.getHours()}`.padStart(2, "0");
  const mm = `${d.getMinutes()}`.padStart(2, "0");
  return `${y}-${m}-${day} ${hh}:${mm}`;
}

async function loadHistory() {
  loading.value = true;
  error.value = "";
  try {
    const data = await fetchMailboxSessions(auth.patientContextId, 1, 20);
    items.value = data.items || [];
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "加载历史失败";
  } finally {
    loading.value = false;
  }
}

async function openDetail(sessionId) {
  error.value = "";
  try {
    const data = await fetchMailboxSession(sessionId);
    detail.sessionId = data.session_id;
    detail.messages = data.messages || [];
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || "加载会话详情失败";
  }
}

onMounted(loadHistory);

watch(
  () => auth.patientContextId,
  () => {
    detail.sessionId = 0;
    detail.messages = [];
    loadHistory();
  }
);
</script>

<style scoped>
.history-chat {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 400px;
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
</style>
