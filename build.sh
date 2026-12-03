
#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")"

echo "================================================"
echo "MTD Lesson Report Generator - Build Utility"
echo "================================================"

echo "Operating system: $(uname -s)"
echo "Architecture: $(uname -m)"

# Create virtual environment

if [ ! -f ".venv/bin/python" ]; then

    echo "Creating virtual environment..."

    python3 -m venv .venv

fi

# Activate environment

source .venv/bin/activate

# Update installation tools

echo "Updating installation tools..."

python -m pip install --upgrade pip setuptools wheel

# Install dependencies

echo "Installing project dependencies..."

EXTRAS="dev"

for argument in "$@"; do

    if [ "$argument" = "--diarization" ]; then

        EXTRAS="dev,diarization"

    fi

done

python -m pip install -e ".[${EXTRAS}]"

# Compile application

echo "Compiling application..."

python build.py "$@"

echo ""
echo "================================================"
echo "BUILD COMPLETED SUCCESSFULLY"
echo "================================================"

# Open output directory

if [ "$(uname -s)" = "Darwin" ]; then

    open dist

elif command -v xdg-open >/dev/null 2>&1; then

    xdg-open dist

fi
