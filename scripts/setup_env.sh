#!/bin/bash

# Exit on error
set -e

# Project root directory
PROJECT_ROOT=$(pwd)
VENV_DIR="$PROJECT_ROOT/.venv"

echo "=== Initializing Excel-HTML Hybrid Docs Environment ==="

# 1. Check Python version
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is not installed."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "Detected Python version: $PYTHON_VERSION"

# 2. Create virtual environment if it doesn't exist
if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment in $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
else
    echo "Virtual environment already exists."
fi

# 3. Upgrade pip
echo "Upgrading pip..."
"$VENV_DIR/bin/pip" install --upgrade pip

# 4. Install dependencies
echo "Installing dependencies from pyproject.toml..."
"$VENV_DIR/bin/pip" install -e ".[dev,extras]"

# 5. Playwright setup (if needed for extras)
if "$VENV_DIR/bin/pip" show playwright &> /dev/null; then
    echo "Installing Playwright browsers..."
    "$VENV_DIR/bin/playwright" install chromium
fi

echo "======================================================="
echo "Setup complete!"
echo "To activate the environment, run:"
echo "source .venv/bin/activate"
echo "======================================================="
