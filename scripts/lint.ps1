$ErrorActionPreference = "Stop"

python -m ruff check backend tests
python -m black --check backend tests
python -m mypy

