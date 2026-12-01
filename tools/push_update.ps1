# 把本地最新代码/配置推到 GitHub，并触发一次自动构建
# 令牌用 Windows DPAPI 加密保存在 config\.token.secure，只有本机本用户能解密
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'

$root = Split-Path -Parent $PSScriptRoot
$tokenFile = Join-Path $root 'config\.token.secure'
if (-not (Test-Path $tokenFile)) {
    Write-Host "找不到 $tokenFile" -ForegroundColor Red
    Write-Host "请重新创建 GitHub 令牌，然后运行：tools\save_token.ps1" -ForegroundColor Yellow
    exit 1
}

# 解密令牌，放进环境变量（不落盘、不打印）
$sec = (Get-Content $tokenFile -Raw).Trim() | ConvertTo-SecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
try { $env:GITHUB_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }

# 找 Python
$py = $null
foreach ($cand in @('python', "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
                    "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe")) {
    try { $cmd = Get-Command $cand -ErrorAction Stop; $py = $cmd.Source; break } catch {}
}
if (-not $py) {
    $py = 'C:\Users\Administrator\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
}
if (-not (Test-Path $py)) {
    Write-Host "找不到 Python，请先安装 Python 3.10+" -ForegroundColor Red
    exit 1
}

Write-Host "推送中，请稍候（约 2-4 分钟）..." -ForegroundColor Cyan
& $py (Join-Path $root 'tools\github_setup.py')
if ($LASTEXITCODE -ne 0) { Write-Host "推送失败" -ForegroundColor Red; exit $LASTEXITCODE }
