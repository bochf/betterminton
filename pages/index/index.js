const store = require('../../utils/store');

Page({
  data: { latest: null },
  onShow() {
    const history = store.getHistory();
    this.setData({ latest: history[0] || null });
  },
  startAnalysis() { wx.navigateTo({ url: '/pages/guide/guide' }); },
  openLatest() {
    if (!this.data.latest) return;
    wx.navigateTo({ url: '/pages/report/report?id=' + this.data.latest.id });
  },
  openHistory() { wx.switchTab({ url: '/pages/history/history' }); }
});
