@echo off
cd /d C:\Users\jackc\Documents\Codex\2026-05-21\web-1-web-html5-css3-javascript
D:\anaconda3\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 >> logs\server.log 2>&1
