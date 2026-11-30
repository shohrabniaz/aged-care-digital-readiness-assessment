"""FastAPI web application for the digital readiness assessment.

Serves an interactive questionnaire, renders a results page with per-domain
maturity and a prioritised roadmap, and exposes a small JSON API.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from . import __version__
from .config import get_settings
from .engine import ResponseError
from .framework import FrameworkError
from .report import result_to_dict
from .service import AssessmentService

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def create_app(framework_path: Path | str | None = None) -> FastAPI:
    settings = get_settings()
    service = AssessmentService(framework_path=framework_path or settings.framework)
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

    app = FastAPI(title=settings.app_title, version=__version__)
    app.state.service = service

    @app.get("/healthz")
    def healthz() -> dict[str, Any]:
        return {"status": "ok", "version": __version__}

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "framework": service.framework,
                "title": settings.app_title,
            },
        )

    @app.post("/assess", response_class=HTMLResponse)
    async def assess(request: Request) -> HTMLResponse:
        form = await request.form()
        responses: dict[str, Any] = {}
        for qid in service.framework.question_ids():
            if qid in form:
                responses[qid] = form[qid]
        org = str(form.get("organisation", "")).strip()
        meta = {"organisation": org} if org else {}
        try:
            result = service.assess(responses, meta)
        except ResponseError as exc:
            return templates.TemplateResponse(
                request,
                "index.html",
                {
                    "framework": service.framework,
                    "title": settings.app_title,
                    "error": str(exc),
                    "submitted": responses,
                    "organisation": org,
                },
                status_code=400,
            )
        return templates.TemplateResponse(
            request,
            "result.html",
            {
                "result": result,
                "title": settings.app_title,
            },
        )

    @app.get("/api/framework")
    def api_framework() -> JSONResponse:
        fw = service.framework
        return JSONResponse(
            {
                "name": fw.name,
                "version": fw.version,
                "description": fw.description,
                "maturity_scale": [
                    {"level": lv.level, "label": lv.label, "description": lv.description}
                    for lv in fw.maturity_scale
                ],
                "domains": [
                    {
                        "id": d.id,
                        "name": d.name,
                        "description": d.description,
                        "questions": [
                            {
                                "id": q.id,
                                "text": q.text,
                                "effort": q.effort,
                                "impact": q.impact,
                                "reference": q.reference,
                            }
                            for q in d.questions
                        ],
                    }
                    for d in fw.domains
                ],
            }
        )

    @app.post("/api/assess")
    async def api_assess(payload: dict[str, Any]) -> JSONResponse:
        responses = payload.get("responses", payload)
        meta = {k: v for k, v in payload.items() if k != "responses"} if "responses" in payload else {}
        try:
            result = service.assess(responses, meta)
        except (ResponseError, FrameworkError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return JSONResponse(result_to_dict(result))

    return app


app = create_app()
