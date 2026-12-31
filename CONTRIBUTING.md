# Contributing to VeilBox

Thank you for helping strengthen personal privacy tooling!

## Development Setup

### Prerequisites
- Python **3.11 – 3.14**
- Node.js **20+** & npm

### Local Setup

```bash
# 1. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

# 2. Install Python runtime + dev dependencies
pip install -r requirements.txt

# 3. Download the Camoucat C++ privacy browser binary & GeoIP database
camoucat fetch

# 4. Install frontend dependencies & build static UI
cd frontend
npm install
npm run build
cd ..
```

### Running in Development

```bash
# Run backend + served UI
python run.py

# Or run frontend dev server with hot reload (proxies /api to 127.0.0.1:18420)
cd frontend && npm run dev
```

### Running Tests

```bash
pytest -v
```

### Building Standalone Windows Desktop App (`VeilBox.exe`)

```powershell
pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

## Pull Request Guidelines

1. Keep changes focused and add or update unit tests (`tests/`) for any proxy bridge, hardening, auditor, or smart-env changes.
2. Never commit local user data (`data/`, `VeilBoxData/`), proxy credentials, or build outputs (`dist/`, `build/`).
3. Ensure `pytest -v` and `cd frontend && npm run build` pass cleanly before opening a PR.
4. Keep privacy guarantees transparent — avoid hidden telemetry, hidden external requests, or silent fallbacks to direct connections.
