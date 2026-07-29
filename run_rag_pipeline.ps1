# RAG Pipeline Execution Script
# ==============================
# This script runs the complete RAG pipeline demonstration
# with example anomaly queries.
#
# Usage: .\run_rag_pipeline.ps1

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "Phase 4: RAG Pipeline for Anomaly Root Cause Analysis" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host ""

# Check if .env exists
if (-Not (Test-Path ".env")) {
    Write-Host "ERROR: .env file not found" -ForegroundColor Red
    Write-Host "Please create .env file with:" -ForegroundColor Yellow
    Write-Host "  PERPLEXITY_API_KEY=pplx-your-key-here" -ForegroundColor Yellow
    exit 1
}

Write-Host "Step 1: Verifying RAG Pipeline Components..." -ForegroundColor Green
Write-Host ""

# Run verification script
python rag/verify_rag_ready.py

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "ERROR: RAG pipeline verification failed" -ForegroundColor Red
    Write-Host "Please fix the issues and try again" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "Step 2: Running RAG Pipeline with Example Queries..." -ForegroundColor Green
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host ""

# Run main pipeline
python rag/rag_pipeline.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "======================================================================" -ForegroundColor Green
    Write-Host "SUCCESS: RAG Pipeline Demonstration Complete!" -ForegroundColor Green
    Write-Host "======================================================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Results saved to:" -ForegroundColor Cyan
    Write-Host "  - rag/results/query1_resource_exhaustion.json" -ForegroundColor Gray
    Write-Host "  - rag/results/query2_memory_leak.json" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Review generated RCA results in rag/results/" -ForegroundColor Gray
    Write-Host "  2. Read rag/README_RAG_USAGE.md for usage guide" -ForegroundColor Gray
    Write-Host "  3. Integrate with real-time anomaly detection (Phase 5)" -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "ERROR: RAG pipeline execution failed" -ForegroundColor Red
    Write-Host "Check the error messages above for details" -ForegroundColor Yellow
    exit 1
}
