# Installs a prepared update after the app exits, then starts the app again.
# Started by updates.py from a copy outside the folders it replaces.
param(
    [Parameter(Mandatory = $true)][ValidateSet('git', 'setup', 'swap')][string]$Mode,
    [Parameter(Mandatory = $true)][int]$ProcessId,
    [Parameter(Mandatory = $true)][string]$App,
    [Parameter(Mandatory = $true)][string]$Package,
    [Parameter(Mandatory = $true)][string]$Exe,
    [Parameter(Mandatory = $true)][string]$Log,
    [string]$Script,
    [int]$Attempts = 15
)
$ErrorActionPreference = 'Stop'

function Write-Log([string]$Text) {
    "$(Get-Date -Format s) $Text" | Out-File -LiteralPath $Log -Append -Encoding utf8
}

function Move-Entry([string]$From, [string]$To) {
    # A rename on one volume: it either happens completely or not at all.
    if ([IO.Directory]::Exists($From)) { [IO.Directory]::Move($From, $To) } else { [IO.File]::Move($From, $To) }
}

function Test-Entry([string]$Path) { [IO.Directory]::Exists($Path) -or [IO.File]::Exists($Path) }

function Switch-Folders {
    $backup = Join-Path $App '_backup'
    if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Recurse -Force }
    New-Item -ItemType Directory -Path (Join-Path $backup '_internal') -Force | Out-Null
    $names = @(Get-ChildItem -LiteralPath $Package -Force | Where-Object { $_.Name -ne '_internal' } | ForEach-Object { $_.Name })
    # Saved settings and sessions live in _internal\data; never move them.
    $names += @(Get-ChildItem -LiteralPath (Join-Path $Package '_internal') -Force |
        Where-Object { $_.Name -notin 'data', 'work' } | ForEach-Object { "_internal\$($_.Name)" })
    $moved = New-Object System.Collections.ArrayList
    try {
        foreach ($name in $names) {
            $live = Join-Path $App $name
            $old = Join-Path $backup $name
            $new = Join-Path $Package $name
            if (Test-Entry $live) {
                Move-Entry $live $old
                [void]$moved.Add(@($old, $live))
            }
            Move-Entry $new $live
            [void]$moved.Add(@($live, $new))
        }
    } catch {
        $reason = $_
        for ($i = $moved.Count - 1; $i -ge 0; $i--) { Move-Entry $moved[$i][0] $moved[$i][1] }
        throw $reason
    }
}

try {
    $running = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if ($running -and -not $running.WaitForExit(60000)) {
        Write-Log 'Update cancelled: the app did not exit.'
        exit 1
    }
    if ($Mode -eq 'git') {
        # Native stderr must not become a terminating error in Windows PowerShell 5.1.
        $ErrorActionPreference = 'Continue'
        & git -C $App merge --ff-only $Package | Out-Null
        $ErrorActionPreference = 'Stop'
        if ($LASTEXITCODE -ne 0) { throw "git merge failed with exit code $LASTEXITCODE." }
    } elseif ($Mode -eq 'setup') {
        $setup = Start-Process -FilePath $Package -Wait -PassThru -ArgumentList @(
            '/SILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CLOSEAPPLICATIONS', "/DIR=`"$App`"", "/LOG=`"$Log.setup.txt`"")
        if ($setup.ExitCode -ne 0) { throw "Setup failed with exit code $($setup.ExitCode)." }
    } else {
        for ($try = 1; ; $try++) {
            try { Switch-Folders; break } catch {
                # A virus scan or a closing child process can hold a file for a moment.
                if ($try -ge $Attempts) { throw }
                Start-Sleep -Seconds 2
            }
        }
    }
    Write-Log "Update installed ($Mode)."
} catch {
    Write-Log "Update failed ($Mode): $_"
}
$start = @{ FilePath = $Exe; WorkingDirectory = $App }
if ($Script) { $start.ArgumentList = "`"$Script`"" }
Start-Process @start
