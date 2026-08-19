from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.avatar import router as avatar_router
from app.api.body_analysis import router as body_analysis_router

app = FastAPI(
    title="3D Body Analysis API",
)

allow_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    return {
        "status": "ok",
    }


app.include_router(body_analysis_router)
app.include_router(avatar_router)
