function buildMockReport(racketHand) {
  const handText = racketHand === 'left' ? '左手持拍' : '右手持拍';
  return {
    isMock: true,
    actionName: '高远球',
    racketHand: racketHand,
    racketHandText: handText,
    summary: '动作框架基本完整，侧身准备不错；下一步优先把击球点再往上、往前送。',
    videoQuality: '可分析（模拟）',
    phases: [
      { name: '准备', level: '较好', percent: 82, note: '侧身较充分，非持拍手有指向来球的动作。' },
      { name: '引拍', level: '待改进', percent: 64, note: '持拍肘略有下沉，拍头后倒不够充分。' },
      { name: '击球', level: '待改进', percent: 61, note: '击球点偏低，肘部没有完全伸展。' },
      { name: '随挥回位', level: '一般', percent: 73, note: '随挥较完整，但回位启动稍慢。' }
    ],
    strengths: ['准备阶段侧身意识较好', '随挥方向基本完整，没有明显收拍过早'],
    issues: [
      {
        title: '击球点偏低',
        time: '00:04.2',
        detail: '击球时手臂还没有完全向上伸展，容易把高远球打得不够高、不够远。',
        suggestion: '想象在头顶前方最高点击球，击球前先把身体向上伸展。'
      },
      {
        title: '引拍时肘部下沉',
        time: '00:03.1',
        detail: '肘部低于肩部会缩短挥拍半径，也会让发力顺序变得不顺。',
        suggestion: '引拍时让肘部保持在肩部附近，拍头自然向后倒。'
      },
      {
        title: '回位启动稍慢',
        time: '00:05.0',
        detail: '击球后重心停留较久，下一拍启动会慢半步。',
        suggestion: '随挥结束后立刻小跳回正，恢复准备姿势。'
      }
    ],
    drill: {
      title: '下一次只练：高点击球',
      detail: '做 3 组原地挥拍，每组 10 次。每次都在头顶前方最高点停顿 1 秒，检查肘部是否伸展，再完成随挥和回位。'
    }
  };
}

module.exports = { buildMockReport };
