# run_and_test.ps1
$ErrorActionPreference = "Stop"

Write-Host "Starting docker-compose..."
docker-compose up -d --build

# wait for mongo to be accept connections (simple loop)
Write-Host "Waiting for Mongo to be ready..."
$max = 30
$count = 0
while ($count -lt $max) {
    try {
        docker exec dev_mongo mongosh --eval "db.adminCommand('ping')" > $null 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Mongo ready."
            break
        }
    } catch {}
    Start-Sleep -Seconds 1
    $count++
}
if ($count -ge $max) {
    Write-Host "Mongo did not start within timeout." -ForegroundColor Red
    exit 1
}

Write-Host "Running full_flow.py (host Python) ..."
python .\full_flow.py

Write-Host "Done. To stop the stack run: docker-compose down"
