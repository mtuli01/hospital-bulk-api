from fastapi import FastAPI
from app.routers.hospitals import router as hospitals_router


app = FastAPI(title="Hospital Bulk Processing API", version="1.0.0")

app.include_router(hospitals_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
