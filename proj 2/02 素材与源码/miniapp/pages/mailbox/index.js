const { request } = require("../../utils/api");

Page({
  data: {
    sessionId: null,
    inputText: "",
    snapshotId: null,
    messages: [],
    loading: false,
    sending: false,
    errorText: "",
    canComplete: false,
    sessionStatus: "未开始",
    completed: false,
    sessionLoading: false,
    sessionStartedAt: "",
    sessionEndedAt: "",
    scrollIntoView: "",
    anchorId: "chat-bottom",
  },

  onShow() {
    const app = getApp();
    if (!app.globalData.token) {
      wx.showToast({ title: "请先在首页选择身份", icon: "none" });
      wx.reLaunch({ url: "/pages/home/index" });
    }
  },

  async startSession() {
    const app = getApp();
    if (!app.globalData.token) {
      wx.showToast({ title: "请先在首页登录", icon: "none" });
      return;
    }

    this.setData({ loading: true, errorText: "" });
    try {
      const data = await request("/mailbox/sessions", "POST", {
        patient_user_id: app.globalData.patientUserId,
      });
      this.setData({
        sessionId: data.session_id,
        snapshotId: null,
        messages: [],
        canComplete: false,
        sessionStatus: "进行中",
        completed: false,
        sessionStartedAt: "",
        sessionEndedAt: "",
      });
      this.pushSystemHint("时光信使", "您好，我们慢慢聊。您现在最想回忆的是哪件事？");
      wx.showToast({ title: "信箱已打开", icon: "success" });
    } catch (e) {
      this.setData({ errorText: e.message || "创建失败" });
    } finally {
      this.setData({ loading: false });
    }
  },

  onInput(e) {
    this.setData({ inputText: e.detail.value });
  },

  async sendMessage() {
    if (!this.data.sessionId || !this.data.inputText.trim()) {
      wx.showToast({ title: "请先输入一句回忆", icon: "none" });
      return;
    }

    const content = this.data.inputText.trim();
    this.appendMessage("USER", content);
    this.setData({ inputText: "", sending: true, errorText: "" });

    try {
      const data = await request(`/mailbox/sessions/${this.data.sessionId}/messages`, "POST", {
        content,
        response_ms: 1800,
      });
      this.appendMessage("ASSISTANT", data.assistant_reply || "我收到了，您可以继续说。", data.reply_source || "unknown");
      this.setData({ canComplete: true, sessionStatus: "进行中" });
      if (data.reply_source === "fallback") {
        wx.showToast({ title: "LLM暂不可用，已降级", icon: "none" });
      }
      this.loadSession(false);
    } catch (e) {
      this.setData({ errorText: e.message || "发送失败" });
    } finally {
      this.setData({ sending: false });
    }
  },

  async completeSession() {
    if (!this.data.sessionId || !this.data.canComplete) {
      wx.showToast({ title: "先聊一聊，再完成今天训练", icon: "none" });
      return;
    }

    this.setData({ loading: true, errorText: "" });
    try {
      const data = await request(`/mailbox/sessions/${this.data.sessionId}/complete`, "POST");
      this.setData({
        snapshotId: data.snapshot_id,
        canComplete: false,
        completed: true,
        sessionStatus: "已完成",
      });
      this.pushSystemHint("时光信使", "今天您聊得真好，感谢您的分享。明天我们继续回忆。", "summary");
      wx.showToast({ title: "今日回忆已完成", icon: "success" });
      this.loadSession(false);
    } catch (e) {
      this.setData({ errorText: e.message || "完成失败" });
    } finally {
      this.setData({ loading: false });
    }
  },

  async loadSession(showLoading = true) {
    if (!this.data.sessionId) {
      return;
    }
    if (showLoading) {
      this.setData({ sessionLoading: true });
    }
    try {
      const data = await request(`/mailbox/sessions/${this.data.sessionId}`);
      const messages = (data.messages || []).map((item, index) => ({
        id: item.id || `msg-${index}`,
        role: (item.role || "ASSISTANT").toUpperCase(),
        content: item.content || "",
        source: "history",
      }));
      this.setData({
        messages,
        sessionStatus: data.status === "COMPLETED" ? "已完成" : "进行中",
        sessionStartedAt: this.formatDateTime(data.started_at),
        sessionEndedAt: this.formatDateTime(data.ended_at),
      });
      this.scrollToBottom();
    } catch (e) {
      this.setData({ errorText: e.message || "加载会话失败" });
    } finally {
      if (showLoading) {
        this.setData({ sessionLoading: false });
      }
    }
  },

  appendMessage(role, content, source = "live") {
    const next = this.data.messages.concat({
      id: `local-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      role,
      content,
      source,
    });
    this.setData({ messages: next });
    this.scrollToBottom();
  },

  pushSystemHint(speaker, content, source = "hint") {
    this.appendMessage("ASSISTANT", `${speaker}：${content}`, source);
  },

  scrollToBottom() {
    const anchorId = `bottom-${Date.now()}`;
    this.setData({ scrollIntoView: anchorId, anchorId });
  },

  formatDateTime(value) {
    if (!value) {
      return "";
    }
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) {
      return "";
    }
    const y = d.getFullYear();
    const m = `${d.getMonth() + 1}`.padStart(2, "0");
    const day = `${d.getDate()}`.padStart(2, "0");
    const hh = `${d.getHours()}`.padStart(2, "0");
    const mm = `${d.getMinutes()}`.padStart(2, "0");
    return `${y}-${m}-${day} ${hh}:${mm}`;
  },
});
