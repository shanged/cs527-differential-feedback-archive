param([switch]$Remove)

$expected = 'sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252'
$tag = 'cs527-differential-feedback:pytest-7432-v2'
$digestRef = 'swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-7432@sha256:8c3e3a3b9bc22d51c79424211e1e4e659d753b2f5eb6e434abf1a334dd7ef252'

$refs = @()
foreach ($ref in @($tag, $digestRef)) {
    $actual = docker image inspect $ref --format '{{.Id}}' 2>$null
    if ($LASTEXITCODE -eq 0) {
        if ($actual.Trim() -ne $expected) {
            throw "Reference $ref points to an unexpected image: $actual"
        }
        $refs += $ref
    }
}
if ($refs.Count -eq 0) {
    Write-Output 'Project image references are absent; nothing to remove.'
    exit 0
}
$containers = @(docker ps -a --filter "ancestor=$expected" --format '{{.ID}}')
if ($LASTEXITCODE -ne 0) { throw 'Could not verify containers using the pilot image.' }
if ($containers.Count -gt 0 -and $containers[0]) {
    throw 'A container still uses the image. No container was removed; inspect it manually.'
}
if (-not $Remove) {
    Write-Output "Preview only: would remove $($refs.Count) project reference(s) for $expected."
    Write-Output 'Rerun with -Remove to perform exact-image removal. Other images and build cache are untouched.'
    exit 0
}
foreach ($ref in $refs) {
    docker image rm $ref
    if ($LASTEXITCODE -ne 0) { throw "Docker image removal failed for $ref; inspect manually." }
}
Write-Output "Removed project image references for $expected."
