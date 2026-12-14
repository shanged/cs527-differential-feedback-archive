param(
    [ValidateSet('run', 'preview', 'preflight', 'audit')]
    [string]$Phase = 'run'
)

$studyRepo = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $studyRepo
$studyLog = Join-Path $studyRepo 'runs/fresh-swt20-live.txt'
$studyArguments = @('-u', (Join-Path $PSScriptRoot 'run_fresh_swt20.py'), $Phase)
if ($Phase -eq 'run') {
    # The existing provider hard-limit confirmation is retained explicitly.
    $studyArguments += '--provider-limit-confirmed'
}
Write-Host "Fresh 20-issue study: $Phase. Progress log: $studyLog"
$studyPreviousUtf8 = $env:PYTHONUTF8
$studyPreviousErrorAction = $ErrorActionPreference
try {
    $env:PYTHONUTF8 = '1'
    $ErrorActionPreference = 'Continue'
    & python @studyArguments 2>&1 | Tee-Object -FilePath $studyLog -Append
    $studyExit = $LASTEXITCODE
}
finally {
    $env:PYTHONUTF8 = $studyPreviousUtf8
    $ErrorActionPreference = $studyPreviousErrorAction
}
if ($studyExit -ne 0) {
    throw "Study stopped with exit code $studyExit. Keep its records and inspect $studyLog before resuming."
}
