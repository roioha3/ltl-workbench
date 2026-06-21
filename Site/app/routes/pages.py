from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

router = APIRouter()
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@router.get("/preliminaries", response_class=HTMLResponse)
async def preliminaries(request: Request):
    return templates.TemplateResponse(request, "preliminaries.html")


@router.get("/workbench", response_class=HTMLResponse)
async def workbench(request: Request):
    return templates.TemplateResponse(request, "workbench.html")


@router.get("/playground", response_class=HTMLResponse)
async def playground_redirect():
    return RedirectResponse(url="/workbench", status_code=301)


@router.get("/docs", response_class=HTMLResponse)
async def docs(request: Request):
    return templates.TemplateResponse(request, "docs.html")


@router.get("/examples", response_class=HTMLResponse)
async def examples(request: Request):
    return templates.TemplateResponse(request, "examples.html")


@router.get("/about", response_class=HTMLResponse)
async def about(request: Request):
    return templates.TemplateResponse(request, "about.html")
