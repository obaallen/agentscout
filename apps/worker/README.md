# Worker Service

FastAPI service that runs the LangGraph pipeline for each run.

## Run locally

1. Create a virtual environment.
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Start the service:
   - `uvicorn app.main:app --reload --port 8000`
