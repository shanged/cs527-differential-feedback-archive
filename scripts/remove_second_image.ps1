param([switch]$Remove)

$expected = 'sha256:0e5b13193f2da19007126d1828b7da0de608aea304caaee24c5014276451a8e0'
$digestRef = 'swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-7373@sha256:0e5b13193f2da19007126d1828b7da0de608aea304caaee24c5014276451a8e0'

$actual = docker image inspect $digestRef --format '{{.Id}}' 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Output 'Second-issue image reference is absent; nothing to remove.'
    exit 0
}
if ($actual.Trim() -ne $expected) {
    throw "Reference $digestRef points to an unexpected image: $actual"
}
$containers = @(docker ps -a --filter "ancestor=$expected" --format '{{.ID}}')
if ($LASTEXITCODE -ne 0) { throw 'Could not verify containers using the second image.' }
if ($containers.Count -gt 0 -and $containers[0]) {
    throw 'A container still uses the image. No container was removed; inspect it manually.'
}
if (-not $Remove) {
    Write-Output "Preview only: would remove only $digestRef."
    Write-Output 'Rerun with -Remove for exact-image removal. Other images and build cache are untouched.'
    exit 0
}
docker image rm $digestRef
if ($LASTEXITCODE -ne 0) { throw "Docker image removal failed for $digestRef; inspect manually." }
Write-Output "Removed the second-issue image reference for $expected."
