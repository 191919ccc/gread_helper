const request = require('../../../utils/request.js');

Page({
  data: {
    oldPassword: '',
    newPassword: '',
    confirmPassword: '',
    isLoading: false
  },

  async handleChangePassword() {
    const { oldPassword, newPassword, confirmPassword } = this.data;

    if (!oldPassword || !newPassword || !confirmPassword) {
      wx.showToast({ title: '请填写所有字段', icon: 'none' });
      return;
    }

    if (newPassword !== confirmPassword) {
      wx.showToast({ title: '两次密码不一致', icon: 'none' });
      return;
    }

    this.setData({ isLoading: true });

    try {
      const userInfo = wx.getStorageSync('userInfo');
      const userId = userInfo?.userId || userInfo?.id;
      const url = userId ? `/api/user/${userId}/change-password` : '/api/user/change-password';

      await request({
        url,
        method: 'POST',
        data: {
          oldPassword,
          newPassword,
          confirmPassword
        }
      });

      wx.showToast({ title: '修改成功，请重新登录', icon: 'success' });
      wx.removeStorageSync('token');
      wx.removeStorageSync('userInfo');

      setTimeout(() => {
        wx.reLaunch({ url: '/pages/login/login' });
      }, 1500);

    } catch (error) {
      wx.showToast({ title: error.message || '修改失败', icon: 'error' });
    } finally {
      this.setData({ isLoading: false });
    }
  },

  onInputChange(e) {
    const field = e.currentTarget.dataset.field;
    if (!field) return;
    this.setData({ [field]: e.detail.value });
  }
});