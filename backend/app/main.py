from fastapi import FastAPI

from app.api.auth import router as auth_router

app = FastAPI(
    title="AI Labour Law Compliance API",
    version="1.0.0"
)

app.include_router(auth_router)


@app.get("/")
def root():
    return {
        "message": "AI Labour Law Backend is running"
    }