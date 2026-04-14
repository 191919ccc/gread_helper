// register.js
const request = require('../../../utils/request.js');

Page({
  data: {
    userName: '',
    userAccount: '',
    userPassword: '',
    confirmPassword: '',
    userPhone: '',
    agreeTerms: false,   // 修复：补充 agreeTerms 状态
    isLoading: false
  },

  // 修复：补全 toggleAgree（原 wxml 用 bindtap 实现勾选，比 checkbox-group 更可控）
  toggleAgree() {
    this.setData({ agreeTerms: !this.data.agreeTerms });
  },

  async handleRegister() {
    const { userName, userAccount, userPassword, confirmPassword, userPhone, agreeTerms } = this.data;

    if (!userName || !userAccount || !userPassword || !confirmPassword || !userPhone) {
      wx.showToast({ title: '请填写所有字段', icon: 'none' });
      return;
    }

    if (userPassword !== confirmPassword) {
      wx.showToast({ title: '两次密码不一致', icon: 'none' });
      return;
    }

    if (!agreeTerms) {
      wx.showToast({ title: '请先同意用户协议', icon: 'none' });
      return;
    }

    this.setData({ isLoading: true });

    try {
      await request({
        url: '/api/user/register',
        method: 'POST',
        data: {
          userName,
          userAccount,
          userPassword,
          userPhone
        }
      });

      wx.showToast({ title: '注册成功', icon: 'success' });
      setTimeout(() => {
        wx.navigateBack();  // 修复：注册成功回到上一页（登录页），比 navigateTo 更合理
      }, 1500);

    } catch (error) {
      // request.js 已统一处理 showToast，这里只打日志
      console.error('注册失败:', error);
    } finally {
      this.setData({ isLoading: false });
    }
  },

  navigateToLogin() {
    wx.navigateBack();
  }
});