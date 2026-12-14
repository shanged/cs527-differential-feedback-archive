# Compact only Docker's detached data disk after the cancelled-batch cleanup.
# https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/compact-vdisk
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskOutput = Join-Path $taskRoot 'runs\storage-recovery\cancel-fresh-20261129'
$taskDisk = 'C:\Users\edrus\AppData\Local\Docker\wsl\disk\docker_data.vhdx'
$taskLog = Join-Path $taskOutput 'compaction-status.json'
$taskStopped = $false
$taskError = $null
$taskRestartError = $null

function Write-TaskStatus($state, $extra) {
    $value = @{state=$state; target=$taskDisk; detail=$extra; time=(Get-Date -Format o)}
    $value | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $taskLog -Encoding UTF8
}

try {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($identity)
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Windows Administrator privileges are required to compact this VHDX.'
    }
    $resolved = (Resolve-Path -LiteralPath $taskDisk).Path
    if ($resolved -ne $taskDisk -or (Get-Item -LiteralPath $taskDisk).Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
        throw 'Unexpected virtual disk path; refusing compaction.'
    }
    $verification = Get-Content -LiteralPath (Join-Path $taskOutput 'verification.json') -Raw | ConvertFrom-Json
    if ($verification.original_issue_count -ne 100 -or @($verification.missing_original_images).Count -ne 0 -or @($verification.cancelled_images_still_present).Count -ne 0) {
        throw 'Cancelled image removal and original-image protection must pass first.'
    }
    $running = @(& docker ps -q)
    if ($LASTEXITCODE -ne 0 -or $running.Count -ne 0) { throw 'Docker is unavailable or containers are running; refusing to stop it.' }
    $taskBeforeLength = (Get-Item -LiteralPath $taskDisk).Length
    $taskBeforeFree = (Get-PSDrive C).Free
    Write-TaskStatus 'stopping_docker' @{before_vhd_bytes=$taskBeforeLength;before_free_bytes=$taskBeforeFree}
    $taskStopped = $true
    & docker desktop stop --timeout 60 *> (Join-Path $taskOutput 'docker-stop.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop did not stop cleanly; refusing compaction.' }
    $taskUnlocked = $false
    for ($attempt=0; $attempt -lt 30; $attempt++) {
        try {
            $handle = [IO.File]::Open($taskDisk, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::None)
            $handle.Dispose()
            $taskUnlocked = $true
            break
        } catch [IO.IOException] { Start-Sleep -Seconds 2 }
    }
    if (-not $taskUnlocked) { throw 'Docker data disk is still in use; no compaction attempted.' }
    # DiskPart compacts detached dynamic VHDs. No attach, format, resize or delete.
    $taskCommands = Join-Path $taskOutput 'compact-detached-disk.txt'
    $taskSelect = 'select vdisk file="' + $taskDisk + '"'
    @($taskSelect, 'compact vdisk', 'exit') | Set-Content -LiteralPath $taskCommands -Encoding ASCII
    Write-TaskStatus 'compacting_detached_disk' @{}
    & diskpart.exe /s $taskCommands *> (Join-Path $taskOutput 'diskpart-compaction.txt')
    if ($LASTEXITCODE -ne 0) { throw 'DiskPart reported a failure; inspect the compaction log.' }
    $taskAfterLength = (Get-Item -LiteralPath $taskDisk).Length
    $taskAfterFree = (Get-PSDrive C).Free
    if ($taskAfterLength -gt $taskBeforeLength) { throw 'Unexpected virtual disk growth during compaction.' }
    $taskMetrics = @{before_vhd_bytes=$taskBeforeLength;after_vhd_bytes=$taskAfterLength;before_free_bytes=$taskBeforeFree;after_free_bytes=$taskAfterFree;reclaimed_bytes=($taskBeforeLength-$taskAfterLength)}
} catch {
    $taskError = $_.Exception.Message
} finally {
    if ($taskStopped) {
        & docker desktop start --timeout 120 *> (Join-Path $taskOutput 'docker-restart.txt')
        if ($LASTEXITCODE -ne 0) { $taskRestartError = 'Docker Desktop restart needs attention.' }
    }
    if ($taskError) { Write-TaskStatus 'failed' @{error=$taskError;restart_error=$taskRestartError} }
    elseif ($taskRestartError) { Write-TaskStatus 'restart_needs_attention' @{metrics=$taskMetrics;error=$taskRestartError} }
    else { Write-TaskStatus 'complete' $taskMetrics }
}
if ($taskError -or $taskRestartError) { exit 1 }
