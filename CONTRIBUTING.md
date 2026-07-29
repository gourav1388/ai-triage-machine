# Contributing

Thank you for contributing to Generative AI for Performance Engineering using Grafana.

This document explains how to set up a development environment, run the stack locally, and make changes.

## Development setup (recommended: conda + WSL2 on Windows)

Prerequisites
- Git
- Docker & Docker Compose (use Docker Desktop with WSL2 integration on Windows)
- Conda (Miniconda/Anaconda) or Python 3.10+ with pip
- (Optional) WSL2 for smoother handling of container volumes and permissions

Conda-based setup
```bash
# from repo root
conda env create -f environment.yml
conda activate ga-pe
# install any remaining pip packages (if not installed by environment.yml)
pip install -r src/api/requirements.txt
```

Virtualenv-based setup (Windows PowerShell)
```powershell
cd src/api
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run Docker stack
```powershell
cd docker
docker compose up -d
```

### Permission note for Loki volumes on Windows
If you see WAL permission errors (Loki unable to write to `/wal`), use WSL2 to run a chown on the named volumes, for example:
```bash
# run this in WSL2 (Ubuntu) shell
docker run --rm -v docker_loki-wal:/wal -v docker_loki-data:/loki --entrypoint sh grafana/loki:2.9.1 \
  -c "chown -R 10001:10001 /wal /loki"
```
After that, restart the Loki container:
```powershell
cd docker
docker compose up -d --force-recreate loki
```

## Running the API locally
```powershell
cd src/api
# activate venv or conda environment
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

## Tests & formatting
- Use `pytest` for tests (add tests under `tests/`)
- Use `black` for Python formatting and `prettier` for frontend files

## Contributing code
- Fork the repo and open a PR with a clear description.
- For larger features, open an issue first to discuss the design.

## License
Please follow the project's license (if any). If none is present, ask the maintainers.
