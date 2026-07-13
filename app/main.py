"""
Regional Insurance Intelligence Platform — main FastAPI app.

Week 1-2 progress:
- Basic API ✓
- Database models ✓
- Health check with DB status ✓

Day 6:
- POST /api/v1/recommend — hybrid policy recommender (CSV-backed, no DB)
- GET /api/v1/recommend/page — simple HTML UI
"""

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.api.v1.recommend import router as recommend_router
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import limiter
from app.models.region import Region
from app.schemas.region import RegionCreate, RegionRead

app = FastAPI(
    title=settings.project_name,
    version="0.1.0",
    debug=settings.debug and not settings.is_production,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(recommend_router)


@app.get("/")
def read_root():
    return {
        "message": "Regional Insurance Intelligence Platform",
        "docs": "/docs",
        "recommend_ui": "/api/v1/recommend/page",
        "recommend_react": "http://localhost:5173 (run: cd frontend && npm run dev)",
        "recommend_api": f"{settings.api_v1_prefix}/recommend",
    }


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    """
    Health check — also tests database connectivity.

    If PostgreSQL is not running, this returns status: degraded
    instead of crashing the whole app.
    """
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:
        db_status = f"error: {exc}"

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "database": db_status,
        "environment": settings.environment,
    }


@app.post("/regions", response_model=RegionRead, status_code=201)
def create_region(region_in: RegionCreate, db: Session = Depends(get_db)):
    """
    Insert the first (or next) row into the regions table.

    Flow:
    1. FastAPI validates JSON → RegionCreate
    2. We build a Region ORM object
    3. db.add() stages it, db.commit() saves it
    4. db.refresh() reloads id + timestamps from PostgreSQL
    """
    region = Region(
        name=region_in.name,
        state=region_in.state,
        country=region_in.country,
        region_code=region_in.region_code,
    )

    db.add(region)
    db.commit()
    db.refresh(region)

    return region


@app.get("/regions", response_model=list[RegionRead])
def list_regions(db: Session = Depends(get_db)):
    """Read all rows from the regions table."""
    return db.scalars(select(Region).order_by(Region.created_at)).all()


@app.get("/reviews")
def list_reviews(limit: int = 20, db: Session = Depends(get_db)):
    """Get recent reviews with company information."""
    from app.models.review import Review
    from app.models.company import Company
    
    reviews = (
        db.query(Review, Company)
        .join(Company, Review.company_id == Company.id)
        .limit(limit)
        .all()
    )
    
    return [
        {
            "id": str(review.id),
            "company": company.name,
            "rating": review.rating,
            "content": review.content[:200] + "..." if len(review.content) > 200 else review.content,
            "source": review.source,
            "created_at": review.created_at,
        }
        for review, company in reviews
    ]
