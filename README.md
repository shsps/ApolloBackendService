# ApolloBackendService
1. python -m venv .venv
2. .\.venv\Scripts\Activate.ps1
3. pip install -r requirements.txt
4. 放好 .env
5. 啟動 API：uvicorn app.api.main:app --host 127.0.0.1 --port 8787
6. 使用 CLI：在另一個 terminal 執行你的 CLI 入口