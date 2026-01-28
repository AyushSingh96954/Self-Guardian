import warnings
warnings.filterwarnings("ignore", category=FutureWarning, module="google.api_core._python_version_support")

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from chatbot.langgraph_flow import chat_with_bot
from database.models import Base
from database.db import engine

# -------------------
# DB setup
# -------------------
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Smart Expiry Assistant")

# Serve frontend
app.mount("/static", StaticFiles(directory="static"), name="static")

user_sessions = {}

# -------------------
# Request Model
# -------------------
class ChatRequest(BaseModel):
    user_id: int
    message: str


# -------------------
# Routes
# -------------------
@app.get("/")
def root():
    """Serve the frontend HTML"""
    return FileResponse("static/index.html")


@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    user_id = request.user_id
    user_message = request.message.strip()

    if user_id not in user_sessions:
        user_sessions[user_id] = []

    user_sessions[user_id].append({"role": "user", "content": user_message})

    # ✅ Pass user_id to LangGraph flow
    reply = chat_with_bot(user_message, user_id)

    user_sessions[user_id].append({"role": "assistant", "content": reply})

    return {"user_id": user_id, "reply": reply}
