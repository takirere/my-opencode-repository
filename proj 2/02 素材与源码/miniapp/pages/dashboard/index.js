const { request } = require("../../utils/api");

Page({
  data: {
    overview: {
      patient_count: 0,
      media_count: 0,
      assessment_count: 0,
      projector_success_count: 0,
      projector_failed_count: 0,
    },
    trendPoints: [],
    distribution: {
      media_type_distribution: [],
      projector_status_distribution: [],
    },
    mediaBars: [],
    projectorBars: [],
    loading: false,
    errorText: "",
    forbidden: false,
    isEmpty: false,
    loadedOnce: false,
  },

  onShow() {
    const app = getApp();
    if (!app.globalData.token) {
      this.setData({ errorText: "请先在首页登录后再查看看板", forbidden: false });
      return;
    }
    if (app.globalData.currentRole !== "CAREGIVER") {
      this.setData({
        errorText: "该页面为家属数据总览，请回到首页选择家属入口",
        forbidden: true,
        loading: false,
      });
      return;
    }
    this.loadAll();
  },

  async loadAll() {
    const app = getApp();
    if (!app.globalData.token) {
      this.setData({ errorText: "请先在首页登录后再查看看板" });
      return;
    }

    this.setData({ loading: true, errorText: "", forbidden: false });
    try {
      const [overview, trend, distribution] = await Promise.all([
        request("/dashboard/overview"),
        request("/dashboard/trend", "GET", {
          patient_user_id: app.globalData.patientUserId,
          granularity: "day",
        }),
        request("/dashboard/distribution", "GET", {
          patient_user_id: app.globalData.patientUserId,
        }),
      ]);

      const mediaMax = Math.max(1, ...(distribution.media_type_distribution || []).map((x) => x.value || 0));
      const projectorMax = Math.max(
        1,
        ...(distribution.projector_status_distribution || []).map((x) => x.value || 0)
      );
      const mediaBars = (distribution.media_type_distribution || []).map((item) => ({
        ...item,
        width: Math.max(10, Math.round(((item.value || 0) / mediaMax) * 100)),
      }));
      const projectorBars = (distribution.projector_status_distribution || []).map((item) => ({
        ...item,
        width: Math.max(10, Math.round(((item.value || 0) / projectorMax) * 100)),
      }));
      const points = trend.points || [];
      const isEmpty =
        !overview.assessment_count &&
        !overview.media_count &&
        points.length === 0 &&
        mediaBars.length === 0 &&
        projectorBars.length === 0;

      this.setData({
        overview,
        trendPoints: points,
        distribution,
        mediaBars,
        projectorBars,
        isEmpty,
        loadedOnce: true,
      });
    } catch (e) {
      const msg = e.message || "加载失败";
      this.setData({
        errorText: msg,
        forbidden: msg.includes("权限"),
        loadedOnce: true,
      });
    } finally {
      this.setData({ loading: false });
    }
  },
});
