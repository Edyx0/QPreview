from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import pdf_router, tymm_router, kalip_router, soru_router, session_router

app = FastAPI(title="MEB Soru Üretim Pipeline")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pdf_router.router)
app.include_router(tymm_router.router)
app.include_router(kalip_router.router)
app.include_router(soru_router.router)
app.include_router(session_router.router)


@app.get("/")
async def root():
    return {"mesaj": "MEB Soru Üretim Pipeline API"}
