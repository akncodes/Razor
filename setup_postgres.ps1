####################################################################
# ReviveAI — PostgreSQL Setup Script
# Run this ONE TIME as Administrator to set the DB password and
# create the reviveai database.
#
# HOW TO RUN:
#   1. Right-click PowerShell → "Run as Administrator"
#   2. cd "C:\Users\imabh\OneDrive\Documents\Razor"
#   3. .\setup_postgres.ps1
####################################################################

$pgBin   = "C:\Program Files\PostgreSQL\16\bin"
$pgData  = "C:\Program Files\PostgreSQL\16\data"
$hbaPath = "$pgData\pg_hba.conf"
$env:PATH = "$pgBin;$env:PATH"

Write-Host "`n🔧 ReviveAI PostgreSQL Setup" -ForegroundColor Cyan
Write-Host "==============================" -ForegroundColor DarkGray

# ── Step 1: Switch pg_hba.conf to trust ──────────────────────────────────────
Write-Host "`n[1] Switching pg_hba.conf to trust mode..." -ForegroundColor Yellow
Copy-Item $hbaPath "$hbaPath.reviveai_backup" -Force

$content = Get-Content $hbaPath -Raw
$content = $content -replace 'scram-sha-256', 'trust'
$content = $content -replace '(?m)^(host\s+\S+\s+\S+\s+\S+\s+)md5', '$1trust'
Set-Content $hbaPath $content -Encoding UTF8
Write-Host "   ✅ pg_hba.conf updated"

# ── Step 2: Restart PostgreSQL ────────────────────────────────────────────────
Write-Host "`n[2] Restarting PostgreSQL service..." -ForegroundColor Yellow
Restart-Service postgresql-x64-16
Start-Sleep 4
Write-Host "   ✅ PostgreSQL restarted"

# ── Step 3: Set password ──────────────────────────────────────────────────────
Write-Host "`n[3] Setting postgres password to 'password'..." -ForegroundColor Yellow
$env:PGPASSWORD = ""
$r = "ALTER USER postgres WITH PASSWORD 'password';" | & "$pgBin\psql.exe" -U postgres 2>&1
Write-Host "   Result: $r"

# ── Step 4: Create reviveai database ─────────────────────────────────────────
Write-Host "`n[4] Creating 'reviveai' database..." -ForegroundColor Yellow
$exists = & "$pgBin\psql.exe" -U postgres -tc "SELECT 1 FROM pg_database WHERE datname='reviveai'" 2>&1
if ($exists -match "1") {
    Write-Host "   ✅ Database 'reviveai' already exists"
} else {
    $r2 = & "$pgBin\psql.exe" -U postgres -c "CREATE DATABASE reviveai;" 2>&1
    Write-Host "   Result: $r2"
}

# ── Step 5: Restore pg_hba.conf ──────────────────────────────────────────────
Write-Host "`n[5] Restoring pg_hba.conf (scram-sha-256)..." -ForegroundColor Yellow
Copy-Item "$hbaPath.reviveai_backup" $hbaPath -Force
Restart-Service postgresql-x64-16
Start-Sleep 4
Write-Host "   ✅ pg_hba.conf restored"

# ── Step 6: Verify connection ─────────────────────────────────────────────────
Write-Host "`n[6] Verifying final connection..." -ForegroundColor Yellow
$env:PGPASSWORD = "password"
$test = & "$pgBin\psql.exe" -U postgres -d reviveai -c "SELECT 'ReviveAI DB connected OK';" 2>&1
if ($test -match "ReviveAI DB connected OK") {
    Write-Host "   ✅ SUCCESS — PostgreSQL is ready!" -ForegroundColor Green
    Write-Host "`n   Connection: postgresql://postgres:password@localhost:5432/reviveai" -ForegroundColor Cyan
} else {
    Write-Host "   ❌ Still failing: $test" -ForegroundColor Red
    Write-Host "   Check Windows Event Log for PostgreSQL errors." -ForegroundColor Yellow
}

Write-Host "`nNow start Redis and the backend:" -ForegroundColor Cyan
Write-Host '  redis-server --service-start'
Write-Host '  cd backend'
Write-Host '  .\.venv\Scripts\uvicorn.exe app.main:app --reload'
