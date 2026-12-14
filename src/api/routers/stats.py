"""REST endpoints for statistics and categories."""

from datetime import date

from fastapi import APIRouter, Query, Request

from ..models import (
    CategoriesListResponse,
    CategorySummaryItem,
    CategorySummaryResponse,
    MonthsListResponse,
    StatsResponse,
)

router = APIRouter()


@router.get("/stats", response_model=StatsResponse)
async def get_stats(
    request: Request,
    start_date: date | None = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: date | None = Query(None, description="End date (YYYY-MM-DD)"),
) -> StatsResponse:
    """Get database statistics, optionally scoped to a date range."""
    db = request.app.state.db
    stats = db.get_stats(
        start_date.isoformat() if start_date else None,
        end_date.isoformat() if end_date else None,
    )
    return StatsResponse(**stats)


@router.get("/categories", response_model=CategoriesListResponse)
async def list_categories(request: Request) -> CategoriesListResponse:
    """Get list of all transaction categories."""
    db = request.app.state.db
    categories = db.get_all_categories()
    # Filter out None values
    categories = [c for c in categories if c is not None]
    return CategoriesListResponse(categories=categories)


@router.get("/categories/summary", response_model=CategorySummaryResponse)
async def category_summary(
    request: Request,
    start_date: date | None = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: date | None = Query(None, description="End date (YYYY-MM-DD)"),
) -> CategorySummaryResponse:
    """Get spending summary grouped by category, optionally within a date range."""
    db = request.app.state.db
    summary = db.get_category_summary(
        start_date.isoformat() if start_date else None,
        end_date.isoformat() if end_date else None,
    )
    return CategorySummaryResponse(
        categories=[CategorySummaryItem(**item) for item in summary]
    )


@router.get("/months", response_model=MonthsListResponse)
async def list_months(request: Request) -> MonthsListResponse:
    """Get the months (YYYY-MM) that contain transactions, newest first."""
    db = request.app.state.db
    return MonthsListResponse(months=db.get_transaction_months())
