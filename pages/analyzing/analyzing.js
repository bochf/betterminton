const store = require('../../utils/store');
const { buildMockReport } = require('../../utils/mock');
const { analyzeVideo, mapBackendReport } = require('../../utils/api');

Page({
  data: {
    progress: 0,
    stepText: '准备上传视频',
    steps: ['上传视频', '检查画面质量', '提取动作阶段', '生成技术建议'],
    errorText: ''
  },
  onLoad() {
    const task = wx.getStorageSync('badminton_current_task') || {};
    this.task = task;
    this.start();
  },
  start() {
    this.setData({ errorText: '', progress: 5, stepText: '正在上传视频到本地后端' });
    if (!this.task.videoPath) {
      // 示例视频没有真实文件，走模拟报告
      setTimeout(() => this.finish(buildMockReport(this.task.racketHand || 'right')), 1200);
      return;
    }
    analyzeVideo(this.task.videoPath, this.task.racketHand || 'right', (p) => {
      this.setData({ progress: Math.min(60, 5 + Math.round(p * 0.55)), stepText: '正在上传视频 ' + p + '%' });
    }).then((data) => {
      this.setData({ progress: 100, stepText: '分析完成' });
      this.finish(mapBackendReport(data, this.task.racketHand || 'right'));
    }).catch((err) => {
      this.setData({
        errorText: '真实分析失败：' + err.message + '。请确认本地后端已启动（backend 目录运行 start_local.ps1），且 utils/config.js 地址正确。'
      });
    });
    // 上传完成后等待分析的进度提示
    this.waitTimer = setInterval(() => {
      if (this.data.progress >= 60 && this.data.progress < 95) {
        this.setData({ progress: this.data.progress + 5, stepText: '后端正在提取关键点并计算指标' });
      }
    }, 1000);
  },
  retry() { this.start(); },
  useMock() { this.finish(buildMockReport(this.task.racketHand || 'right')); },
  onUnload() { if (this.waitTimer) clearInterval(this.waitTimer); },
  finish(report) {
    if (this.waitTimer) clearInterval(this.waitTimer);
    const now = new Date();
    const pad = (n) => (n < 10 ? '0' + n : '' + n);
    const record = {
      id: 'record-' + Date.now(),
      createdAtText: now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate()) + ' ' + pad(now.getHours()) + ':' + pad(now.getMinutes()),
      sourceText: this.task.sourceText || '示例视频',
      durationText: this.task.durationText || '',
      videoPath: this.task.videoPath || '',
      report: report
    };
    store.addRecord(record);
    wx.redirectTo({ url: '/pages/report/report?id=' + record.id });
  }
});
