param([Parameter(Mandatory=$true)][string]$Key,
      [Parameter(Mandatory=$true)][ValidateSet('NOT_STARTED','IN_PROGRESS','PASSED','PARTIAL','BLOCKED','FAILED')][string]$Status,
      [Parameter(Mandatory=$true)][string]$Evidence)
$path = Join-Path $PSScriptRoot '../PROGRESS.md'
$spelling = [regex]::Escape($Key)
$lines = Get-Content -LiteralPath $path -Encoding UTF8
$updated = foreach ($line in $lines) {
  if ($line -match "^\| ($spelling [^|]+) \| [A-Z_]+ \|") { "| $($Matches[1]) | $Status | $Evidence |" } else { $line }
}
[IO.File]::WriteAllLines($path, [string[]]$updated, [Text.UTF8Encoding]::new($false))
