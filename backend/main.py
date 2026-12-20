from config import FRONTEND_ORIGINS
from schemas import PromptRequest
from llm_service import ProviderFailure, generate_response, generate_structured_response, run_providers
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import Generation
from quizzes import router as quiz_router
from dashboard import router as dashboard_router
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(title="Hackathon AI Backend", lifespan=lifespan)
app.include_router(quiz_router)
app.include_router(dashboard_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Hackathon backend is running!"}


@app.get("/health")
def health():
    return {"status": "healthy", "backend": "FastAPI"}


@app.exception_handler(ProviderFailure)
async def provider_error(request, exc):
    reasons = set(exc.reasons.values()) - {"not_configured"}
    status = 502
    if not reasons or reasons == {"quota_or_rate_limit"}:
        status = 503
    elif reasons == {"timeout"}:
        status = 504
    return JSONResponse(status_code=status, content={"detail": str(exc)})


def check_provider(name):
    run_providers("Reply with just OK.", only=name)
    return {"provider": name, "status": "success"}


@app.get("/test/gemini")
def test_gemini():
    return check_provider("Gemini")


@app.get("/test/groq")
def test_groq():
    return check_provider("Groq")


@app.post("/generate")
def generate(request: PromptRequest):
    return generate_response(request.prompt)


@app.post("/generate-structured")
def generate_structured(request: PromptRequest, db: Session = Depends(get_db)):
    result = generate_structured_response(request.prompt)

    db.add(Generation(
        prompt=request.prompt,
        provider=result["provider"],
        fallback_used=result["fallback_used"],
        **result["data"],
    ))
    db.commit()
    return result


@app.get("/history")
def history(db: Session = Depends(get_db)):
    query = select(Generation).order_by(Generation.created_at.desc(), Generation.id.desc())
    return db.scalars(query).all()


@app.get("/history/{generation_id}")
def get_generation(generation_id: int, db: Session = Depends(get_db)):
    generation = db.get(Generation, generation_id)
    if generation is None:
        raise HTTPException(404, "Generation not found")
    return generation


@app.delete("/history/{generation_id}", status_code=204)
def delete_generation(generation_id: int, db: Session = Depends(get_db)):
    db.delete(get_generation(generation_id, db))
    db.commit()
