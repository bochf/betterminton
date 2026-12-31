const store = require('../../utils/store');
const { buildMockReport } = require('../../utils/mock');

Page({
  data: {
    progress: 0,
    stepText: '准备上传视频',
    steps: ['上传视频', '检查画面质量', '提取动作阶段', '生成技术建议']
  },
  timers: [],
  onLoad() {
    const task = wx.getStorageSync('badminton_current_task') || {};
    this.task = task;
    const updates = [
      [18, '正在上传视频'],
      [42, '正在检查画面质量'],
      [68, '正在提取准备、引拍、击球和回位阶段'],
      [88, '正在生成技术建议'],
      [100, '分析完成']
    ];
    updates.forEach((item, index) => {
      const timer = setTimeout(() => {
        this.setData({ progress: item[0], stepText: item[1] });
        if (item[0] === 100) this.finish();
      }, 650 * (index + 1));
      this.timers.push(timer);
    });
  },
  onUnload() {
    this.timers.forEach((timer) => clearTimeout(timer));
  },
  finish() {
    const now = new Date();
    const pad = (n) => (n < 10 ? '0' + n : '' + n);
    const record = {
      id: 'record-' + Date.now(),
      createdAtText: now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate()) + ' ' + pad(now.getHours()) + ':' + pad(now.getMinutes()),
      sourceText: this.task.sourceText || '示例视频',
      durationText: this.task.durationText || '',
      videoPath: this.task.videoPath || '',
      report: buildMockReport(this.task.racketHand || 'right')
    };
    store.addRecord(record);
    wx.redirectTo({ url: '/pages/report/report?id=' + record.id });
  }
});
