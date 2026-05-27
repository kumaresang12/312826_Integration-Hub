#!/bin/bash
cd "$(dirname "$0")"
source venv_itsm/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8082 --reload
