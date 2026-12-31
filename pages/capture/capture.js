Page({
  data: {
    racketHand: 'right',
    videoPath: '',
    durationText: '',
    sizeText: '',
    sourceText: ''
  },
  chooseHand(event) {
    this.setData({ racketHand: event.currentTarget.dataset.hand });
  },
  chooseVideo(event) {
    const source = event.currentTarget.dataset.source;
    wx.chooseMedia({
      count: 1,
      mediaType: ['video'],
      sourceType: [source],
      maxDuration: 15,
      camera: 'back',
      success: (res) => {
        const file = res.tempFiles && res.tempFiles[0];
        if (!file) return;
        this.setData({
          videoPath: file.tempFilePath,
          durationText: file.duration ? Math.round(file.duration) + ' 秒' : '',
          sizeText: file.size ? (file.size / 1024 / 1024).toFixed(1) + ' MB' : '',
          sourceText: source === 'camera' ? '手机录制' : '相册上传'
        });
      },
      fail: (err) => {
        if (err && err.errMsg && err.errMsg.indexOf('cancel') !== -1) return;
        wx.showToast({ title: '没有选到视频', icon: 'none' });
      }
    });
  },
  useSample() {
    this.setData({
      videoPath: '',
      durationText: '8 秒',
      sizeText: '',
      sourceText: '示例视频'
    });
    wx.showToast({ title: '已使用示例视频', icon: 'none' });
  },
  submit() {
    if (!this.data.sourceText) {
      wx.showToast({ title: '先录制或上传一段视频', icon: 'none' });
      return;
    }
    wx.setStorageSync('badminton_current_task', {
      racketHand: this.data.racketHand,
      videoPath: this.data.videoPath,
      durationText: this.data.durationText,
      sourceText: this.data.sourceText
    });
    wx.navigateTo({ url: '/pages/analyzing/analyzing' });
  }
});
