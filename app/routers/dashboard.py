"""
Dashboard Router - Serves frontend HTML pages.
"""

from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db

router = APIRouter(tags=["Frontend"])
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Landing page — GitHub URL input form."""
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/dashboard/{analysis_id}", response_class=HTMLResponse)
async def dashboard(request: Request, analysis_id: int):
    """Analysis dashboard — shows results and visualizations."""
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "analysis_id": analysis_id,
    })


@router.get("/report/{analysis_id}", response_class=HTMLResponse)
async def report_page(request: Request, analysis_id: int):
    """Detailed report page."""
    return templates.TemplateResponse("report.html", {
        "request": request,
        "analysis_id": analysis_id,
    })


@router.get("/history", response_class=HTMLResponse)
async def history_page(request: Request):
    """Analysis history page."""
    return templates.TemplateResponse("history.html", {"request": request})
