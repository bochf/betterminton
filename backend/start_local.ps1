# 微羽本地后端启动脚本（Windows PowerShell + uv）
# MediaPipe 0.10.18 需要 Python 3.12，uv 会按 .python-version 自动准备。
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$ip = (Get-NetIPAddress -AddressFamily IPv4 |
       Where-Object { $_.IPAddress -like "192.168.*" -or $_.IPAddress -like "10.*" } |
       Select-Object -First 1).IPAddress
Write-Host "模拟器地址: http://127.0.0.1:18080"
if ($ip) { Write-Host "真机地址（填入 utils/config.js）: http://${ip}:18080" }
$env:PORT = "18080"
uv run --python 3.12 python app.py
