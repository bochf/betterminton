# 微羽网页版本地启动脚本（Windows PowerShell + uv）
# MediaPipe 0.10.18 需要 Python 3.12，uv 会按根目录 .python-version 自动准备。
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$ip = (Get-NetIPAddress -AddressFamily IPv4 |
       Where-Object { $_.IPAddress -like "192.168.*" -or $_.IPAddress -like "10.*" } |
       Select-Object -First 1).IPAddress
Write-Host "本机地址: http://127.0.0.1:18080"
if ($ip) { Write-Host "手机地址（同一 Wi-Fi）: http://${ip}:18080" }
$env:PORT = "18080"
uv run --python 3.12 python backend/app.py
