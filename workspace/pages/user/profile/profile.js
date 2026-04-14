const request = require('../../../utils/request.js');

// profile.js
Page({
  data: {
    userInfo: {}
  },

  async onShow() {
    await this.syncUserInfo();
    this.loadUserInfo();
  },

  loadUserInfo() {
    const userInfo = wx.getStorageSync('userInfo');
    if (userInfo) {
      this.setData({ userInfo });
    }
  },

  async syncUserInfo() {
    const localUser = wx.getStorageSync('userInfo');
    if (!localUser || !localUser.userId) return;
    try {
      const latest = await request({
        url: `/api/user/${localUser.userId}`,
        method: 'GET'
      });
      if (latest) {
        const merged = { ...localUser, ...latest };
        wx.setStorageSync('userInfo', merged);
      }
    } catch (e) {
      console.error('同步用户信息失败:', e);
    }
  },

  navigateToChangePassword() {
    wx.navigateTo({
      url: '/pages/user/changePassword/changePassword'
    });
  },

  // 修复：移除不存在的 navigateToProfile 方法，原 wxml 里引用了它

  handleLogout() {
    wx.showModal({
      title: '退出登录',
      content: '确定要退出登录吗？',
      confirmColor: '#ef4444',
      success: (res) => {
        if (res.confirm) {
          wx.removeStorageSync('token');
          wx.removeStorageSync('userInfo');
          wx.reLaunch({ url: '/pages/login/login' });
        }
      }
    });
  }
});
