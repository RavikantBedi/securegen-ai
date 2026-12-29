param([ValidateSet("baseline","optimized")][string]$Name="baseline")
$ErrorActionPreference="Stop"
New-Item -ItemType Directory -Force tmp | Out-Null
$run=[guid]::NewGuid().ToString("N")
$dir="tmp/waves/$run"
New-Item -ItemType Directory -Force $dir | Out-Null
Write-Output "Run artifacts in $dir"
$stats="$dir/$Name-queue.csv"
"utc,queued,processing,completed,failed" | Set-Content $stats
$job=Start-Job -ArgumentList "$PWD",$Name,$run -ScriptBlock {
 param($root,$label,$run)
 Set-Location $root
 docker run --rm --network securegen_private --cpus 2 --memory 512m -e "WAVE=$run" -v "${root}/tests:/tests:ro" grafana/k6:1.3.0 run --quiet /tests/load.js 1> "tmp/waves/$run/$label.json" 2> "tmp/waves/$run/$label.log"
 $LASTEXITCODE
}
while ($job.State -eq 'Running') {
 $sample=docker compose exec -T db psql -U postgres -d securegen -Atc "select concat_ws(',',now(),count(*) filter(where status='queued'),count(*) filter(where status='processing'),count(*) filter(where status='succeeded'),count(*) filter(where status='failed')) from jobs where title like 'Fictional wave $run %'"
 $sample | Add-Content $stats
 Start-Sleep 4
}
$code=Receive-Job $job
if ($code -ne 0) {throw "k6 failed $code. Inspect $dir/$Name.log"}
Get-Content "$dir/$Name.json" | ConvertFrom-Json | Select-Object -ExpandProperty metrics | Select-Object accepted,settled,submission_ms,completion_ms | ConvertTo-Json -Depth 5
