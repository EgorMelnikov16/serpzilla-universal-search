from __future__ import annotations

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.normalizer import normalize_site_url
from app.schemas import ApiCredentials
from app.search_service import run_universal_search


app = FastAPI(title="Serpzilla Universal Search")
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "index.html")


@app.post("/search", response_class=HTMLResponse)
async def search(
    request: Request,
    login: str = Form(...),
    api_token: str = Form(...),
    project_id: int = Form(...),
    url_id: int = Form(...),
    site_url: str = Form(...),
) -> HTMLResponse:
    try:
        normalize_site_url(site_url)
        credentials = ApiCredentials(
            login=login.strip(),
            api_token=api_token.strip(),
            project_id=project_id,
            url_id=url_id,
        )
        bundle = await run_universal_search(credentials, site_url)
        context = {
            "request": request,
            "bundle": bundle,
            "form": {
                "login": login,
                "api_token": api_token,
                "project_id": project_id,
                "url_id": url_id,
                "site_url": site_url,
            },
        }
    except Exception as exc:
        context = {
            "request": request,
            "error": str(exc),
            "form": {
                "login": login,
                "api_token": api_token,
                "project_id": project_id,
                "url_id": url_id,
                "site_url": site_url,
            },
        }

    return templates.TemplateResponse(request, "index.html", context)
