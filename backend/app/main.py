from fastapi import FastAPI

app = FastAPI(
    title="AI Labour Law Compliance API",
    version="1.0.0"
)

@app.get("/")
def root():
    return {
        "message": "AI Labour Law Backend is running 🚀"
    }