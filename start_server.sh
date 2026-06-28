#!/bin/bash
cd /Users/petrel/Desktop/作业/软件工程/backend
.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
