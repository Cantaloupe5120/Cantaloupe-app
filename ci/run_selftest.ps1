param(
    [Parameter(Mandatory = $true)]
    [string]$Exe,

    [Parameter(Mandatory = $true)]
    [string]$OutDir
)

$ErrorActionPreference = "Stop"

Write-Host "=== CANTALOUPE APP UI SELF-TEST ==="

# Resolve absolute paths
if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) {
    throw "Không tìm thấy ứng dụng: $Exe"
}

$ExePath = (Resolve-Path -LiteralPath $Exe).Path

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$OutPath = (Resolve-Path -LiteralPath $OutDir).Path

# Diagnostic files
$StdOut = Join-Path $OutPath "selftest_stdout.log"
$StdErr = Join-Path $OutPath "selftest_stderr.log"
$Result = Join-Path $OutPath "selftest_result.txt"

# Preserve existing environment
$OldDataDir = $env:CANTALOUPE_DATA_DIR
$OldDataDirExisted = Test-Path Env:CANTALOUPE_DATA_DIR

# Isolated test data directory
$TestDataDir = Join-Path $env:TEMP (
    "CantaloupeSelfTest-" + [guid]::NewGuid().ToString('N')
)

New-Item -ItemType Directory -Force -Path $TestDataDir | Out-Null
$env:CANTALOUPE_DATA_DIR = $TestDataDir

Write-Host "EXE: $ExePath"
Write-Host "OUTPUT: $OutPath"
Write-Host "DATA: $TestDataDir"

try {
    # Remove stale result from previous runs
    Remove-Item -LiteralPath $Result -Force -ErrorAction SilentlyContinue

    # Quote output path to support spaces
    $Arguments = @(
        "--selftest"
        "--selftest-out=`"$OutPath`""
    )

    Write-Host "Starting application..."

    $Process = Start-Process `
        -FilePath $ExePath `
        -ArgumentList $Arguments `
        -WorkingDirectory (Split-Path -Parent $ExePath) `
        -RedirectStandardOutput $StdOut `
        -RedirectStandardError $StdErr `
        -PassThru `
        -Wait

    Write-Host "Application Exit Code: $($Process.ExitCode)"

    Write-Host "`n=== APPLICATION STDOUT ==="

    if (Test-Path $StdOut) {
        Get-Content -LiteralPath $StdOut
    }

    Write-Host "`n=== APPLICATION STDERR ==="

    if (Test-Path $StdErr) {
        Get-Content -LiteralPath $StdErr
    }

    Write-Host "`n=== SELF-TEST RESULT ==="

    if (Test-Path $Result) {
        Get-Content -LiteralPath $Result
    }
    else {
        Write-Warning "Không tìm thấy selftest_result.txt"
    }

    if ($Process.ExitCode -ne 0) {
        throw "UI self-test thất bại. Exit code: $($Process.ExitCode). Xem log trong $OutPath"
    }

    if (-not (Test-Path -LiteralPath $Result)) {
        throw "Ứng dụng không tạo selftest_result.txt"
    }

    $Failure = Select-String `
        -LiteralPath $Result `
        -Pattern '^\s*FAIL\b'

    if ($Failure) {
    Write-Host "`n=== FAILED TEST DETAILS ===" -ForegroundColor Red

    foreach ($Item in $Failure) {
        Write-Host $Item.Line -ForegroundColor Red
    }

    throw "Có $($Failure.Count) kiểm thử UI thất bại. Xem $Result"
}

    Write-Host "`n=== CANTALOUPE UI SELF-TEST PASSED ==="
}
finally {
    if ($OldDataDirExisted) {
        $env:CANTALOUPE_DATA_DIR = $OldDataDir
    }
    else {
        Remove-Item Env:CANTALOUPE_DATA_DIR `
            -ErrorAction SilentlyContinue
    }
}
