App({
  onLaunch() {
    // 记录启动日志
    const logs = wx.getStorageSync('logs') || [];
    logs.unshift(Date.now());
    wx.setStorageSync('logs', logs);

    // 初始化用户信息
    this.globalData.userInfo = wx.getStorageSync('userInfo') || null;
    this.globalData.token = wx.getStorageSync('token') || null;

    console.log('App启动完成');
  },

  globalData: {
    userInfo: null,
    token: null
  }
})