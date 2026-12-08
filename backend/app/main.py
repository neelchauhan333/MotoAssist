from fastapi import FastAPI

app = FastAPI(title="MotoAssist API")

@app.get("/")
def health():
    return {"status": "ok"}