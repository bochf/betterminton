const store = require('../../utils/store');

Page({
  data: { record: null },
  onLoad(options) {
    const record = store.getRecord(options.id);
    this.setData({ record });
    if (!record) wx.showToast({ title: '报告不存在', icon: 'none' });
  },
  analyzeAgain() { wx.navigateTo({ url: '/pages/guide/guide' }); },
  openHistory() { wx.switchTab({ url: '/pages/history/history' }); },
  deleteRecord() {
    if (!this.data.record) return;
    wx.showModal({
      title: '删除这条记录？',
      content: '删除后，这份报告将从历史记录中移除。',
      success: (res) => {
        if (!res.confirm) return;
        store.deleteRecord(this.data.record.id);
        wx.switchTab({ url: '/pages/history/history' });
      }
    });
  }
});
