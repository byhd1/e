$ErrorActionPreference = 'Stop'
$root = 'E:\Deepseek工作区\belarus-events'
Set-Location $root
$node = 'C:\Users\Administrator\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe'
$names = @('_cdp_p1_test.js','_cdp_p1b_test.js','_cdp_p2_test.js','_cdp_p3_test.js','_cdp_p5_test.js','_cdp_p6_test.js','_cdp_p7_test.js','_cdp_p8_test.js','_cdp_p9_test.js','_cdp_p10_test.js','_cdp_p11_test.js','_cdp_p12_test.js','_cdp_p13_test.js','_cdp_p14_test.js','_cdp_p17_test.js','_cdp_p18_test.js','_cdp_p19_test.js','_cdp_p20_test.js','_cdp_p21_test.js','_cdp_p22_test.js','_cdp_p23_test.js','_cdp_p24_test.js','_cdp_p25_test.js','_cdp_p26_test.js','_cdp_p27_test.js','_cdp_p28_test.js','_cdp_p31_test.js','_cdp_p32_test.js','_cdp_p33_test.js','_cdp_p35_test.js','_cdp_p36_test.js','_cdp_p37_test.js','_cdp_p38_test.js','_cdp_p39_test.js','_cdp_p40_test.js','_cdp_p41_test.js','_cdp_p42_test.js','_cdp_p43_test.js','_cdp_p44_test.js','_cdp_p46_test.js','_cdp_p47_test.js','_cdp_p48_test.js','_cdp_p53_test.js','_cdp_p54_test.js','_cdp_p55_test.js','_cdp_p56_test.js','_cdp_p57_test.js')
$sum = Join-Path $root 'p57_audit\cdp_p57_summary.log'
"start $(Get-Date -Format o)" | Set-Content -Encoding UTF8 $sum
$rows = @()
foreach ($n in $names) {
  $key = $n -replace '^_cdp_','' -replace '_test\.js$',''
  $out = Join-Path $root "p57_audit\cdp_p57\$key.log"
  $err = "$out.err"
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $arg = "tests\$n"
  $p = Start-Process -FilePath $node -ArgumentList $arg -WorkingDirectory $root -PassThru -NoNewWindow -RedirectStandardOutput $out -RedirectStandardError $err
  $timeout = $false
  if (-not $p.WaitForExit(200000)) { try { $p.Kill() } catch {}; $timeout = $true }
  $sw.Stop()
  $rc = if ($timeout) { 'TIMEOUT' } else { $p.ExitCode }
  Start-Sleep -Milliseconds 250
  $lines = @(); if (Test-Path $out) { $lines = Get-Content $out -Encoding UTF8 | Where-Object { $_.Trim() -ne '' } }
  $tail1 = if ($lines.Count -ge 1) { $lines[-1] } else { '' }
  $tail2 = if ($lines.Count -ge 2) { $lines[-2] } else { '' }
  if ($tail1 -notmatch '通过|checks|PASS|passed|ok|OK') { $tail2 = $tail1; $tail1 = '' }
  $line = "{0,-8} rc={1,-4} {2,5:N1}s | {3} | {4}" -f $key, $rc, $sw.Elapsed.TotalSeconds, $tail2, $tail1
  if ($tail1 -eq '') { $line = "{0,-8} rc={1,-4} {2,5:N1}s | {3}" -f $key, $rc, $sw.Elapsed.TotalSeconds, $tail2 }
  $line = $line -replace '\s+',' '
  Add-Content -Encoding UTF8 $sum $line
  $rows += [pscustomobject]@{suite=$key;rc=$rc;sec=[math]::Round($sw.Elapsed.TotalSeconds,1)}
}
"done $(Get-Date -Format o)" | Add-Content -Encoding UTF8 $sum
$bad = $rows | Where-Object { $_.rc -ne 0 }
"TOTAL=$($rows.Count) BAD=$($bad.Count)" | Add-Content -Encoding UTF8 $sum
