#!/usr/bin/env python3
"""微羽网页版后端：Flask 服务（网页前端 + 分析接口）。

接口：
  GET  /         网页前端（static/index.html）
  GET  /health   健康检查
  POST /analyze  multipart: video=<mp4>, hand=right|left,
                 technique=clear|smash|serve
                 返回指标与建议 JSON，关键帧以 base64 data URL 附带。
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
    return jsonify(ok=True, service="weiyu")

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
        [sys.executable, os.path.join(os.path.dirname(__file__), "analysis.py"),
         video_path, "--hand", hand, "--technique", technique, "--out", out_dir],
        capture_output=True, text=True, timeout=300)
    report_path = os.path.join(out_dir, "report.json")
    if proc.returncode != 0 or not os.path.exists(report_path):
        print("ANALYZE FAILED:\n", proc.stderr[-2000:], flush=True)
        return jsonify(ok=False, error="analysis failed",
                       detail=proc.stderr[-800:]), 500
    with open(report_path, encoding="utf-8") as fh:
        report = json.load(fh)
    # 关键帧以 base64 data URL 附带，网页端直接显示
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
