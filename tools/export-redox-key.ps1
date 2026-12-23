# Saves the Bluetooth pairing key that Windows holds for the Redox keyboard, so
# Fedora on the same computer can use the same pairing.
#
# Run in PowerShell opened with "Run as administrator":
#   powershell -ExecutionPolicy Bypass -File .\export-redox-key.ps1
#
# It only reads the registry. Windows lets only the SYSTEM account see these
# keys, so the read runs as a temporary scheduled task that is removed again.
# The output file is a secret: delete it once Fedora has imported it.

param(
    [string]$Name = 'Redox',
    [string]$Out = "$env:SystemDrive\redox-key.txt"
)
$ErrorActionPreference = 'Stop'

$me = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host 'Please run this from PowerShell opened with "Run as administrator".'
    exit 1
}

# Find the keyboard's Bluetooth address by its name.
$le = @(Get-PnpDevice | Where-Object { $_.InstanceId -match '^BTHLE\\DEV_[0-9A-F]{12}' })
$macs = @($le | Where-Object { $_.FriendlyName -eq $Name } |
    ForEach-Object { [regex]::Match($_.InstanceId, 'DEV_([0-9A-F]{12})').Groups[1].Value.ToLower() } |
    Select-Object -Unique)
if ($macs.Count -eq 0) {
    Write-Host "No paired Bluetooth LE device is called '$Name'. Windows knows these:"
    $le | ForEach-Object { Write-Host "  $($_.FriendlyName)" }
    Write-Host 'Pair the keyboard first, or pass its name with -Name "..."'
    exit 1
}

# Create the file first, readable only by administrators and SYSTEM.
$Out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Out)
if (Test-Path -LiteralPath $Out) {
    Write-Host "$Out already exists. Delete it or choose another path with -Out."
    exit 1
}
New-Item -ItemType File -Path $Out | Out-Null
# This fails harmlessly on FAT/exFAT USB sticks, which have no permissions.
& icacls.exe $Out /inheritance:r /grant '*S-1-5-32-544:F' '*S-1-5-18:F' 2>&1 | Out-Null

$worker = @'
$ErrorActionPreference = 'Stop'
$out = '__OUT__'
$macs = '__MACS__'.Split(',')
$lines = @()
try {
    $base = 'HKLM:\SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters\Keys'
    foreach ($adapter in Get-ChildItem -LiteralPath $base) {
        foreach ($dev in Get-ChildItem -LiteralPath $adapter.PSPath) {
            if ($macs -notcontains $dev.PSChildName) { continue }
            $ltk = $dev.GetValue('LTK')
            if ($null -eq $ltk) { continue }
            $lines += '[{0}/{1}]' -f $adapter.PSChildName, $dev.PSChildName
            $lines += 'ltk=' + ([BitConverter]::ToString([byte[]]$ltk) -replace '-', '')
            $lines += 'keylength={0}' -f [int64]$dev.GetValue('KeyLength')
            $lines += 'ediv={0}' -f [int64]$dev.GetValue('EDIV')
            $lines += 'rand={0}' -f [int64]$dev.GetValue('ERand')
        }
    }
} catch {
    $lines = @('error=' + ($_.Exception.Message -replace '\s+', ' '))
}
$lines += '# end'
[IO.File]::WriteAllLines($out, [string[]]$lines, [Text.Encoding]::ASCII)
'@
$worker = $worker.Replace('__OUT__', $Out.Replace("'", "''")).Replace('__MACS__', ($macs -join ','))
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($worker))

$task = 'RedoxKeyExport'
$text = @()
try {
    Register-ScheduledTask -TaskName $task -Force `
        -Action (New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -NonInteractive -EncodedCommand $encoded") `
        -Principal (New-ScheduledTaskPrincipal -UserId 'S-1-5-18' -LogonType ServiceAccount -RunLevel Highest) `
        -Settings (New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries) | Out-Null
    Start-ScheduledTask -TaskName $task
    for ($i = 0; $i -lt 60 -and $text -notcontains '# end'; $i++) {
        Start-Sleep -Milliseconds 500
        try { $text = @(Get-Content -LiteralPath $Out) } catch { $text = @() }
    }
} finally {
    Unregister-ScheduledTask -TaskName $task -Confirm:$false -ErrorAction SilentlyContinue
}

$found = @($text | Where-Object { $_ -like '`[*' })
if ($found.Count -eq 0) {
    Write-Host 'No key was exported.'
    $text | Where-Object { $_ -like 'error=*' } | ForEach-Object { Write-Host "  $_" }
    if ($text -notcontains '# end') { Write-Host '  The SYSTEM task did not finish within 30 seconds.' }
    Remove-Item -LiteralPath $Out -Force
    exit 1
}
Write-Host "Saved $($found.Count) key(s) for '$Name' to $Out"
Write-Host 'Keep this file private, and delete it after importing it in Fedora.'
