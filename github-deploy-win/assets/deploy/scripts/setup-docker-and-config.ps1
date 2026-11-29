# Docker Desktop presence, headless boot task, and credential-free CLI config.
# Runs in CI on the self-hosted runner. Idempotent; safe to run on every deploy.

$ErrorActionPreference = 'Continue'

function Write-Step {
    param([string]$Name, [string]$Message)
    Write-Output "[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] [$Name] $Message"
}

function Assert-Exit {
    param([string]$Name)
    if ($LASTEXITCODE -ne 0) {
        Write-Output "::error::$Name failed with exit code $LASTEXITCODE"
        exit $LASTEXITCODE
    }
}

$dockerExe = 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
$dockerConfig = 'C:\deploy\docker-config'

# Resolve the interactive account that owns Docker Desktop. Inside a Windows
# service session $env:USERNAME can resolve to the machine account, so read the
# real identity from whoami.
$identity = ((& whoami) -replace '^.*\\', '')
$account = "$env:COMPUTERNAME\$identity"
Write-Step 'DOCKER' "identity $account"

Write-Step 'DOCKER' "check $dockerExe"
if (-not (Test-Path $dockerExe)) {
    Write-Step 'DOCKER' 'not installed, installing Docker Desktop'
    winget install --id Docker.DockerDesktop -e --accept-package-agreements --accept-source-agreements
    Assert-Exit 'winget install Docker.DockerDesktop'
    if (-not (Test-Path $dockerExe)) {
        Write-Output '::error::Docker Desktop install finished but docker.exe is still missing'
        exit 1
    }
}

$groupMembers = (Get-LocalGroupMember -Group 'docker-users' -ErrorAction SilentlyContinue).Name
if ($groupMembers -notcontains $account) {
    Write-Step 'DOCKER' "add $account to docker-users"
    Add-LocalGroupMember -Group 'docker-users' -Member $account -ErrorAction SilentlyContinue
}

Write-Step 'DOCKER' 'register headless boot task'
$taskName = 'DockerDesktop-Headless'
$action = New-ScheduledTaskAction -Execute $dockerExe -Argument 'desktop start --detach'
$trigger = New-ScheduledTaskTrigger -AtStartup
$principal = New-ScheduledTaskPrincipal -UserId $account -LogonType S4U -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit 0 -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
try {
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger `
        -Principal $principal -Settings $settings -Force -ErrorAction Stop | Out-Null
    Write-Step 'DOCKER' "boot task $taskName registered"
} catch {
    Write-Output "::warning::Could not register the $taskName boot task: $($_.Exception.Message). Docker still starts on demand, but will not start automatically after a reboot."
}

Write-Step 'DOCKER' 'probe daemon'
& $dockerExe version 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Step 'DOCKER' 'daemon not answering, starting desktop engine'
    & $dockerExe desktop start --detach 2>&1 | Out-Null
    $ready = $false
    for ($i = 0; $i -lt 18; $i++) {
        Start-Sleep -Seconds 5
        & $dockerExe version 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    }
    if (-not $ready) {
        Write-Output '::error::Docker Desktop daemon did not start within 90s. A fresh WSL 2 install can require a server reboot to finish initialization.'
        exit 1
    }
}
& $dockerExe version
Write-Step 'DOCKER' 'daemon reachable'

Write-Step 'CONFIG' "create $dockerConfig"
New-Item -ItemType Directory -Force -Path $dockerConfig | Out-Null
$contexts = Join-Path $env:USERPROFILE '.docker\contexts'
if ((Test-Path $contexts) -and -not (Test-Path (Join-Path $dockerConfig 'contexts'))) {
    Copy-Item -Recurse -Force $contexts (Join-Path $dockerConfig 'contexts') -ErrorAction SilentlyContinue
}
Set-Content -Path (Join-Path $dockerConfig 'config.json') -Value '{"auths":{},"currentContext":"desktop-linux"}' -Encoding ASCII
$env:DOCKER_CONFIG = $dockerConfig

& $dockerExe info --format '{{.ServerVersion}}'
Assert-Exit 'docker info'
Write-Step 'CONFIG' "DOCKER_CONFIG=$dockerConfig"
