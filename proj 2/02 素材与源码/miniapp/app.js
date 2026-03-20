App({
  onLaunch() {
    const token = wx.getStorageSync("token") || "";
    const currentRole = wx.getStorageSync("currentRole") || "";
    const currentUserId = wx.getStorageSync("currentUserId") || null;
    if (token) {
      this.globalData.token = token;
    }
    if (currentRole) {
      this.globalData.currentRole = currentRole;
    }
    if (currentUserId) {
      this.globalData.currentUserId = currentUserId;
    }
  },

  globalData: {
    apiBase: "http://127.0.0.1:8000/api/v1",
    token: "",
    currentRole: "",
    currentUserId: null,
    patientUserId: 1,
    demoAccount: {
      username: "caregiver_demo",
      password: "12345678",
    },
    caregiverDemoAccount: {
      username: "caregiver_demo",
      password: "12345678",
    },
    patientDemoAccount: {
      username: "patient_demo",
      password: "12345678",
    },
  },
});
