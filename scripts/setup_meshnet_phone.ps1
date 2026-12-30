# Set up the OpenCode phone route. Preview is the default.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$MeshnetAddress,
    [string]$PhoneAddress = 'Any',
    [ValidateRange(1024, 65535)][int]$Port = 4097,
    [ValidatePattern('^[A-Za-z0-9._-]+$')][string]$Distro = 'Ubuntu-24.04',
    [ValidateSet('Install', 'Refresh')][string]$Mode = 'Install',
    [ValidateRange(1, 600)][int]$WaitSeconds = 300,
    [switch]$Apply
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Assert-MeshnetIPv4([string]$Address) {
    $parsed = $null
    if (-not [Net.IPAddress]::TryParse($Address, [ref]$parsed) -or
        $parsed.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork) {
        throw 'A literal Meshnet IPv4 address is required.'
    }
    $bytes = $parsed.GetAddressBytes()
    if ($bytes[0] -ne 100 -or $bytes[1] -lt 64 -or $bytes[1] -gt 127 -or
        $parsed.ToString() -ne $Address) {
        throw 'Expected a canonical Meshnet address inside 100.64.0.0/10.'
    }
}
Assert-MeshnetIPv4 $MeshnetAddress
if ($PhoneAddress -ne 'Any') { Assert-MeshnetIPv4 $PhoneAddress }

$ruleName = "AgentInfrastructure-OpenCodeMeshnet-$Port"
$forwardTask = "Agent Infrastructure OpenCode Meshnet $Port"
$wslTask = "Agent Infrastructure WSL $Distro"
if (-not $Apply) {
    [pscustomobject]@{
        Mode = 'PREVIEW: no host queries, writes, service changes or task registrations'
        Operation = $Mode
        Route = "${MeshnetAddress}:${Port} -> 127.0.0.1:${Port} -> WSL OpenShell forward"
        FirewallRemoteAddress = $PhoneAddress
        FirewallRule = $ruleName
        StartupTasks = @($forwardTask, $wslTask)
        Distro = $Distro
        Note = 'NordVPN installation, sign-in, Meshnet pairing and app pairing remain interactive.'
    } | ConvertTo-Json -Depth 4
    return
}

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Apply requires an elevated PowerShell window.'
}

function Get-ProxyRows {
    $lines = & netsh interface portproxy show v4tov4
    if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect portproxy rules.' }
    foreach ($line in $lines) {
        if ($line -match '^\s*(\d+\.\d+\.\d+\.\d+)\s+(\d+)\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+)\s*$') {
            [pscustomobject]@{ Listen=$Matches[1]; Port=[int]$Matches[2]; Target=$Matches[3]; TargetPort=[int]$Matches[4] }
        }
    }
}

function Assert-ProxySlot {
    foreach ($row in @(Get-ProxyRows)) {
        if ($row.Port -eq $Port -and $row.Listen -eq '0.0.0.0') {
            throw 'An existing wildcard listener conflicts with this Meshnet-only route.'
        }
        if ($row.Port -eq $Port -and $row.Listen -eq $MeshnetAddress -and
            ($row.Target -ne '127.0.0.1' -or $row.TargetPort -ne $Port)) {
            throw 'The existing portproxy slot points elsewhere; it was not changed.'
        }
    }
}

function Refresh-Route {
    $deadline = (Get-Date).AddSeconds($WaitSeconds)
    while (-not (Get-NetIPAddress -IPAddress $MeshnetAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue)) {
        if ((Get-Date) -ge $deadline) { throw 'Meshnet adapter did not become ready before the deadline.' }
        Start-Sleep -Seconds 2
    }
    Assert-ProxySlot
    if ((Get-Service iphlpsvc).Status -ne 'Running') { Start-Service iphlpsvc }
    $existing = @(Get-ProxyRows | Where-Object { $_.Listen -eq $MeshnetAddress -and $_.Port -eq $Port })
    $verb = if ($existing.Count) { 'set' } else { 'add' }
    & netsh interface portproxy $verb v4tov4 "listenaddress=$MeshnetAddress" "listenport=$Port" connectaddress=127.0.0.1 "connectport=$Port" protocol=tcp
    if ($LASTEXITCODE -ne 0) { throw 'Setting the task-owned portproxy route failed.' }
    # Do not restart shared IP Helper: other applications may depend on it.
}

if ($Mode -eq 'Refresh') {
    Refresh-Route
    return
}
if (Get-ScheduledTask -TaskName 'OpenCode Meshnet Forwarding' -ErrorAction SilentlyContinue) {
    throw 'The original forwarding task exists. Leave the working workstation intact; this installer targets setup.'
}
Assert-ProxySlot
$existingRule = Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue
if ($existingRule) {
    $filter = $existingRule | Get-NetFirewallAddressFilter
    $portFilter = $existingRule | Get-NetFirewallPortFilter
    if ($filter.LocalAddress -ne $MeshnetAddress -or $filter.RemoteAddress -ne $PhoneAddress -or
        $portFilter.LocalPort -ne [string]$Port -or $portFilter.Protocol -ne 'TCP' -or
        [string]$existingRule.Direction -ne 'Inbound' -or [string]$existingRule.Action -ne 'Allow') {
        throw 'Existing task-owned firewall rule differs; it was not overwritten.'
    }
}
# SYSTEM must execute only an administrator-controlled copy, never a user-writable checkout.
$dataDir = Join-Path $env:ProgramData 'AgentInfrastructure'
$destination = Join-Path $dataDir 'setup-meshnet-phone.ps1'
if ((Test-Path $dataDir) -and ((Get-Item $dataDir -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Refusing a reparse point for the startup directory.'
}
if ((Test-Path $destination) -and ((Get-Item $destination -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Refusing a reparse point for the startup script.'
}
$source = [IO.File]::ReadAllText($PSCommandPath)
if ((Test-Path $destination) -and [IO.File]::ReadAllText($destination) -ne $source) {
    throw 'Existing startup script differs; inspect it before replacing it.'
}
$powerShell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$forwardArgs = "-NoProfile -NonInteractive -WindowStyle Hidden -File `"$destination`" -Mode Refresh -MeshnetAddress $MeshnetAddress -Port $Port -Apply"
$wslArgs = "--distribution $Distro --exec /usr/bin/sleep infinity"
$wslExecutable = Join-Path $env:SystemRoot 'System32\wsl.exe'
foreach ($candidate in @(
    @{Name=$forwardTask; Execute=$powerShell; Arguments=$forwardArgs},
    @{Name=$wslTask; Execute=$wslExecutable; Arguments=$wslArgs}
)) {
    $task = Get-ScheduledTask -TaskName $candidate.Name -ErrorAction SilentlyContinue
    if ($task -and ($task.Actions.Count -ne 1 -or $task.Actions[0].Execute -ne $candidate.Execute -or
        $task.Actions[0].Arguments -ne $candidate.Arguments)) {
        throw "Existing startup task differs: $($candidate.Name)"
    }
}

if (-not (Test-Path $dataDir)) { New-Item -ItemType Directory -Path $dataDir | Out-Null }
$acl = [Security.AccessControl.DirectorySecurity]::new()
$acl.SetAccessRuleProtection($true, $false)
$administrators = [Security.Principal.SecurityIdentifier]::new('S-1-5-32-544')
$system = [Security.Principal.SecurityIdentifier]::new('S-1-5-18')
$acl.SetOwner($administrators)
foreach ($sid in @($administrators, $system)) {
    $rule = [Security.AccessControl.FileSystemAccessRule]::new(
        $sid, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
    $acl.AddAccessRule($rule)
}
Set-Acl -Path $dataDir -AclObject $acl
if (-not (Test-Path $destination)) { [IO.File]::WriteAllText($destination, $source) }
# Protect the executable file too if a prior installation left inherited ACLs.
$fileAcl = [Security.AccessControl.FileSecurity]::new()
$fileAcl.SetAccessRuleProtection($true, $false)
$fileAcl.SetOwner($administrators)
foreach ($sid in @($administrators, $system)) {
    $fileAcl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($sid, 'FullControl', 'Allow'))
}
Set-Acl -Path $destination -AclObject $fileAcl
if (-not $existingRule) {
    New-NetFirewallRule -Name $ruleName -DisplayName 'OpenCode sandbox phone access (agent-infrastructure)' -Direction Inbound -Action Allow -Protocol TCP -LocalPort $Port -LocalAddress $MeshnetAddress -RemoteAddress $PhoneAddress -Profile Any | Out-Null
}
$bootTrigger = New-ScheduledTaskTrigger -AtStartup
$bootSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
if (-not (Get-ScheduledTask -TaskName $forwardTask -ErrorAction SilentlyContinue)) {
    $action = New-ScheduledTaskAction -Execute $powerShell -Argument $forwardArgs
    $taskPrincipal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
    Register-ScheduledTask -TaskName $forwardTask -Action $action -Trigger $bootTrigger -Settings $bootSettings -Principal $taskPrincipal | Out-Null
}
# WSL distributions belong to the Windows user. SYSTEM cannot start this user's distro.
if (-not (Get-ScheduledTask -TaskName $wslTask -ErrorAction SilentlyContinue)) {
    $action = New-ScheduledTaskAction -Execute $wslExecutable -Argument $wslArgs
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $identity.Name
    $taskPrincipal = New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $wslTask -Action $action -Trigger $trigger -Settings $settings -Principal $taskPrincipal | Out-Null
}
Start-ScheduledTask -TaskName $wslTask
Refresh-Route
Write-Output "Phone URL: http://${MeshnetAddress}:${Port}/"
Write-Output 'Complete OpenCode pairing in the browser. App sessions and credentials are not copied.'
