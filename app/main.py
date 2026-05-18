from __future__ import annotations

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.normalizer import normalize_site_url
from app.schemas import ApiCredentials
from app.search_service import run_universal_search
from app.settings import AppSettings, get_settings


app = FastAPI(title="Serpzilla Universal Search")
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    settings = get_settings()
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "form": _form_values(settings=settings),
            "defaults": settings,
        },
    )


@app.post("/search", response_class=HTMLResponse)
async def search(
    request: Request,
    login: str = Form(""),
    api_token: str = Form(""),
    project_id: str = Form(""),
    url_id: str = Form(""),
    site_url: str = Form(...),
) -> HTMLResponse:
    settings = get_settings()
    try:
        normalize_site_url(site_url)
        credentials = _credentials_from_form(login, api_token, project_id, url_id, settings)
        bundle = await run_universal_search(credentials, site_url)
        context = {
            "request": request,
            "bundle": bundle,
            "form": _form_values(login, project_id, url_id, site_url, settings),
            "defaults": settings,
        }
    except Exception as exc:
        context = {
            "request": request,
            "error": str(exc),
            "form": _form_values(login, project_id, url_id, site_url, settings),
            "defaults": settings,
        }

    return templates.TemplateResponse(request, "index.html", context)


def _credentials_from_form(
    login: str,
    api_token: str,
    project_id: str,
    url_id: str,
    settings: AppSettings,
) -> ApiCredentials:
    final_login = login.strip() or settings.serpzilla_login
    final_api_token = api_token.strip() or settings.serpzilla_api_token
    final_project_id = _read_positive_int(project_id, settings.serpzilla_project_id, "Project ID")
    final_url_id = _read_positive_int(url_id, settings.serpzilla_url_id, "URL ID")

    if not final_login:
        raise ValueError("Serpzilla login is required. Enter it in the form or set SERPZILLA_LOGIN in .env.")
    if not final_api_token:
        raise ValueError("API token is required. Enter it in the form or set SERPZILLA_API_TOKEN in .env.")

    return ApiCredentials(
        login=final_login,
        api_token=final_api_token,
        project_id=final_project_id,
        url_id=final_url_id,
    )


def _read_positive_int(value: str, fallback: int | None, label: str) -> int:
    raw = value.strip()
    if not raw and fallback:
        return fallback
    try:
        parsed = int(raw)
    except ValueError as exc:
        raise ValueError(f"{label} must be a positive number.") from exc

    if parsed < 1:
        raise ValueError(f"{label} must be a positive number.")
    return parsed


def _form_values(
    login: str = "",
    project_id: str = "",
    url_id: str = "",
    site_url: str = "",
    settings: AppSettings | None = None,
) -> dict[str, str]:
    settings = settings or get_settings()
    return {
        "login": login.strip() or settings.serpzilla_login,
        "api_token": "",
        "project_id": project_id.strip() or _string_or_empty(settings.serpzilla_project_id),
        "url_id": url_id.strip() or _string_or_empty(settings.serpzilla_url_id),
        "site_url": site_url,
    }


def _string_or_empty(value: int | None) -> str:
    return str(value) if value else ""
