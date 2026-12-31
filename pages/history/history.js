const store = require('../../utils/store');

Page({
  data: { records: [] },
  onShow() { this.setData({ records: store.getHistory() }); },
  openRecord(event) {
    wx.navigateTo({ url: '/pages/report/report?id=' + event.currentTarget.dataset.id });
  },
  deleteRecord(event) {
    const id = event.currentTarget.dataset.id;
    wx.showModal({
      title: '删除这条记录？',
      content: '删除后，这份报告将从历史记录中移除。',
      success: (res) => {
        if (!res.confirm) return;
        this.setData({ records: store.deleteRecord(id) });
      }
    });
  },
  startAnalysis() { wx.navigateTo({ url: '/pages/guide/guide' }); }
});
