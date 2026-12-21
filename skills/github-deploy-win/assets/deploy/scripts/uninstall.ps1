# Teardown of one repository's deployment on the host.
# Removes the container, the project image, and the per-repo Actions runner.
# Shared host infrastructure is never touched: Docker Desktop, the headless boot
# task, C:\deploy\docker-config, cloudflared, sshd, and other runners.
# Named volumes are preserved unless -RemoveVolumes is passed explicitly.

param(
    [Parameter(Mandatory = $true)][string]$ProjectName,
    [string]$ComposeFile,
    [string]$RunnerDir,
    [string]$ServiceName,
    [string]$RemoveToken,
    [switch]$RemoveVolumes
)

$ErrorActionPreference = 'Continue'

function Write-Step {
    param([string]$Name, [string]$Message)
    Write-Output "[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] [$Name] $Message"
}

if (-not $env:DOCKER_CONFIG -and (Test-Path 'C:\deploy\docker-config')) {
    $env:DOCKER_CONFIG = 'C:\deploy\docker-config'
}

Write-Step 'UNINSTALL' "project $ProjectName"
if ($ComposeFile -and (Test-Path $ComposeFile)) {
    $downArgs = @('compose', '-f', $ComposeFile, '-p', $ProjectName, 'down', '--rmi', 'local')
    if ($RemoveVolumes) { $downArgs += '-v' }
    & docker @downArgs
    Write-Step 'UNINSTALL' "compose down exit $LASTEXITCODE"
} else {
    & docker rm -f $ProjectName 2>&1 | Out-Null
    & docker rmi -f "$($ProjectName):local" 2>&1 | Out-Null
    Write-Step 'UNINSTALL' 'removed container and image directly (no compose file)'
}

Write-Step 'UNINSTALL' 'list remaining volumes'
docker volume ls --filter "name=$($ProjectName)_" -q

if ($RunnerDir -and (Test-Path $RunnerDir)) {
    $configCmd = Join-Path $RunnerDir 'config.cmd'
    # Unregister first so GitHub does not keep an orphaned offline runner.
    if ($RemoveToken -and (Test-Path $configCmd)) {
        Write-Step 'RUNNER' 'unregister from GitHub with removal token'
        Push-Location $RunnerDir
        & $configCmd remove --token $RemoveToken 2>&1 | ForEach-Object { Write-Step 'RUNNER' $_ }
        Write-Step 'RUNNER' "config remove exit $LASTEXITCODE"
        Pop-Location
    } elseif (Test-Path $configCmd) {
        Write-Step 'RUNNER' 'no removal token supplied; the GitHub registration stays until it is deleted in repository settings'
    }

    if (-not $ServiceName) {
        $serviceFile = Join-Path $RunnerDir '.service'
        if (Test-Path $serviceFile) { $ServiceName = (Get-Content $serviceFile -Raw).Trim() }
    }
    if (-not $ServiceName) {
        $match = Get-Service -Name 'actions.runner.*' -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -like "*$ProjectName*" } | Select-Object -First 1
        if ($match) { $ServiceName = $match.Name }
    }
    if ($ServiceName) {
        Write-Step 'RUNNER' "stop and delete service $ServiceName"
        Stop-Service -Name $ServiceName -Force -ErrorAction SilentlyContinue
        & sc.exe delete $ServiceName | Out-Null
    }
    Write-Step 'RUNNER' "delete $RunnerDir"
    Remove-Item -Recurse -Force $RunnerDir -ErrorAction SilentlyContinue
}

Write-Step 'UNINSTALL' "runner dir present: $(if ($RunnerDir) { Test-Path $RunnerDir } else { 'n/a' })"
Get-Service -Name 'actions.runner.*' -ErrorAction SilentlyContinue |
    ForEach-Object { Write-Output ("SERVICE " + $_.Name + " " + $_.Status) }
Write-Step 'UNINSTALL' 'done'
