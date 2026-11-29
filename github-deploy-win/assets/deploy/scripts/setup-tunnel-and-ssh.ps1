# Cloudflare Tunnel service reconciliation and OpenSSH key-based access.
# Runs in CI on the self-hosted runner. Idempotent; safe to run on every deploy.

$ErrorActionPreference = 'Continue'

function Write-Step {
    param([string]$Name, [string]$Message)
    Write-Output "[$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))] [$Name] $Message"
}

function Resolve-CloudflaredExe {
    foreach ($candidate in @(
            'C:\Program Files\cloudflared\cloudflared.exe',
            'C:\Program Files (x86)\cloudflared\cloudflared.exe'
        )) {
        if (Test-Path $candidate) { return $candidate }
    }
    $command = Get-Command cloudflared -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    return $null
}

Write-Step 'TUNNEL' 'locate cloudflared'
$exe = Resolve-CloudflaredExe
if (-not $exe) {
    Write-Step 'TUNNEL' 'not installed, installing'
    winget install --id Cloudflare.cloudflared -e --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        Write-Output '::error::cloudflared install failed'
        exit $LASTEXITCODE
    }
    $exe = Resolve-CloudflaredExe
}
if (-not $exe) {
    Write-Output '::error::cloudflared executable not found after install'
    exit 1
}
& $exe --version

$service = Get-Service cloudflared -ErrorAction SilentlyContinue
if (-not $service) {
    if (-not $env:CLOUDFLARED_TUNNEL_TOKEN) {
        Write-Output '::error::cloudflared service is absent and CLOUDFLARED_TUNNEL_TOKEN is empty. A blank host needs a tunnel token to create the connector.'
        exit 1
    }
    Write-Step 'TUNNEL' 'install service with connector token'
    & $exe service install $env:CLOUDFLARED_TUNNEL_TOKEN
    if ($LASTEXITCODE -ne 0) {
        Write-Output '::error::cloudflared service install failed'
        exit $LASTEXITCODE
    }
    Start-Sleep -Seconds 3
    $service = Get-Service cloudflared -ErrorAction SilentlyContinue
}
if (-not $service) {
    Write-Output '::error::cloudflared service still absent after install'
    exit 1
}

Set-Service cloudflared -StartupType Automatic
if ($service.Status -ne 'Running') { Start-Service cloudflared }
sc.exe failure cloudflared reset= 86400 actions= restart/5000/restart/5000/restart/5000 | Out-Null
Write-Step 'TUNNEL' "service $((Get-Service cloudflared).Status)"

Write-Step 'SSH' 'ensure OpenSSH Server capability'
$capability = Get-WindowsCapability -Online -Name 'OpenSSH.Server~~~~0.0.1.0' -ErrorAction SilentlyContinue
if ($capability -and $capability.State -ne 'Installed') {
    Add-WindowsCapability -Online -Name 'OpenSSH.Server~~~~0.0.1.0' | Out-Null
}
Set-Service sshd -StartupType Automatic
if ((Get-Service sshd).Status -ne 'Running') { Start-Service sshd }
if (-not (Get-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -DisplayName 'OpenSSH Server (TCP 22)' `
        -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22 | Out-Null
}

$keyFile = 'C:\ProgramData\ssh\administrators_authorized_keys'
if ($env:SSH_PUBLIC_KEY) {
    Write-Step 'SSH' "authorize public key in $keyFile"
    $desired = ($env:SSH_PUBLIC_KEY -split "`r?`n" | ForEach-Object { $_.Trim().Trim('"') } |
        Where-Object { $_ -match '^(ssh-|ecdsa-)' })
    $existing = @()
    if (Test-Path $keyFile) {
        $existing = Get-Content $keyFile | ForEach-Object { $_.Trim() } | Where-Object { $_ }
        $existing = $existing | Where-Object { $_ -match '^(ssh-|ecdsa-)' }
    }
    $merged = @($existing) + @($desired) | Select-Object -Unique
    Set-Content -Path $keyFile -Value ($merged -join "`r`n") -Encoding ASCII
    icacls.exe $keyFile /inheritance:r | Out-Null
    icacls.exe $keyFile /grant 'Administrators:F' 'SYSTEM:F' | Out-Null
    icacls.exe $keyFile /setowner 'Administrators' | Out-Null
    Restart-Service sshd
}
Write-Step 'SSH' "sshd $((Get-Service sshd).Status), key file present: $(Test-Path $keyFile)"
