from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, bookmarks
from app.db.database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI 智能书签", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(bookmarks.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
