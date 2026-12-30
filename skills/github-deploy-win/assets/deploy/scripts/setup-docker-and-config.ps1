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

function Install-DockerDesktop {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($winget) {
        & winget install --id Docker.DockerDesktop -e --accept-package-agreements --accept-source-agreements
        if ($LASTEXITCODE -eq 0 -and (Test-Path $dockerExe)) { return }
        Write-Step 'DOCKER' "winget install failed (exit $LASTEXITCODE), falling back to direct download"
    } else {
        Write-Step 'DOCKER' 'winget not available, falling back to direct download'
    }

    $installer = Join-Path $env:TEMP 'DockerDesktopInstaller.exe'
    try {
        Invoke-WebRequest -Uri 'https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe' -OutFile $installer -ErrorAction Stop
    } catch {
        Write-Output "::error::Docker Desktop download failed: $($_.Exception.Message)"
        exit 1
    }
    $signature = Get-AuthenticodeSignature -FilePath $installer
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Docker') {
        Remove-Item -Force $installer -ErrorAction SilentlyContinue
        Write-Output "::error::Docker Desktop installer signature verification failed: $($signature.Status)"
        exit 1
    }
    Write-Step 'DOCKER' 'run Docker Desktop installer'
    Start-Process -FilePath $installer -ArgumentList 'install', '--quiet', '--accept-license' -Wait
    Remove-Item -Force $installer -ErrorAction SilentlyContinue
    if (-not (Test-Path $dockerExe)) {
        Write-Output '::error::Docker Desktop install finished but docker.exe is still missing'
        exit 1
    }
}

Write-Step 'DOCKER' "check $dockerExe"
if (-not (Test-Path $dockerExe)) {
    Write-Step 'DOCKER' 'not installed, installing Docker Desktop'
    Install-DockerDesktop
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
