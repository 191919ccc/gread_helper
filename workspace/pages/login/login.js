const request = require('../../utils/request.js');

Page({
  data: {
    userAccount: '',
    userPassword: '',
    isLoading: false
  },

  onLoad() {
    const token = wx.getStorageSync('token');
    if (token) {
      wx.switchTab({ url: '/pages/index/index' });
    }
  },

  async handleLogin() {
    const { userAccount, userPassword } = this.data;

    if (!userAccount || !userPassword) {
      wx.showToast({ title: '账号和密码不能为空', icon: 'none' });
      return;
    }

    this.setData({ isLoading: true });

    try {
      const result = await request({
        url: '/api/user/login',
        method: 'POST',
        data: {
          userAccount: userAccount.trim(),
          userPassword: userPassword.trim()
        }
      });

      console.log('===== 登录响应 =====');
      console.log('完整响应:', result);
      const token = result?.token;
      const user = result?.user;
      console.log('Token:', token);
      console.log('User:', user);

      // 验证token是否存在
      if (!token) {
        wx.showToast({ title: '登录失败：未获得Token', icon: 'error' });
        return;
      }

      // 保存token和用户信息
      wx.setStorageSync('token', result.token);
      wx.setStorageSync('userInfo', result.user);

      console.log('===== 本地存储 =====');
      console.log('保存的Token:', wx.getStorageSync('token'));
      console.log('保存的User:', wx.getStorageSync('userInfo'));

      wx.showToast({ title: '登录成功', icon: 'success' });

      setTimeout(() => {
        wx.switchTab({ url: '/pages/index/index' });
      }, 1500);

    } catch (error) {
      console.error('登录失败:', error);
      wx.showToast({ title: error.message || '登录失败', icon: 'error' });
    } finally {
      this.setData({ isLoading: false });
    }
  },

  navigateToRegister() {
    wx.navigateTo({
      url: '/pages/user/register/register'
    });
  }
});