"""微羽网页版接口冒烟测试：健康检查与首页可访问。

运行：python -m pytest tests/  （或直接 python tests/test_app.py）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app import app  # noqa: E402


def test_health():
    resp = app.test_client().get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"ok": True, "service": "weiyu"}


def test_index():
    resp = app.test_client().get("/")
    assert resp.status_code == 200
    assert "微羽" in resp.get_data(as_text=True)


def test_analyze_requires_video():
    resp = app.test_client().post("/analyze", data={})
    assert resp.status_code == 400


if __name__ == "__main__":
    test_health()
    test_index()
    test_analyze_requires_video()
    print("ok")
