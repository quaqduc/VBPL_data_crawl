# crawl_pdf

A small Selenium-based tool to open a law document page, click at a precise viewport position, and download the resulting file into a per-document folder.

## Features
- Auto-manages ChromeDriver (prefers Selenium Manager; optional webdriver-manager fallback)
- Click at viewport center with Y offset, or by ratios
- Visual cursor overlay for debugging
- Downloads saved to `downloads/{DOC_ID}`

## Requirements
- Python 3.8+
- Google Chrome installed

## Setup
```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r crawl_pdf/requirements.txt
```

## Quick start
```bash
python -m crawl_pdf --doc-id 74268 --offset-y 65 --out-dir downloads --visual
```

Common flags:
- `--doc-id`: document id for `https://phapluat.gov.vn/vbpl/{doc_id}?tab=6`
- `--offset-y`: Y offset from viewport center (default 80)
- `--visual`: show a temporary circle at click position
- `--headless`: run Chrome headless
- `--use-wdm`: force webdriver-manager instead of Selenium Manager
- `--base-url`: override target base url template (optional)

## Notes
- On Windows, if an old `chromedriver.exe` exists in PATH, the tool filters it from PATH for the current process so Selenium Manager can fetch the correct version.
