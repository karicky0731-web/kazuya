# Python Starter

A small Python 3.14 project ready to open in VS Code or another editor. This workspace has a local Python runtime and a project virtual environment under `.python/` and `.venv/`; both are excluded from Git.

## Requirements

- Python 3.14 for a fresh setup
- Git (to clone and sync the GitHub repository)

## Create the virtual environment

The current workspace already has `.venv` prepared. On a new machine, install Python 3.14 from [python.org](https://www.python.org/downloads/windows/) and run in PowerShell from this folder:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

If PowerShell blocks activation, run the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe main.py
```

## Run

```powershell
python main.py
```

## GitHub

This project is hosted at [github.com/karicky0731-web/kazuya](https://github.com/karicky0731-web/kazuya). Clone it with:

```powershell
git clone https://github.com/karicky0731-web/kazuya.git
cd kazuya
```
