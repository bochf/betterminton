# 微羽本地后端启动脚本（Windows PowerShell）
# uv 首次运行会自动创建虚拟环境并安装项目依赖。
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$ip = (Get-NetIPAddress -AddressFamily IPv4 |
       Where-Object { $_.IPAddress -like "192.168.*" -or $_.IPAddress -like "10.*" } |
       Select-Object -First 1).IPAddress
Write-Host ""
Write-Host "后端启动中："
Write-Host "  开发者工具模拟器地址: http://127.0.0.1:18080"
if ($ip) { Write-Host "  真机调试地址（填入 utils/config.js）: http://${ip}:18080" }
Write-Host "  按 Ctrl+C 停止"
Write-Host ""
$env:PORT = "18080"
uv run python app.py
