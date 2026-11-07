param([switch]$Remove)

# Dry-run by default. Only the two project-owned, immutable prospective images
# are in scope; this script never prunes shared Docker data or build cache.
$images = @(
    @{
        Id = 'sha256:366912c016c578c45662a842d305fbd94ab8e7b5ccc6328fab388d4e7dda66d8'
        Ref = 'swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-7168@sha256:366912c016c578c45662a842d305fbd94ab8e7b5ccc6328fab388d4e7dda66d8'
    },
    @{
        Id = 'sha256:c190b1e0539cef0e292e5c6e6219734f298d1bdee17189e497c5b116d8c0ca7f'
        Ref = 'swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-5221@sha256:c190b1e0539cef0e292e5c6e6219734f298d1bdee17189e497c5b116d8c0ca7f'
    }
)

$present = @()
foreach ($image in $images) {
    $actual = docker image inspect $image.Ref --format '{{.Id}}' 2>$null
    if ($LASTEXITCODE -ne 0) { continue }
    if ($actual.Trim() -ne $image.Id) {
        throw "Image reference differs from the pinned ID: $($image.Ref)"
    }
    $containers = @(docker ps -a --filter "ancestor=$($image.Id)" --format '{{.ID}}')
    if ($LASTEXITCODE -ne 0) { throw 'Cannot verify dependent containers.' }
    if ($containers.Count -gt 0 -and $containers[0]) {
        throw "A container still uses $($image.Id); no image was removed."
    }
    $present += $image
}

if (-not $Remove) {
    foreach ($image in $present) { Write-Output "Preview only: would remove $($image.Ref)" }
    Write-Output 'Use -Remove for exact-image removal. Other images and build cache are untouched.'
    exit 0
}
foreach ($image in $present) {
    docker image rm $image.Ref
    if ($LASTEXITCODE -ne 0) { throw "Image removal failed for $($image.Ref)." }
}
Write-Output "Removed $($present.Count) prospective image reference(s)."
