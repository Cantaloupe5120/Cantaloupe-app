param(
    [Parameter(Mandatory = $true)]
    [string]$Exe,
    [Parameter(Mandatory = $true)]
    [string]$OutDir
)
$ErrorActionPreference = "Stop"
if (-not (Test-Path -LiteralPath $Exe)) { throw "Không tìm thấy ứng dụng: $Exe" }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Write-Host "=== Cantaloupe App UI Self-Test ==="
$env:CANTALOUPE_DATA_DIR = Join-Path $env:TEMP ("CantaloupeSelfTest-" + [guid]::NewGuid().ToString('N'))
try {
    $args = @('--selftest', "--selftest-out=$OutDir")
    $p = Start-Process -FilePath $Exe -ArgumentList $args -PassThru -Wait
    if ($p.ExitCode -ne 0) { throw "UI self-test thất bại. Exit code: $($p.ExitCode)" }
    $result = Join-Path $OutDir 'selftest_result.txt'
    if (-not (Test-Path $result)) { throw 'Không tìm thấy selftest_result.txt' }
    Get-Content -LiteralPath $result | Write-Host
    if (Select-String -Path $result -Pattern '^FAIL') { throw 'Có kiểm thử UI thất bại' }
    Write-Host '=== Cantaloupe App UI Self-Test PASSED ==='
}
finally {
    Remove-Item Env:CANTALOUPE_DATA_DIR -ErrorAction SilentlyContinue
}
