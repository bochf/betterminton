# 微羽后端（微信云托管）

Flask + MediaPipe Pose 容器服务，小程序用 `wx.cloud.callContainer` 调用，
不需要配置服务器域名、不需要域名 ICP 备案。

## 接口
- `GET /health` 健康检查
- `POST /analyze` multipart 表单：`video`（mp4 文件）、`hand`（right/left）
  返回 JSON：指标、建议、关键帧（base64）

## 本地测试
```bash
uv sync
uv run python app.py   # 默认 80 端口，可用 PORT 环境变量改
curl -F video=@test.mp4 -F hand=right http://127.0.0.1/analyze
```

## 部署到微信云托管
1. 微信开发者工具 → 云开发 → 开通云托管（首个环境有 3 个月免费额度）
2. 新建服务，上传本目录代码（或关联 GitHub 仓库），平台自动用 Dockerfile 构建
3. 小程序端初始化：`wx.cloud.init({ env: '你的环境ID' })`
4. 调用：
```js
wx.cloud.callContainer({
  config: { env: '你的环境ID' },
  path: '/analyze',
  method: 'POST',
  header: { 'X-WX-SERVICE': '你的服务名' },
  // 文件上传需用 wx.uploadFile 到云托管公网域名，或先传云存储再传 fileID
})
```
注意：callContainer 不支持 multipart 文件直传，正式版流程是
小程序先 `wx.cloud.uploadFile` 把视频存云存储，再把 fileID 传给容器下载分析。

## 本地免费跑通（开发测试）
1. Windows PowerShell 在本目录运行以下命令，再启动脚本（仅对当前窗口生效；关闭窗口后恢复）：
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\start_local.ps1
   ```
   首次启动时会由 `uv` 自动创建环境并安装依赖。
2. 小程序 `utils/config.js` 默认连 `http://127.0.0.1:18080`（模拟器）；
   真机调试改成脚本打印的局域网 IP，手机电脑同一 Wi-Fi
3. 微信开发者工具 → 详情 → 本地设置 → 勾选“不校验合法域名…”
4. 小程序里录制/上传视频，即可走真实分析；示例视频仍走模拟报告
