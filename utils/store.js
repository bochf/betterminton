const { buildMockReport } = require('./mock');
const HISTORY_KEY = 'badminton_history_v1';

function seedRecord() {
  return {
    id: 'sample-1',
    createdAtText: '示例记录',
    sourceText: '示例视频',
    durationText: '8 秒',
    videoPath: '',
    report: buildMockReport('right')
  };
}

function getHistory() {
  const value = wx.getStorageSync(HISTORY_KEY);
  if (value === '' || value === undefined || value === null) {
    const seed = [seedRecord()];
    wx.setStorageSync(HISTORY_KEY, seed);
    return seed;
  }
  return Array.isArray(value) ? value : [];
}

function saveHistory(records) {
  wx.setStorageSync(HISTORY_KEY, records);
}

function addRecord(record) {
  const records = getHistory().filter((item) => item.id !== 'sample-1');
  records.unshift(record);
  saveHistory(records);
  return record;
}

function getRecord(id) {
  const records = getHistory();
  if (!id) return records[0] || null;
  return records.find((item) => item.id === id) || null;
}

function deleteRecord(id) {
  const records = getHistory().filter((item) => item.id !== id);
  saveHistory(records);
  return records;
}

module.exports = { getHistory, addRecord, getRecord, deleteRecord };
