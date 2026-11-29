# Local origin smoke test. Fails the CI job and dumps diagnostics when the app
# does not answer on loopback within the timeout.

$ErrorActionPreference = 'Continue'

function Write-Step {
    param([string]$Name, [string]$Message)
    Write-Output "[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] [$Name] $Message"
}

$port = if ($env:APP_PORT) { $env:APP_PORT } else { '3000' }
$path = if ($env:HEALTH_PATH) { $env:HEALTH_PATH } else { '/' }
$project = if ($env:PROJECT_NAME) { $env:PROJECT_NAME } else { 'app' }
$composeFile = if ($env:COMPOSE_FILE) { $env:COMPOSE_FILE } else { 'deploy/compose.deploy.yml' }
$url = "http://127.0.0.1:$port$path"

Write-Step 'SMOKE' "poll $url for up to 30s"
$healthy = $false
for ($i = 0; $i -lt 30; $i++) {
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 3
        if ($response.StatusCode -eq 200) {
            Write-Step 'SMOKE' "healthy after ${i}s"
            $healthy = $true
            break
        }
    } catch { }
    Start-Sleep -Seconds 1
}

if (-not $healthy) {
    Write-Output "::error::App did not answer 200 at $url within 30s"
    Write-Step 'DIAG' 'compose logs'
    docker compose -f $composeFile logs --tail 100
    Write-Step 'DIAG' 'containers'
    docker ps -a
    Write-Step 'DIAG' "inspect $project"
    docker inspect -f '{{.State.Status}} {{.State.Health.Status}} {{json .Mounts}}' $project
    Write-Step 'DIAG' 'services'
    Get-Service cloudflared, sshd -ErrorAction SilentlyContinue |
        ForEach-Object { Write-Output ("SERVICE " + $_.Name + " " + $_.Status) }
    exit 1
}

$container = docker inspect -f '{{.State.Health.Status}}' $project 2>$null
Write-Step 'SMOKE' "container health: $container"
exit 0
