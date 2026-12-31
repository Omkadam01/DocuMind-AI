"""DocuMind AI v3.0.0 — FastAPI entrypoint."""

from dotenv import load_dotenv

load_dotenv()

from app.api.routes import create_app

app = create_app()
