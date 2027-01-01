# 微羽网页版容器镜像（构建上下文为仓库根目录）
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0 ffmpeg && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app.py backend/analysis.py ./
COPY backend/static ./static
EXPOSE 80
CMD exec gunicorn -b 0.0.0.0:${PORT:-80} -w 1 --timeout 300 app:app
