const request = require('../../utils/request.js');
const baseURL = require('../../utils/request.js').baseURL;

Page({
  data: {
    userInfo: null,
    roleLabel: '学生',
    isStudent: true,
    isTeacher: false,
    isAdmin: false,

    // 学生端数据
    activeTab: 0,
    stages: [],
    currentStageId: null,
    stageName: '',
    stageDeadline: '',
    description: '',
    taskList: [],
    attachmentList: [],
    currentScore: null,
    teacherFeedback: '',
    stageAiFeedback: '',
    progress: 0,
    completedTasks: 0,
    totalTasks: 0,
    fileName: '',
    uploadedAttachment: null,
    isEvaluating: false,
    evaluationResult: null,

    // 教师端数据
    teacherStudents: [],
    loadingStudents: false,
    showStudentForm: false,
    editingStudentId: null,
    showTeacherReviewForm: false,
    teacherReviewForm: {
      studentId: null,
      studentName: '',
      stageId: null,
      filePath: '',
      score: '',
      teacherFeedback: ''
    },
    studentForm: {
      userName: '',
      userAccount: '',
      userPhone: '',
      userEmail: '',
      stageId: ''
    },
    templateStages: [],
    templateStageId: null,
    templateList: [],
    loadingTemplateList: false,

    // 管理员端数据
    adminUsers: [],
    adminStats: {
      total: 0,
      student: 0,
      teacher: 0,
      admin: 0
    },
    showAdminForm: false,
    editingAdminUserId: null,
    adminForm: {
      userName: '',
      userAccount: '',
      userRole: '0',
      stageId: '',
      teacherId: '',
      userPhone: '',
      userEmail: ''
    }
  },

  onLoad() {
    const token = wx.getStorageSync('token');
    if (!token) {
      wx.showToast({ title: '请先登录', icon: 'error' });
      setTimeout(() => {
        wx.reLaunch({ url: '/pages/login/login' });
      }, 1200);
      return;
    }

    const userInfo = wx.getStorageSync('userInfo');
    this.applyRoleState(userInfo);
    this.loadRoleData();
  },

  async onShow() {
    await this.syncCurrentUser();
    const userInfo = wx.getStorageSync('userInfo');
    if (userInfo) {
      this.applyRoleState(userInfo);
      await this.loadRoleData();
    }
  },

  onPullDownRefresh() {
    this.loadRoleData().finally(() => wx.stopPullDownRefresh());
  },

  showLoadingSafe(title) {
    if (this._loadingVisible) return;
    this._loadingVisible = true;
    wx.showLoading({ title: title || '加载中...' });
  },

  hideLoadingSafe() {
    if (!this._loadingVisible) return;
    this._loadingVisible = false;
    wx.hideLoading();
  },

  applyRoleState(userInfo) {
    const role = Number((userInfo && userInfo.userRole) || 0);
    this.setData({
      userInfo: userInfo || null,
      isStudent: role === 0,
      isTeacher: role === 1,
      isAdmin: role === 2,
      roleLabel: role === 1 ? '教师' : (role === 2 ? '管理员' : '学生')
    });
  },

  async syncCurrentUser() {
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
      console.error('同步当前用户失败:', e);
    }
  },

  async loadRoleData() {
    if (this.data.isTeacher) {
      await Promise.all([
        this.loadTeacherStudents(),
        this.loadTemplateManagerData()
      ]);
      return;
    }
    if (this.data.isAdmin) {
      await Promise.all([
        this.loadAdminUsers(),
        this.loadTemplateManagerData()
      ]);
      return;
    }
    await this.loadStageData();
  },

  async loadTemplateManagerData() {
    try {
      const stages = await request({ url: '/stage/all', method: 'GET' });
      const stageList = stages || [];
      const stageId = this.data.templateStageId || (stageList[0] && stageList[0].stageId);
      this.setData({
        templateStages: stageList,
        templateStageId: stageId || null
      });
      if (stageId) {
        await this.loadTemplateList(stageId);
      } else {
        this.setData({ templateList: [] });
      }
    } catch (e) {
      console.error('加载模板阶段失败:', e);
    }
  },

  async loadTemplateList(stageId) {
    if (!stageId) {
      this.setData({ templateList: [] });
      return;
    }
    this.setData({ loadingTemplateList: true });
    try {
      const list = await request({
        url: `/api/attachment/stage/${stageId}`,
        method: 'GET'
      });
      this.setData({ templateList: list || [] });
    } catch (e) {
      console.error('加载模板列表失败:', e);
    } finally {
      this.setData({ loadingTemplateList: false });
    }
  },

  onTemplateStageChange(e) {
    const idx = Number(e.detail.value);
    const stage = (this.data.templateStages || [])[idx];
    const stageId = stage ? Number(stage.stageId) : null;
    if (!stageId) return;
    this.setData({ templateStageId: stageId });
    this.loadTemplateList(stageId);
  },

  uploadStageTemplate() {
    const stageId = this.data.templateStageId;
    if (!stageId) {
      wx.showToast({ title: '请先选择阶段', icon: 'none' });
      return;
    }
    wx.chooseMessageFile({
      count: 1,
      type: 'file',
      success: (res) => {
        const file = res.tempFiles && res.tempFiles[0];
        if (!file) return;
        this.showLoadingSafe('上传模板中...');
        const token = wx.getStorageSync('token');
        wx.uploadFile({
          url: `${baseURL}/api/attachment/template/upload`,
          filePath: file.path,
          name: 'file',
          formData: {
            stageId: String(stageId),
            attachmentName: file.name || ''
          },
          header: { 'Authorization': token ? `Bearer ${token}` : '' },
          success: async (uploadRes) => {
            this.hideLoadingSafe();
            try {
              const data = JSON.parse(uploadRes.data || '{}');
              if (data.code === 200) {
                wx.showToast({ title: '模板上传成功', icon: 'success' });
                await this.loadTemplateList(stageId);
              } else {
                wx.showToast({ title: data.message || '上传失败', icon: 'none' });
              }
            } catch (err) {
              wx.showToast({ title: '上传响应解析失败', icon: 'none' });
            }
          },
          fail: () => {
            this.hideLoadingSafe();
            wx.showToast({ title: '上传失败', icon: 'error' });
          }
        });
      }
    });
  },

  deleteTemplate(e) {
    const attachmentId = e.currentTarget.dataset.id;
    if (!attachmentId) return;
    wx.showModal({
      title: '删除模板',
      content: '确认删除该阶段模板？',
      confirmColor: '#ef4444',
      success: async (res) => {
        if (!res.confirm) return;
        try {
          await request({
            url: `/api/attachment/${attachmentId}`,
            method: 'DELETE'
          });
          wx.showToast({ title: '删除成功', icon: 'success' });
          await this.loadTemplateList(this.data.templateStageId);
        } catch (e2) {
          console.error('删除模板失败:', e2);
        }
      }
    });
  },

  async loadStageData() {
    const userInfo = wx.getStorageSync('userInfo');
    if (!userInfo || !userInfo.userId) return;

    const stageId = userInfo.stageId || userInfo.stage_id;
    if (!stageId) {
      wx.showToast({ title: '当前未分配毕设阶段，请联系管理员', icon: 'none' });
      return;
    }

    this.showLoadingSafe('加载中...');
    try {
      const [stageDetail, stages] = await Promise.all([
        request({ url: `/stage/current_all/${userInfo.userId}`, method: 'GET' }),
        request({ url: '/stage/all', method: 'GET' })
      ]);

      const taskList = stageDetail.taskList || [];
      const stageList = stages || [];
      const activeTab = Math.max(0, stageList.findIndex(s => Number(s.stageId) === Number(stageDetail.stageId)));
      const total = taskList.length;
      const done = taskList.filter(t => Number(t.completed) === 1).length;
      const progress = total > 0 ? Math.round((done * 100) / total) : 0;

      let deadline = '';
      if (stageDetail.deadline) {
        const d = new Date(stageDetail.deadline);
        deadline = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      }

      this.setData({
        currentStageId: stageDetail.stageId || null,
        stageName: stageDetail.stageName || '未知阶段',
        stageDeadline: deadline,
        description: stageDetail.description || '',
        stages: stageList,
        taskList,
        attachmentList: stageDetail.attachmentList || [],
        currentScore: stageDetail.score == null ? null : stageDetail.score,
        teacherFeedback: stageDetail.teacherFeedback || '',
        stageAiFeedback: stageDetail.aiFeedback || '',
        progress,
        completedTasks: done,
        totalTasks: total,
        activeTab
      });
    } catch (err) {
      console.error('加载阶段数据失败:', err);
    } finally {
      this.hideLoadingSafe();
    }
  },

  async loadTeacherStudents() {
    const teacherId = this.data.userInfo && this.data.userInfo.userId;
    if (!teacherId) return;
    this.setData({ loadingStudents: true });
    try {
      const students = await request({
        url: `/api/user/teacher/${teacherId}/students`,
        method: 'GET'
      });
      this.setData({ teacherStudents: students || [] });
    } catch (e) {
      console.error('加载学生列表失败:', e);
    } finally {
      this.setData({ loadingStudents: false });
    }
  },

  async loadAdminUsers() {
    try {
      const users = await request({ url: '/api/user/list', method: 'GET' });
      const list = users || [];
      const stats = {
        total: list.length,
        student: list.filter(u => Number(u.userRole) === 0).length,
        teacher: list.filter(u => Number(u.userRole) === 1).length,
        admin: list.filter(u => Number(u.userRole) === 2).length
      };
      this.setData({ adminUsers: list, adminStats: stats });
    } catch (e) {
      console.error('加载用户列表失败:', e);
    }
  },

  openAddAdminUserForm() {
    this.setData({
      showAdminForm: true,
      editingAdminUserId: null,
      adminForm: {
        userName: '',
        userAccount: '',
        userRole: '0',
        stageId: '',
        teacherId: '',
        userPhone: '',
        userEmail: ''
      }
    });
  },

  openEditAdminUserForm(e) {
    const user = e.currentTarget.dataset.item;
    if (!user) return;
    this.setData({
      showAdminForm: true,
      editingAdminUserId: user.userId,
      adminForm: {
        userName: user.userName || '',
        userAccount: user.userAccount || '',
        userRole: String(user.userRole == null ? 0 : user.userRole),
        stageId: user.stageId == null ? '' : String(user.stageId),
        teacherId: user.teacherId == null ? '' : String(user.teacherId),
        userPhone: user.userPhone || '',
        userEmail: user.userEmail || ''
      }
    });
  },

  onAdminFormInput(e) {
    const field = e.currentTarget.dataset.field;
    this.setData({ [`adminForm.${field}`]: e.detail.value });
  },

  cancelAdminForm() {
    this.setData({ showAdminForm: false, editingAdminUserId: null });
  },

  async submitAdminForm() {
    const { adminForm, editingAdminUserId } = this.data;
    if (!adminForm.userName || !adminForm.userAccount) {
      wx.showToast({ title: '用户名和账号不能为空', icon: 'none' });
      return;
    }

    const payload = {
      userName: adminForm.userName.trim(),
      userAccount: adminForm.userAccount.trim(),
      userRole: Number(adminForm.userRole || 0),
      stageId: adminForm.stageId === '' ? null : Number(adminForm.stageId),
      teacherId: adminForm.teacherId === '' ? null : Number(adminForm.teacherId),
      userPhone: (adminForm.userPhone || '').trim(),
      userEmail: (adminForm.userEmail || '').trim()
    };

    try {
      if (editingAdminUserId) {
        await request({
          url: `/api/user/admin/users/${editingAdminUserId}`,
          method: 'PUT',
          data: payload
        });
        wx.showToast({ title: '更新成功', icon: 'success' });
      } else {
        await request({
          url: '/api/user/admin/users',
          method: 'POST',
          data: payload
        });
        wx.showToast({ title: '新增成功，默认密码123456', icon: 'none' });
      }
      this.setData({ showAdminForm: false, editingAdminUserId: null });
      await this.loadAdminUsers();
    } catch (e) {
      console.error('管理员保存用户失败:', e);
    }
  },

  deleteAdminUser(e) {
    const userId = e.currentTarget.dataset.id;
    if (!userId) return;
    wx.showModal({
      title: '删除用户',
      content: '确认删除该用户？',
      confirmColor: '#ef4444',
      success: async (res) => {
        if (!res.confirm) return;
        try {
          await request({
            url: `/api/user/admin/users/${userId}`,
            method: 'DELETE'
          });
          wx.showToast({ title: '删除成功', icon: 'success' });
          await this.loadAdminUsers();
        } catch (e) {
          console.error('管理员删除用户失败:', e);
        }
      }
    });
  },

  // ==================== 任务勾选 ====================
  async toggleTask(e) {
    const task = e.currentTarget.dataset.item;
    if (!task || !task.taskId) return;
    const localUser = wx.getStorageSync('userInfo') || {};
    const beforeStageId = Number(localUser.stageId || localUser.stage_id || 0);

    // 学生端限制：前一阶段未完成，不能修改当前阶段任务
    if (this.data.isStudent) {
      const viewStageId = Number(this.data.currentStageId || 0);
      const stageList = this.data.stages || [];
      const viewIdx = stageList.findIndex(s => Number(s.stageId) === viewStageId);

      if (viewIdx > 0) {
        const prevStage = stageList[viewIdx - 1];
        const userInfo = wx.getStorageSync('userInfo') || {};
        const userId = userInfo.userId;
        if (!userId || !prevStage || !prevStage.stageId) {
          wx.showToast({ title: '阶段校验失败，请刷新重试', icon: 'none' });
          return;
        }

        try {
          const prevDetail = await request({
            url: `/stage/detail/${userId}/${prevStage.stageId}`,
            method: 'GET'
          });
          const prevTasks = (prevDetail && prevDetail.taskList) || [];
          const prevCompleted = prevTasks.length > 0 && prevTasks.every(t => Number(t.completed) === 1);
          if (!prevCompleted) {
            wx.showToast({ title: '前一阶段未完成，不能修改后续阶段任务', icon: 'none' });
            return;
          }
        } catch (err) {
          console.error('阶段前置校验失败:', err);
          wx.showToast({ title: '阶段校验失败，请稍后重试', icon: 'none' });
          return;
        }
      }
    }

    const newStatus = task.completed === 1 ? 0 : 1;

    try {
      await request({
        url: '/task/updateStatus',
        method: 'PUT',
        data: {
          taskId: task.taskId,
          completed: newStatus
        }
      });

      // 本地更新任务列表，无需重新请求
      const taskList = this.data.taskList.map(t =>
        t.taskId === task.taskId ? { ...t, completed: newStatus } : t
      );

      // 重新计算进度
      const completedTasks = taskList.filter(t => t.completed === 1).length;
      const totalTasks = taskList.length;
      const progress = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;

      this.setData({ taskList, completedTasks, totalTasks, progress });

      // 任务状态更新后同步用户阶段，避免必须重新登录才能看到阶段变化
      await this.syncCurrentUser();
      const latestUser = wx.getStorageSync('userInfo') || {};
      const latestStageId = Number(latestUser.stageId || latestUser.stage_id || 0);
      if (latestStageId && beforeStageId && latestStageId !== beforeStageId) {
        this.applyRoleState(latestUser);
        await this.loadStageData();
      }

      wx.showToast({
        title: newStatus === 1 ? '任务已完成 ✓' : '已取消完成',
        icon: 'success',
        duration: 1500
      });

    } catch (err) {
      console.error('更新任务状态失败:', err);
      wx.showToast({ title: '操作失败，请重试', icon: 'error' });
    }
  },

  // ==================== 教师端表单 ====================
  openAddStudentForm() {
    this.setData({
      showStudentForm: true,
      editingStudentId: null,
      studentForm: { userName: '', userAccount: '', userPhone: '', userEmail: '', stageId: '' }
    });
  },

  openEditStudentForm(e) {
    const student = e.currentTarget.dataset.item;
    if (!student) return;
    this.setData({
      showStudentForm: true,
      editingStudentId: student.userId,
      studentForm: {
        userName: student.userName || '',
        userAccount: student.userAccount || '',
        userPhone: student.userPhone || '',
        userEmail: student.userEmail || '',
        stageId: student.stageId ? String(student.stageId) : ''
      }
    });
  },

  onStudentFormInput(e) {
    const field = e.currentTarget.dataset.field;
    this.setData({ [`studentForm.${field}`]: e.detail.value });
  },

  cancelStudentForm() {
    this.setData({ showStudentForm: false, editingStudentId: null });
  },

  async submitStudentForm() {
    const teacherId = this.data.userInfo && this.data.userInfo.userId;
    const { editingStudentId, studentForm } = this.data;
    if (!teacherId) return;

    if (!studentForm.userName || !studentForm.userAccount) {
      wx.showToast({ title: '姓名和账号不能为空', icon: 'none' });
      return;
    }

    const payload = {
      userName: (studentForm.userName || '').trim(),
      userAccount: (studentForm.userAccount || '').trim(),
      userPhone: (studentForm.userPhone || '').trim(),
      userEmail: (studentForm.userEmail || '').trim(),
      stageId: studentForm.stageId ? Number(studentForm.stageId) : null
    };

    try {
      if (editingStudentId) {
        await request({
          url: `/api/user/teacher/${teacherId}/students/${editingStudentId}`,
          method: 'PUT',
          data: payload
        });
        wx.showToast({ title: '更新成功', icon: 'success' });
      } else {
        await request({
          url: `/api/user/teacher/${teacherId}/students`,
          method: 'POST',
          data: payload
        });
        wx.showToast({ title: '新增成功，默认密码123456', icon: 'none' });
      }
      this.setData({ showStudentForm: false, editingStudentId: null });
      await this.loadTeacherStudents();
    } catch (e) {
      console.error('保存学生失败:', e);
    }
  },

  deleteStudent(e) {
    const studentId = e.currentTarget.dataset.id;
    const teacherId = this.data.userInfo && this.data.userInfo.userId;
    if (!studentId || !teacherId) return;

    wx.showModal({
      title: '删除学生',
      content: '删除后无法恢复，确认继续吗？',
      confirmColor: '#ef4444',
      success: async (res) => {
        if (!res.confirm) return;
        try {
          await request({
            url: `/api/user/teacher/${teacherId}/students/${studentId}`,
            method: 'DELETE'
          });
          wx.showToast({ title: '删除成功', icon: 'success' });
          await this.loadTeacherStudents();
        } catch (e) {
          console.error('删除学生失败:', e);
        }
      }
    });
  },

  async viewStudentReport(e) {
    const teacherId = this.data.userInfo && this.data.userInfo.userId;
    const student = e.currentTarget.dataset.item;
    if (!teacherId || !student || !student.userId) {
      wx.showToast({ title: '学生当前阶段为空', icon: 'none' });
      return;
    }

    try {
      const submission = await request({
        url: `/api/user/teacher/${teacherId}/students/${student.userId}/submission/${student.stageId || 0}`,
        method: 'GET'
      });

      if (!submission || !submission.filePath) {
        wx.showToast({ title: '该阶段暂无上传文件', icon: 'none' });
        return;
      }

      const fileName = submission.filePath ? submission.filePath.split(/[/\\]+/).pop() : '';
      const fileExt = fileName && fileName.includes('.') ? fileName.split('.').pop().toLowerCase() : '';
      const attachment = {
        attachmentUrl: submission.filePath,
        attachmentName: fileName,
        attachmentType: fileExt
      };
      this.previewAttachment({ currentTarget: { dataset: { item: attachment } } });
    } catch (err) {
      console.error('查看学生报告失败:', err);
    }
  },

  async openTeacherReviewForm(e) {
    const teacherId = this.data.userInfo && this.data.userInfo.userId;
    const student = e.currentTarget.dataset.item;
    if (!teacherId || !student || !student.userId) {
      wx.showToast({ title: '学生当前阶段为空', icon: 'none' });
      return;
    }
    try {
      const submission = await request({
        url: `/api/user/teacher/${teacherId}/students/${student.userId}/submission/${student.stageId || 0}`,
        method: 'GET'
      });
      this.setData({
        showTeacherReviewForm: true,
        teacherReviewForm: {
          studentId: student.userId,
          studentName: student.userName || '',
          stageId: (submission && submission.stageId) || student.stageId || null,
          filePath: (submission && submission.filePath) || '',
          score: submission && submission.score != null ? String(submission.score) : '',
          teacherFeedback: (submission && submission.teacherFeedback) || ''
        }
      });
    } catch (err) {
      console.error('打开教师评分表单失败:', err);
    }
  },

  closeTeacherReviewForm() {
    this.setData({
      showTeacherReviewForm: false,
      teacherReviewForm: {
        studentId: null,
        studentName: '',
        stageId: null,
        filePath: '',
        score: '',
        teacherFeedback: ''
      }
    });
  },

  onTeacherReviewInput(e) {
    const field = e.currentTarget.dataset.field;
    this.setData({ [`teacherReviewForm.${field}`]: e.detail.value });
  },

  previewTeacherSubmission() {
    const filePath = this.data.teacherReviewForm.filePath;
    if (!filePath) {
      wx.showToast({ title: '该阶段暂无上传文档', icon: 'none' });
      return;
    }
    const fileName = filePath.split(/[/\\]+/).pop();
    const fileExt = fileName && fileName.includes('.') ? fileName.split('.').pop().toLowerCase() : '';
    const attachment = {
      attachmentUrl: filePath,
      attachmentName: fileName,
      attachmentType: fileExt
    };
    this.previewAttachment({ currentTarget: { dataset: { item: attachment } } });
  },

  async submitTeacherReview() {
    const teacherId = this.data.userInfo && this.data.userInfo.userId;
    const form = this.data.teacherReviewForm;
    if (!teacherId || !form.studentId || !form.stageId) {
      wx.showToast({ title: '评分参数不完整', icon: 'none' });
      return;
    }
    const score = form.score === '' ? null : Number(form.score);
    if (score != null && (Number.isNaN(score) || score < 0 || score > 100)) {
      wx.showToast({ title: '评分必须在0-100之间', icon: 'none' });
      return;
    }
    try {
      await request({
        url: `/api/user/teacher/${teacherId}/students/${form.studentId}/submission/${form.stageId}/feedback`,
        method: 'POST',
        data: {
          score,
          teacherFeedback: (form.teacherFeedback || '').trim()
        }
      });
      wx.showToast({ title: '评分提交成功', icon: 'success' });
      this.closeTeacherReviewForm();
      await this.loadTeacherStudents();
    } catch (err) {
      console.error('提交教师评分失败:', err);
    }
  },

  // ==================== Tab 切换 ====================
  setTab(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    if (isNaN(idx)) return;
    this.setData({ activeTab: idx });
    const stage = (this.data.stages || [])[idx];
    const userInfo = wx.getStorageSync('userInfo');
    if (stage && userInfo && userInfo.userId) {
      this.loadStageDetailByStageId(userInfo.userId, stage.stageId);
    }
  },

  async loadStageDetailByStageId(userId, stageId) {
    try {
      const stageDetail = await request({
        url: `/stage/detail/${userId}/${stageId}`,
        method: 'GET'
      });

      let deadline = '';
      if (stageDetail.deadline) {
        const d = new Date(stageDetail.deadline);
        deadline = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      }

      this.setData({
        currentStageId: stageDetail.stageId || stageId || null,
        stageName: stageDetail.stageName || '未知阶段',
        stageDeadline: deadline,
        description: stageDetail.description || '',
        taskList: stageDetail.taskList || [],
        attachmentList: stageDetail.attachmentList || [],
        currentScore: stageDetail.score == null ? null : stageDetail.score,
        teacherFeedback: stageDetail.teacherFeedback || '',
        stageAiFeedback: stageDetail.aiFeedback || '',
        completedTasks: (stageDetail.taskList || []).filter(t => Number(t.completed) === 1).length,
        totalTasks: (stageDetail.taskList || []).length,
        progress: (stageDetail.taskList || []).length > 0
          ? Math.round(((stageDetail.taskList || []).filter(t => Number(t.completed) === 1).length * 100) / (stageDetail.taskList || []).length)
          : 0
      });
    } catch (e) {
      console.error('加载指定阶段详情失败:', e);
    }
  },

  // ==================== 文件上传与批阅 ====================
  chooseAndUploadFile() {
    wx.chooseMessageFile({
      count: 1,
      type: 'file',
      extension: ['docx', 'pdf', 'txt'],
      success: (res) => {
        const file = res.tempFiles[0];
        this.setData({ fileName: file.name, uploadedAttachment: null, evaluationResult: null });

        this.showLoadingSafe('上传中...');
        const token = wx.getStorageSync('token');

        wx.uploadFile({
          url: `${baseURL}/files/upload`,
          filePath: file.path,
          name: 'file',
          formData: { fileName: file.name },
          header: { 'Authorization': token ? `Bearer ${token}` : '' },
          success: (uploadRes) => {
            this.hideLoadingSafe();
            try {
              const result = JSON.parse(uploadRes.data);
              if (result.code === 200 && result.data) {
                this.setData({ uploadedAttachment: result.data });
                wx.showToast({ title: '上传成功', icon: 'success' });
              } else {
                wx.showToast({ title: result.message || '上传失败', icon: 'error' });
              }
            } catch (e) {
              wx.showToast({ title: '响应解析失败', icon: 'error' });
            }
          },
          fail: () => {
            this.hideLoadingSafe();
            wx.showToast({ title: '上传失败，请重试', icon: 'error' });
          }
        });
      }
    });
  },

  async startEvaluation() {
    const { uploadedAttachment } = this.data;
    if (!uploadedAttachment) {
      wx.showToast({ title: '请先上传文件', icon: 'none' });
      return;
    }

    const userInfo = wx.getStorageSync('userInfo');
    const stageId = this.data.currentStageId || (userInfo && (userInfo.stageId || userInfo.stage_id));
    if (!stageId) {
      wx.showToast({ title: '未获取到当前阶段', icon: 'error' });
      return;
    }

    this.setData({ isEvaluating: true, evaluationResult: null });
    this.showLoadingSafe('AI 批阅中...');

    try {
      const payload = {
        attachmentName: uploadedAttachment.attachmentName,
        attachmentFileName: uploadedAttachment.attachmentFileName,
        attachmentUrl: uploadedAttachment.attachmentUrl,
        attachmentSize: uploadedAttachment.attachmentSize,
        attachmentType: uploadedAttachment.attachmentType,
        stageId: stageId
      };

      const result = await request({
        url: '/stage/saveFile',
        method: 'POST',
        data: payload,
        timeout: 180000
      });

      this.setData({
        evaluationResult: {
          score: result && result.score != null ? result.score : '--',
          comment: this.normalizeEvaluationComment(result && result.comment)
        }
      });
      wx.showToast({ title: '批阅完成', icon: 'success' });
    } catch (err) {
      console.error('批阅失败:', err);
    } finally {
      this.setData({ isEvaluating: false });
      this.hideLoadingSafe();
    }
  },

  normalizeEvaluationComment(comment) {
    if (!comment) return '暂无评语';
    const compact = String(comment).replace(/\s+/g, ' ').trim();
    if (compact.length <= 120) return compact;
    return `${compact.slice(0, 120)}...`;
  },

  async submitReportOnly() {
    const { uploadedAttachment } = this.data;
    if (!uploadedAttachment) {
      wx.showToast({ title: '请先上传文件', icon: 'none' });
      return;
    }

    const userInfo = wx.getStorageSync('userInfo');
    const stageId = this.data.currentStageId || (userInfo && (userInfo.stageId || userInfo.stage_id));
    if (!stageId) {
      wx.showToast({ title: '未获取到当前阶段', icon: 'none' });
      return;
    }

    this.showLoadingSafe('提交中...');
    try {
      await request({
        url: '/stage/submitFile',
        method: 'POST',
        data: {
          attachmentName: uploadedAttachment.attachmentName,
          attachmentFileName: uploadedAttachment.attachmentFileName,
          attachmentUrl: uploadedAttachment.attachmentUrl,
          attachmentSize: uploadedAttachment.attachmentSize,
          attachmentType: uploadedAttachment.attachmentType,
          stageId: stageId
        }
      });
      wx.showToast({ title: '报告已提交给教师', icon: 'success' });
      if (userInfo && userInfo.userId) {
        await this.loadStageDetailByStageId(userInfo.userId, stageId);
      }
    } catch (err) {
      console.error('提交报告失败:', err);
    } finally {
      this.hideLoadingSafe();
    }
  },

  // ==================== 附件预览与下载 ====================
  resolveAttachmentUrl(attachment) {
    const raw = attachment && attachment.attachmentUrl;
    if (!raw) return '';
    const value = String(raw).trim();
    if (value.startsWith('http://') || value.startsWith('https://')) return value;
    if (value.startsWith('#')) return '';
    if (/^[a-zA-Z]:\\/.test(value) || value.startsWith('\\\\')) {
      return `${baseURL}/files/download?fileName=${encodeURIComponent(value)}`;
    }
    if (value.startsWith('/')) return `${baseURL}${value}`;
    return `${baseURL}/${value}`;
  },

  getAttachmentExt(attachment) {
    const fromName = (attachment && attachment.attachmentName) || '';
    const fromType = (attachment && attachment.attachmentType) || '';
    const fromUrl = (attachment && attachment.attachmentUrl) || '';
    const pickExt = (text) => {
      const m = String(text).toLowerCase().match(/\.([a-z0-9]+)(?:$|\?)/);
      return m ? m[1] : '';
    };
    const normalizeType = (text) => String(text).toLowerCase().replace(/[^a-z0-9]/g, '');
    return pickExt(fromName) || pickExt(fromUrl) || normalizeType(fromType) || 'docx';
  },

  getDownloadDir() {
    return `${wx.env.USER_DATA_PATH}/grad-helper-downloads`;
  },

  ensureDir(dirPath) {
    const fs = wx.getFileSystemManager();
    try {
      fs.accessSync(dirPath);
      return true;
    } catch (e) {
      try {
        fs.mkdirSync(dirPath, true);
        return true;
      } catch (err) {
        try {
          fs.mkdirSync(dirPath);
          return true;
        } catch (e2) {
          return false;
        }
      }
    }
  },

  sanitizeFileName(name) {
    const raw = (name || 'file').toString();
    return raw.replace(/[\\/:*?"<>|\u0000-\u001F]/g, '_').slice(0, 160);
  },

  previewAttachment(e) {
    const attachment = e.currentTarget.dataset.item;
    const url = this.resolveAttachmentUrl(attachment);
    const fileType = this.getAttachmentExt(attachment);
    if (!url) {
      wx.showToast({ title: '该文件暂无可预览地址', icon: 'none' });
      return;
    }

    this.showLoadingSafe('加载预览中...');
    const token = wx.getStorageSync('token');
    wx.downloadFile({
      url,
      header: { 'Authorization': token ? `Bearer ${token}` : '' },
      success: (res) => {
        this.hideLoadingSafe();
        if (res.statusCode !== 200) {
          wx.showToast({ title: '预览下载失败', icon: 'error' });
          return;
        }
        wx.openDocument({
          filePath: res.tempFilePath,
          fileType,
          showMenu: true,
          fail: () => {
            wx.saveFile({
              tempFilePath: res.tempFilePath,
              success: () => wx.showToast({ title: '当前文件暂不支持在线浏览，已保存到本地', icon: 'none' }),
              fail: () => wx.showToast({ title: '当前文件暂不支持在线浏览，请点击"下载"后本地打开', icon: 'none' })
            });
          }
        });
      },
      fail: () => {
        this.hideLoadingSafe();
        wx.showToast({ title: '文件下载失败', icon: 'error' });
      }
    });
  },

  downloadAttachment(e) {
    const attachment = e.currentTarget.dataset.item;
    const url = this.resolveAttachmentUrl(attachment);
    if (!url) {
      wx.showToast({ title: '该文件暂无可下载地址', icon: 'none' });
      return;
    }

    this.showLoadingSafe('下载中...');
    const token = wx.getStorageSync('token');
    wx.downloadFile({
      url,
      header: { 'Authorization': token ? `Bearer ${token}` : '' },
      success: (res) => {
        if (res.statusCode !== 200) {
          this.hideLoadingSafe();
          wx.showToast({ title: '下载失败', icon: 'error' });
          return;
        }

        const dir = this.getDownloadDir();
        const ok = this.ensureDir(dir);
        if (!ok) {
          this.hideLoadingSafe();
          wx.showToast({ title: '创建保存目录失败', icon: 'error' });
          return;
        }

        const fs = wx.getFileSystemManager();
        const safeName = this.sanitizeFileName(attachment && attachment.attachmentName);
        const targetPath = `${dir}/${Date.now()}-${safeName}`;

        fs.copyFile({
          srcPath: res.tempFilePath,
          destPath: targetPath,
          success: () => {
            this.hideLoadingSafe();
            wx.showToast({ title: '已保存到指定目录', icon: 'success' });
            wx.openDocument({ filePath: targetPath, showMenu: true });
          },
          fail: () => {
            this.hideLoadingSafe();
            wx.showToast({ title: '保存失败', icon: 'error' });
          }
        });
      },
      fail: () => {
        this.hideLoadingSafe();
        wx.showToast({ title: '下载失败', icon: 'error' });
      }
    });
  }
});
