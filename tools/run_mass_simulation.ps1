param(
    [int]$Count = 10,
    [int]$Start = 0,
    [int]$Waves = 40,
    [string]$Godot = "D:\godot\Godot_v4.8-stable_win64_console.exe",
    [string]$OutputDirectory = "artifacts\mass_simulation"
    ,[string]$Difficulty = "normal"
    ,[int]$Checkpoint = 0
    ,[switch]$CheckpointAssist
)

$ErrorActionPreference = "Continue"
$projectRoot = Split-Path -Parent $PSScriptRoot
$outputPath = Join-Path $projectRoot $OutputDirectory
New-Item -ItemType Directory -Force -Path $outputPath | Out-Null

# Все режимы используют один и тот же CampaignResearch. Режимы spell/bet/reward
# передаются как аргумент для новых версий тестового раннера. Старые версии
# игнорируют неизвестный аргумент и остаются пригодными для контрольного прогона.
$routes = @("casual", "single", "crowd", "poison", "control", "recipes", "mixed")
$modes = @("control", "spell", "bet_smith", "bet_thunder", "bet_choice")
$rows = [System.Collections.Generic.List[object]]::new()

foreach ($mode in $modes) {
    foreach ($route in $routes) {
        $rawPath = Join-Path $outputPath ("{0}_{1}.log" -f $mode, $route)
        $arguments = @(
            "--headless", "--fixed-fps", "60", "--path", $projectRoot,
            "res://tests/godot/CampaignResearch.tscn", "--",
            "--test", "--count=$Count", "--start=$Start", "--waves=$Waves",
            "--route=$route", "--speed=5", "--mechanics=$mode"
            "--difficulty=$Difficulty"
        )
        if ($Checkpoint -gt 0) { $arguments += "--checkpoint=$Checkpoint" }
        if ($CheckpointAssist) { $arguments += "--checkpoint-assist" }
        & $Godot @arguments 2>&1 | Tee-Object -FilePath $rawPath | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw "CampaignResearch failed for mode=$mode route=$route, exit=$LASTEXITCODE. See $rawPath"
        }

        foreach ($line in Get-Content -LiteralPath $rawPath) {
            if (-not $line.StartsWith("CAMPAIGN ")) { continue }
            $payload = $line.Substring(9) | ConvertFrom-Json
            $routeName = [string]$payload[0]
            $runId = [int]$payload[1]
            foreach ($wave in $payload[2]) {
                $rows.Add([pscustomobject]@{
                    mode = $mode
                    route = $routeName
                    run = $runId
                    wave = [int]$wave[0]
                    tavern_hp = [int]$wave[1]
                    leaks = [int]$wave[2]
                    bosses = [int]$wave[3]
                    spawned = [int]$wave[4]
                    towers = [int]$wave[5]
                    weather = [string]$wave[6]
                    budget = [int]$wave[7]
                })
            }
        }
    }
}

$csvPath = Join-Path $outputPath "waves.csv"
$rows | Export-Csv -NoTypeInformation -Encoding UTF8 -Path $csvPath

$summary = $rows | Group-Object mode, route | ForEach-Object {
    $groupRows = $_.Group
    [pscustomobject]@{
        mode = $groupRows[0].mode
        route = $groupRows[0].route
        runs = ($groupRows.run | Select-Object -Unique).Count
        reached_10 = ($groupRows | Where-Object wave -ge 10 | Select-Object -ExpandProperty run -Unique).Count
        reached_20 = ($groupRows | Where-Object wave -ge 20 | Select-Object -ExpandProperty run -Unique).Count
        reached_30 = ($groupRows | Where-Object wave -ge 30 | Select-Object -ExpandProperty run -Unique).Count
        reached_40 = ($groupRows | Where-Object wave -ge 40 | Select-Object -ExpandProperty run -Unique).Count
        mean_hp_last = [math]::Round((($groupRows | Group-Object run | ForEach-Object { $_.Group | Sort-Object wave | Select-Object -Last 1 | Select-Object -ExpandProperty tavern_hp } | Measure-Object -Average).Average), 2)
        mean_leaks = [math]::Round((($groupRows | Measure-Object leaks -Average).Average), 2)
    }
}
$summaryPath = Join-Path $outputPath "summary.csv"
$summary | Export-Csv -NoTypeInformation -Encoding UTF8 -Path $summaryPath
$summary | Format-Table -AutoSize
Write-Host "Saved $csvPath"
Write-Host "Saved $summaryPath"
