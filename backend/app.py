#!/usr/bin/env python3
"""微羽后端：微信云托管容器服务。

小程序通过 wx.cloud.callContainer 调用：
  POST /analyze  multipart: video=<mp4>, hand=right|left
返回 report.json 内容（指标+建议），关键帧以 base64 附带。
健康检查：GET /  或 GET /health
"""
import base64, json, os, subprocess, sys, tempfile, uuid
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100MB

@app.get("/")
def index():
    return send_from_directory(os.path.join(os.path.dirname(__file__), "static"), "index.html")

@app.get("/health")
def health():
    return jsonify(ok=True, service="weiyu-backend")

@app.post("/analyze")
def analyze():
    if "video" not in request.files:
        return jsonify(ok=False, error="missing video file"), 400
    hand = request.form.get("hand", "right")
    if hand not in ("right", "left"):
        hand = "right"
    technique = request.form.get("technique", "clear")
    if technique not in ("clear", "smash", "serve"):
        technique = "clear"
    work = tempfile.mkdtemp(prefix="weiyu-")
    video_path = os.path.join(work, "input.mp4")
    request.files["video"].save(video_path)
    out_dir = os.path.join(work, "output")
    proc = subprocess.run(
        [sys.executable, os.path.join(os.path.dirname(__file__), "analyze_clear.py"),
         video_path, "--hand", hand, "--technique", technique, "--out", out_dir],
        capture_output=True, text=True, timeout=300)
    report_path = os.path.join(out_dir, "report.json")
    if proc.returncode != 0 or not os.path.exists(report_path):
        print("ANALYZE FAILED:\n", proc.stderr[-2000:], flush=True)
        return jsonify(ok=False, error="analysis failed",
                       detail=proc.stderr[-800:]), 500
    with open(report_path, encoding="utf-8") as fh:
        report = json.load(fh)
    # 关键帧 base64 附带（小程序直接显示；后续可改存云存储返回 fileID）
    keyframes = {}
    kf_dir = os.path.join(out_dir, "keyframes")
    if os.path.isdir(kf_dir):
        for name in sorted(os.listdir(kf_dir)):
            with open(os.path.join(kf_dir, name), "rb") as fh:
                keyframes[name] = "data:image/jpeg;base64," + base64.b64encode(fh.read()).decode()
    report["ok"] = True
    report["keyframes"] = keyframes
    return jsonify(report)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "80")))
