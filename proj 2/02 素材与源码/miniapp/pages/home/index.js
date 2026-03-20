const { request } = require("../../utils/api");

Page({
  data: {
    tokenStatus: "未登录",
    roleText: "",
    loading: false,
    hasToken: false,
    currentRole: "",
  },

  onShow() {
    const app = getApp();
    const hasToken = Boolean(app.globalData.token);
    const role = app.globalData.currentRole || "";
    let roleText = "";
    if (role === "PATIENT") {
      roleText = "长辈账号";
    }
    if (role === "CAREGIVER") {
      roleText = "家属账号";
    }
    this.setData({
      tokenStatus: hasToken ? "已登录" : "未登录",
      roleText,
      hasToken,
      currentRole: role,
    });
  },

  async loginWithAccount(account, targetRole) {
    const app = getApp();
    this.setData({ loading: true });
    try {
      const data = await request("/auth/login", "POST", {
        username: account.username,
        password: account.password,
      });
      app.globalData.token = data.access_token;
      app.globalData.currentRole = data.role || targetRole;
      app.globalData.currentUserId = data.user_id || null;
      wx.setStorageSync("token", data.access_token);
      wx.setStorageSync("currentRole", app.globalData.currentRole);
      wx.setStorageSync("currentUserId", app.globalData.currentUserId);

      this.onShow();
      wx.showToast({ title: "登录成功", icon: "success" });
      return true;
    } catch (e) {
      wx.showToast({ title: e.message || "登录失败", icon: "none" });
      return false;
    } finally {
      this.setData({ loading: false });
    }
  },

  async enterAsPatient() {
    const app = getApp();
    if (app.globalData.token && app.globalData.currentRole === "PATIENT") {
      wx.navigateTo({ url: "/pages/mailbox/index" });
      return;
    }

    const ok = await this.loginWithAccount(app.globalData.patientDemoAccount, "PATIENT");
    if (ok) {
      wx.navigateTo({ url: "/pages/mailbox/index" });
    }
  },

  async enterAsCaregiver() {
    const app = getApp();
    if (app.globalData.token && app.globalData.currentRole === "CAREGIVER") {
      wx.navigateTo({ url: "/pages/dashboard/index" });
      return;
    }

    const ok = await this.loginWithAccount(app.globalData.caregiverDemoAccount, "CAREGIVER");
    if (ok) {
      wx.navigateTo({ url: "/pages/dashboard/index" });
    }
  },

  goMailbox() {
    if (!this.data.hasToken) {
      wx.showToast({ title: "请先选择身份进入", icon: "none" });
      return;
    }
    wx.navigateTo({ url: "/pages/mailbox/index" });
  },

  goDashboard() {
    if (!this.data.hasToken) {
      wx.showToast({ title: "请先选择身份进入", icon: "none" });
      return;
    }
    if (this.data.currentRole !== "CAREGIVER") {
      wx.showToast({ title: "该页面仅家属可查看", icon: "none" });
      return;
    }
    wx.navigateTo({ url: "/pages/dashboard/index" });
  },

  logout() {
    const app = getApp();
    app.globalData.token = "";
    app.globalData.currentRole = "";
    app.globalData.currentUserId = null;
    wx.removeStorageSync("token");
    wx.removeStorageSync("currentRole");
    wx.removeStorageSync("currentUserId");
    this.setData({ tokenStatus: "未登录", hasToken: false, roleText: "", currentRole: "" });
    wx.showToast({ title: "已退出登录", icon: "success" });
  },
});
