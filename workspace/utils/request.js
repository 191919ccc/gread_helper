const ENV = 'development';
const USE_MOCK = false;

const baseURL = ENV === 'development'
  ? 'http://127.0.0.1:8080'
  : 'https://your-server.com';

const mockData = {
  login: {
    token: 'mock-token-abc123xyz789',
    user: {
      userId: 1,
      userName: '张三',
      userAccount: 'zhangsan',
      userImg: '',
      userRole: 0,
      stageId: 1
    }
  },
  upload: {
    attachmentId: null,
    attachmentName: '开题报告.docx',
    attachmentFileName: 'mock-uuid.docx',
    attachmentSize: 51200,
    attachmentType: 'docx',
    attachmentUrl: '/files/download?fileName=mock-uuid.docx',
    stageId: null
  },
  stageDetail: {
    stageId: 1,
    stageName: '开题阶段',
    deadline: '2025-05-31',
    description: '完成开题报告和任务书的撰写与提交',
    taskList: [
      { taskId: 1, taskTitle: '提交开题报告', taskDesc: '按模板完成并提交', completed: 1 },
      { taskId: 2, taskTitle: '完成任务书', taskDesc: '填写毕设任务书', completed: 0 }
    ],
    attachmentList: [
      { attachmentId: 1, attachmentName: '开题报告模板.docx', attachmentSize: '50KB', attachmentType: 'docx', attachmentUrl: '#' }
    ]
  },
  saveFile: {
    userId: 1,
    stageId: 1,
    score: 85,
    aiFeedback: '文档整体结构完整，建议补充更多细节。'
  }
};

function request(options) {
  return new Promise((resolve, reject) => {
    const timeout = options.timeout || 15000;

    if (USE_MOCK) {
      setTimeout(() => {
        if (options.url.includes('/login')) {
          resolve(mockData.login);
        } else if (options.url.includes('/files/upload')) {
          resolve(mockData.upload);
        } else if (options.url.includes('/stage/current_all')) {
          resolve(mockData.stageDetail);
        } else if (options.url.includes('/stage/saveFile')) {
          resolve(mockData.saveFile);
        } else {
          resolve({});
        }
      }, 400);
      return;
    }

    const token = wx.getStorageSync('token');

    wx.request({
      url: `${baseURL}${options.url}`,
      method: options.method || 'GET',
      data: options.data,
      header: {
        'Content-Type': 'application/json',
        'Authorization': token ? `Bearer ${token}` : '',
        ...options.header
      },
      timeout,
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          let data = res.data;
          if (typeof data === 'string') {
            try {
              data = JSON.parse(data);
            } catch (e) {}
          }

          if (data && typeof data === 'object' && data.code !== undefined) {
            const success = data.success === undefined ? data.code === 200 : data.success;
            if (!success) {
              const msg = data.message || `请求失败(${data.code})`;
              wx.showToast({ title: msg, icon: 'error' });
              reject({ code: data.code, message: msg, data: data.data });
              return;
            }
            data = data.data !== undefined ? data.data : data;
          } else if (data && data.data !== undefined) {
            data = data.data;
          }

          resolve(data);
          return;
        }

        if (res.statusCode === 401) {
          const isLoginRequest = options.url.includes('/api/user/login');
          if (!isLoginRequest) {
            wx.removeStorageSync('token');
            wx.removeStorageSync('userInfo');
            wx.reLaunch({ url: '/pages/login/login' });
          }
          const msg = res.data?.message || (isLoginRequest ? '账号或密码错误' : '登录已过期，请重新登录');
          wx.showToast({ title: msg, icon: 'error' });
          reject({ code: 401, message: msg });
          return;
        }

        const msg = res.data?.message || `请求失败(${res.statusCode})`;
        wx.showToast({ title: msg, icon: 'error' });
        reject(res.data || { message: msg });
      },
      fail: (err) => {
        console.error('网络错误:', err);
        const isTimeout = (err.errMsg || '').includes('timeout');
        const message = isTimeout ? 'AI审评超时，请稍后重试' : '网络连接失败';
        wx.showToast({ title: message, icon: 'error' });
        reject({ message, isTimeout, raw: err });
      }
    });
  });
}

module.exports = request;
module.exports.baseURL = baseURL;
