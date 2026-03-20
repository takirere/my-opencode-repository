function request(path, method = "GET", data = null, options = {}) {
  const app = getApp();
  const token = app.globalData.token || "";
  const headers = Object.assign({}, options.headers || {});
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  return new Promise((resolve, reject) => {
    wx.request({
      url: `${app.globalData.apiBase}${path}`,
      method,
      data,
      header: headers,
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
          return;
        }
        if (res.statusCode === 401) {
          app.globalData.token = "";
          app.globalData.currentRole = "";
          app.globalData.currentUserId = null;
          wx.removeStorageSync("token");
          wx.removeStorageSync("currentRole");
          wx.removeStorageSync("currentUserId");
          wx.showToast({ title: "登录已失效，请重新登录", icon: "none" });
          wx.reLaunch({ url: "/pages/home/index" });
          reject(new Error("登录已失效，请重新登录"));
          return;
        }
        if (res.statusCode === 403) {
          wx.showToast({ title: "当前账号暂无此页面权限", icon: "none" });
          reject(new Error("当前账号暂无此页面权限"));
          return;
        }
        const message = res?.data?.message || res?.data?.detail || `请求失败(${res.statusCode})`;
        reject(new Error(message));
      },
      fail: () => reject(new Error("网络异常，请检查连接")),
    });
  });
}

module.exports = {
  request,
};
