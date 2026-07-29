# Phase 4: Install Packages in Correct Order
# Run this in your ALREADY ACTIVATED genai-phase4-clean environment
# Usage: .\install_phase4_packages.ps1

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Phase 4: Installing RAG Pipeline Dependencies" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Verify we're in a conda environment
$condaEnv = $env:CONDA_DEFAULT_ENV
if (-not $condaEnv) {
    Write-Host "ERROR: No conda environment activated!" -ForegroundColor Red
    Write-Host "Please run: conda activate genai-phase4-clean" -ForegroundColor Yellow
    exit 1
}

Write-Host "Current environment: $condaEnv" -ForegroundColor Green
Write-Host ""

# Set environment variable to ignore user site-packages
Write-Host "[0/6] Setting PYTHONNOUSERSITE=1 to avoid conflicts..." -ForegroundColor Yellow
$env:PYTHONNOUSERSITE = "1"
Write-Host "Done." -ForegroundColor Green
Write-Host ""

# Step 1: Install PyTorch
Write-Host "[1/6] Installing PyTorch (CPU version, ~200MB)..." -ForegroundColor Yellow
Write-Host "This may take 2-3 minutes..." -ForegroundColor Gray
pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to install PyTorch" -ForegroundColor Red
    exit 1
}
Write-Host "Done." -ForegroundColor Green
Write-Host ""

# Step 2: Install Transformers
Write-Host "[2/6] Installing Transformers..." -ForegroundColor Yellow
pip install --no-cache-dir "transformers>=4.30.0"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to install Transformers" -ForegroundColor Red
    exit 1
}
Write-Host "Done." -ForegroundColor Green
Write-Host ""

# Step 3: Install Sentence-Transformers
Write-Host "[3/6] Installing Sentence-Transformers..." -ForegroundColor Yellow
pip install --no-cache-dir "sentence-transformers>=2.3.0"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to install Sentence-Transformers" -ForegroundColor Red
    exit 1
}
Write-Host "Done." -ForegroundColor Green
Write-Host ""

# Step 4: Install ChromaDB
Write-Host "[4/6] Installing ChromaDB..." -ForegroundColor Yellow
pip install --no-cache-dir chromadb==0.4.18
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to install ChromaDB" -ForegroundColor Red
    exit 1
}
Write-Host "Done." -ForegroundColor Green
Write-Host ""

# Step 5: Install OpenAI and dotenv
Write-Host "[5/6] Installing OpenAI client and python-dotenv..." -ForegroundColor Yellow
pip install --no-cache-dir openai==1.3.0 python-dotenv==1.0.0
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to install OpenAI/dotenv" -ForegroundColor Red
    exit 1
}
Write-Host "Done." -ForegroundColor Green
Write-Host ""

# Step 6: Install supporting libraries
Write-Host "[6/6] Installing supporting libraries (numpy, pandas, etc.)..." -ForegroundColor Yellow
pip install --no-cache-dir numpy pandas requests tqdm pyyaml
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to install supporting libraries" -ForegroundColor Red
    exit 1
}
Write-Host "Done." -ForegroundColor Green
Write-Host ""

# Verification
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Installation Complete!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Verifying installed packages:" -ForegroundColor Yellow
Write-Host ""

$packages = @("chromadb", "sentence-transformers", "openai", "torch", "transformers", "python-dotenv")
foreach ($pkg in $packages) {
    $installed = pip list | Select-String -Pattern "^$pkg\s"
    if ($installed) {
        Write-Host "  $installed" -ForegroundColor Green
    } else {
        Write-Host "  $pkg - NOT FOUND" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Run the test suite:" -ForegroundColor White
Write-Host "   python tests/test_chromadb.py" -ForegroundColor Gray
Write-Host "   python tests/test_embeddings.py" -ForegroundColor Gray
Write-Host "   python tests/test_perplexity_api.py" -ForegroundColor Gray
Write-Host "   python tests/test_rag_pipeline.py" -ForegroundColor Gray
Write-Host ""
Write-Host "2. If you open a new terminal, remember to:" -ForegroundColor White
Write-Host "   conda activate genai-phase4-clean" -ForegroundColor Gray
Write-Host '   $env:PYTHONNOUSERSITE = "1"' -ForegroundColor Gray
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
