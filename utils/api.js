const { API_BASE } = require('./config');

function analyzeVideo(videoPath, racketHand, onProgress) {
  return new Promise((resolve, reject) => {
    const task = wx.uploadFile({
      url: API_BASE + '/analyze',
      filePath: videoPath,
      name: 'video',
      formData: { hand: racketHand || 'right' },
      timeout: 120000,
      success(res) {
        try {
          const data = JSON.parse(res.data);
          if (data.ok) resolve(data);
          else reject(new Error((data.error || '分析失败') + (data.detail ? '：' + data.detail.slice(-300) : '')));
        } catch (e) {
          reject(new Error('后端返回异常'));
        }
      },
      fail(err) {
        reject(new Error((err && err.errMsg) || '无法连接本地后端'));
      }
    });
    if (onProgress && task && task.onProgressUpdate) {
      task.onProgressUpdate((p) => onProgress(p.progress));
    }
  });
}

// 把后端 report.json 映射成报告页的数据结构
function mapBackendReport(data, racketHand) {
  const handText = racketHand === 'left' ? '左手持拍' : '右手持拍';
  const strokes = data.strokes || [];
  const phases = [];
  strokes.forEach((s) => {
    phases.push({
      name: '第' + s.stroke + '拍 · 击球点',
      level: s.wrist_above_head_ratio >= 0.15 ? '较好' : '待改进',
      percent: Math.max(10, Math.min(100, Math.round(s.wrist_above_head_ratio * 300))),
      note: '手腕高于头顶约身高的 ' + Math.round(s.wrist_above_head_ratio * 100) + '%，击球时刻 ' + s.contact_time_s + ' 秒。'
    });
    phases.push({
      name: '第' + s.stroke + '拍 · 手臂伸展',
      level: s.elbow_angle_at_contact_deg >= 150 ? '较好' : '待改进',
      percent: Math.round(s.elbow_angle_at_contact_deg / 180 * 100),
      note: '击球瞬间肘角 ' + s.elbow_angle_at_contact_deg + '°，膝角 ' + s.knee_angle_at_contact_deg + '°。'
    });
    phases.push({
      name: '第' + s.stroke + '拍 · 随挥',
      level: s.follow_through_below_hip ? '较好' : '待改进',
      percent: s.follow_through_below_hip ? 85 : 50,
      note: s.follow_through_below_hip ? '随挥完整，手腕自然下放过髋。' : '随挥后手腕没有下放到髋部以下。'
    });
  });
  const keyframes = Object.keys(data.keyframes || {}).sort().map((name) => ({
    name: name.replace('.jpg', ''),
    src: data.keyframes[name]
  }));
  return {
    isMock: false,
    actionName: '高远球',
    racketHand: racketHand,
    racketHandText: handText,
    summary: '真实分析完成：检出 ' + data.strokes_detected + ' 次高远球，关键点覆盖率 ' + Math.round(data.pose_coverage * 100) + '%。',
    videoQuality: data.pose_coverage >= 0.9 ? '可分析（关键点完整）' : '可分析（部分帧关键点缺失）',
    phases: phases,
    strengths: (data.advice || []).filter((a) => a.indexOf('不错') !== -1 || a.indexOf('充分') !== -1 || a.indexOf('完整，') !== -1),
    issues: (data.advice || []).filter((a) => a.indexOf('偏低') !== -1 || a.indexOf('未伸直') !== -1 || a.indexOf('不完整') !== -1)
      .map((a) => ({ title: '改进项', time: '', detail: a, suggestion: '对照关键帧复盘这一拍。' })),
    drill: { title: '下一次只练：高点击球', detail: '做 3 组原地挥拍，每组 10 次，在头顶前方最高点停顿 1 秒检查肘部伸展。' },
    keyframes: keyframes
  };
}

module.exports = { analyzeVideo, mapBackendReport };
