# 微羽 Weiyu｜羽毛球技术动作分析（网页版）

「微羽」是一个纯网页版羽毛球技术动作分析应用：用手机或电脑浏览器录制/上传一段视频，
后端用 MediaPipe Pose 提取人体关键点，计算技术指标并给出训练建议。
当前支持三种技术：**高远球、杀球、正手发高远球**，后续会扩展更多技术与姿势矫正。

线上地址：https://weiyu-859967594343.us-east4.run.app

## 功能

- 录制视频或从相册/文件中选择视频上传（手机浏览器可用）
- 选择技术（高远球 / 杀球 / 正手发高远球）与持拍手
- 真实分析（非模拟数据）：检出击球次数、关键点覆盖率、每拍指标
  （击球点高度、肘角、挥拍速度、随挥等，按技术区分）
- 规则建议与关键帧（引拍 / 击球 / 随挥，带骨架叠加）

已知限制：击球时刻由手腕轨迹推断，可能差几帧；暂未检测球拍与羽毛球，
以手腕位置代替击球点。分析结果仅供训练参考。

## 目录结构

```
.
├── backend/
│   ├── app.py            # Flask 服务：网页、健康检查、/analyze 接口
│   ├── analysis.py       # MediaPipe 姿态分析与规则建议（命令行也可单独运行）
│   └── static/
│       ├── index.html    # 网页前端（单文件，无构建步骤）
│       └── icon.png      # 应用图标
├── scripts/
│   └── start_local.ps1   # Windows 本地启动脚本（uv）
├── tests/
│   └── test_app.py       # 接口冒烟测试
├── test-videos/          # 三种技术的测试视频（Pexels 免费授权素材）
├── Dockerfile            # 容器构建（Cloud Run 等平台直接用仓库根目录构建）
├── pyproject.toml        # 项目元数据与依赖（uv）
├── uv.lock
├── requirements.txt      # pip 依赖清单（与 pyproject.toml 保持一致）
└── .python-version       # Python 3.12（MediaPipe 0.10.18 要求）
```

## 本地运行

需要 Python 3.12。

方式一（uv，推荐）：

```bash
uv run python backend/app.py        # 默认 80 端口，可用 PORT 环境变量改
```

Windows PowerShell 也可以运行 `.\scripts\start_local.ps1`（固定 18080 端口，
并打印局域网地址，方便手机同一 Wi-Fi 访问）。

方式二（pip）：

```bash
pip install -r requirements.txt
PORT=8080 python backend/app.py
```

启动后浏览器打开 `http://127.0.0.1:8080/`（端口按实际设置）。

单独运行分析（不经网页）：

```bash
python backend/analysis.py <video.mp4> --hand right --technique clear --out output
# --technique 可选 clear（高远球）/ smash（杀球）/ serve（正手发高远球）
# 输出 output/report.json、output/annotated.mp4、output/keyframes/*.jpg
```

## 接口

- `GET /` 网页前端
- `GET /health` 健康检查，返回 `{"ok": true, "service": "weiyu"}`
- `POST /analyze` multipart 表单：
  - `video`：视频文件（mp4，最大 100MB）
  - `hand`：`right` / `left`，默认 `right`
  - `technique`：`clear` / `smash` / `serve`，默认 `clear`
  - 返回 JSON：指标、建议，关键帧以 base64 data URL 附带

## 部署（Google Cloud Run）

在仓库根目录执行（Dockerfile 在根目录，构建上下文为整个仓库）：

```bash
gcloud run deploy weiyu --source . --region us-east4 \
  --allow-unauthenticated --memory 2Gi --cpu 1 \
  --timeout 300 --max-instances 1
```

服务通过 `PORT` 环境变量监听端口（Cloud Run 自动注入），容器内用
gunicorn 单 worker 运行，分析超时上限 300 秒。

## 版本与打包

版本号写在 `pyproject.toml` 的 `version` 字段。推送到 `main` 后，
GitHub Actions（`Package web app` workflow）会自动打包 `weiyu.zip`；
若该版本还没有对应的 `v<version>` 标签，workflow 会自动创建标签并
发布 GitHub Release（附 zip）。升版本时改 `pyproject.toml` 的
`version` 再推送即可。
