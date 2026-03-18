# Helper script to register Temporal tenant namespaces
# This can be run after Temporal is deployed to register namespaces

param(
    [string]$TemporalNamespace = "temporal",
    [string[]]$TenantNamespaces = @("tenant-acme", "tenant-contoso", "tenant-default"),
    [string]$Retention = "7d"
)

$ErrorActionPreference = "Stop"

Write-Host "Registering Temporal tenant namespaces..." -ForegroundColor Cyan
Write-Host ""

foreach ($ns in $TenantNamespaces) {
    Write-Host "Registering namespace: $ns" -ForegroundColor Yellow
    
    # Check if namespace already exists
    $exists = kubectl exec -n $TemporalNamespace deployment/temporal-admin-tools -- `
        tctl namespace describe $ns 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ⚠ Namespace $ns already exists" -ForegroundColor Yellow
    } else {
        # Register namespace
        kubectl exec -n $TemporalNamespace deployment/temporal-admin-tools -- `
            tctl namespace register $ns --retention $Retention
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  ✓ Registered $ns" -ForegroundColor Green
        } else {
            Write-Host "  ✗ Failed to register $ns" -ForegroundColor Red
        }
    }
}

Write-Host ""
Write-Host "Listing all namespaces:" -ForegroundColor Cyan
kubectl exec -n $TemporalNamespace deployment/temporal-admin-tools -- `
    tctl namespace list








