$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot
try {
    $commitSha = git rev-parse HEAD 2>$null
    if ($LASTEXITCODE -eq 0 -and $commitSha) {
        $env:GIT_COMMIT = $commitSha.Trim()
    }
    docker compose up --build
    if ($LASTEXITCODE -ne 0) {
        throw 'Docker Compose failed to start the DeliverIQ stack.'
    }
}
finally {
    Pop-Location
}
