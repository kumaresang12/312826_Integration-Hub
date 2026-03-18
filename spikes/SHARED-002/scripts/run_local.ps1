Write-Host "Starting Local Dev Stack..."

Set-Location -Path (Split-Path $MyInvocation.MyCommand.Path -Parent)
Set-Location -Path ".."

# Build and start all services
& docker compose up -d --build

Write-Host "Stack started. Use 'docker compose ps' to check status."
