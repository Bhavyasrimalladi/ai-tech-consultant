$root = $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\task1-knowledge-brain'; & '$root\.venv\Scripts\python.exe' -m uvicorn app.main:app"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\task2-inbox-agent'; npx.cmd tsx src/feedback/server.ts"
