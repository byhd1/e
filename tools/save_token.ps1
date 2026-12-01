# 保存 GitHub 令牌（DPAPI 加密，只有本机本用户能解密）
# 用法：把令牌粘贴到提示符后回车
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$dest = Join-Path $root 'config\.token.secure'
$plain = Read-Host "请粘贴 GitHub 令牌（ghp_ 开头，粘贴后回车；不会显示）" -AsSecureString
$plain | ConvertFrom-SecureString | Set-Content -Path $dest -Encoding ASCII
Write-Host "已加密保存到 config\.token.secure" -ForegroundColor Green
Write-Host "以后更新配置只需要运行 tools\push_update.bat" -ForegroundColor Green
