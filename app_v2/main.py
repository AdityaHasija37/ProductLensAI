"""FastAPI app: the 2.0 API under /v2/api/, the built single-page app, and the academic demo at /academic/.

Run locally:  .venv/bin/python -m app_v2 --port 8780
"""

import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from engine import __version__ as ENGINE_VERSION
from engine.brief import hash_ok
from engine.finalize import FinalizeError, finalize_brief
from engine.render import to_html, to_markdown
from engine.schema import REQUEST, SchemaError, validate

from .academic import ACADEMIC_PATHS, Academic
from .examples import build_examples, summary

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "web_v2" / "dist"
MAX_BODY = 512 * 1024
LINKS = {"github": "https://github.com/AdityaHasija37/ProductLensAI",
         "portfolio": "https://adityahasija.vercel.app/",
         "academic": "/academic/",
         "academic_release": "https://github.com/AdityaHasija37/ProductLensAI/releases/tag/academic-submission-2026-12-20"}
LIVE = {"enabled": False,
        "reason": "Live research is switched off in this public version. It needs a paid AI service, "
                  "and this portfolio project is run at no cost. The example shows the full workflow."}
SPA_CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
           "connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def create_app(*, dist=DIST, academic=True, academic_root=None):
    examples = build_examples()
    acad = Academic(academic_root) if academic else None

    @asynccontextmanager
    async def lifespan(_app):
        yield
        if acad:
            acad.close()

    app = FastAPI(title="ProductLens AI 2.0", version=ENGINE_VERSION, docs_url=None, redoc_url=None,
                  openapi_url=None, lifespan=lifespan)
    app.state.academic = acad

    @app.middleware("http")
    async def guard(request: Request, call_next):
        path = request.url.path
        if acad and (path.startswith(ACADEMIC_PATHS) and not path.startswith("/v2/")):
            if path == "/academic":
                return RedirectResponse("/academic/", status_code=308)
            body = await request.body()
            if len(body) > MAX_BODY:
                return JSONResponse({"error": "request too large"}, status_code=413)
            status, headers, data = await run_in_threadpool(
                acad.forward, request.method, path, request.url.query, dict(request.headers), body)
            return Response(content=data, status_code=status, headers=dict(headers))
        if int(request.headers.get("content-length") or 0) > MAX_BODY:
            return JSONResponse({"error": "request too large"}, status_code=413)
        resp = await call_next(request)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        if resp.headers.get("content-type", "").startswith("text/html"):
            resp.headers.setdefault("Content-Security-Policy", SPA_CSP)
        if path.startswith("/v2/api/"):
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    # ---- API

    @app.get("/v2/api/health")
    def health():
        return {"ok": True, "version": ENGINE_VERSION}

    @app.get("/v2/api/config")
    def config():
        return {"version": ENGINE_VERSION, "live": LIVE, "links": LINKS,
                "creator": {"name": "Aditya Hasija", "url": LINKS["portfolio"]}}

    @app.get("/v2/api/examples")
    def list_examples():
        return [summary(k, v) for k, v in examples.items()]

    def _example(slug):
        if slug not in examples:
            raise HTTPException(404, "no such example")
        return examples[slug]

    @app.get("/v2/api/examples/{slug}")
    def get_example(slug: str):
        return _example(slug)

    @app.get("/v2/api/examples/{slug}/export/{name}")
    def export_example(slug: str, name: str):
        return _export(_example(slug), name, f"productlens-{slug}")

    @app.post("/v2/api/examples/{slug}/finalize")
    async def finalize_example(slug: str, request: Request):
        """Demo of the review step: returns a finalized copy. Nothing is stored on the server."""
        body = await _json(request)
        try:
            return finalize_brief(_example(slug), reviewer=body.get("reviewer"),
                                  review_seconds=body.get("review_seconds"),
                                  acknowledgements=body.get("acknowledgements"), now=_now())
        except FinalizeError as e:
            raise HTTPException(422, str(e))

    @app.post("/v2/api/render/{name}")
    async def render_brief(name: str, request: Request):
        """Render a brief the browser holds (for example a finalized example) with the one shared renderer.
        The brief must match its own hash, so an edited brief is refused rather than rendered."""
        brief = await _json(request)
        if not hash_ok(brief):
            raise HTTPException(422, "the brief does not match its hash")
        try:
            return _export(brief, name, f"productlens-{brief['meta']['run_id']}")
        except (KeyError, TypeError) as e:
            raise HTTPException(422, f"not a brief: {e}")

    @app.post("/v2/api/research/validate")
    async def validate_request(request: Request):
        """Checks a New Research form with the engine's own rules. Live research itself is locked."""
        body = await _json(request)
        clean = {k: v for k, v in body.items() if not (k in ("audience", "constraints") and not str(v).strip())}
        try:
            req = validate(clean, REQUEST, "request")
        except SchemaError as e:
            return {"valid": False, "error": str(e), "live": LIVE}
        return {"valid": True, "request": req, "live": LIVE}

    @app.post("/v2/api/research")
    def start_research():
        raise HTTPException(403, LIVE["reason"])

    @app.api_route("/v2/api/{rest:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    def api_404(rest: str):
        raise HTTPException(404, "no such API route")

    # ---- single-page app

    @app.get("/{path:path}")
    def spa(path: str):
        target = (dist / path).resolve()
        if path and target.is_file() and dist.resolve() in target.parents:
            headers = {"Cache-Control": "public, max-age=31536000, immutable"} if path.startswith("assets/") else {}
            return FileResponse(target, headers=headers)
        if path.startswith("assets/"):
            raise HTTPException(404, "not found")
        index = dist / "index.html"
        if not index.is_file():
            return PlainTextResponse("The web app is not built yet: run `npm run build` in web_v2/.", 503)
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    return app


async def _json(request: Request):
    try:
        data = json.loads(await request.body() or b"{}")
    except ValueError:
        raise HTTPException(400, "send JSON")
    if not isinstance(data, dict):
        raise HTTPException(400, "send a JSON object")
    return data


def _export(brief, name, stem):
    if name == "brief.md":
        return Response(to_markdown(brief), media_type="text/markdown; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{stem}.md"'})
    if name == "brief.html":
        return Response(to_html(brief), media_type="text/html; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{stem}.html"',
                                 "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})
    if name == "brief.json":
        return Response(json.dumps(brief, indent=1, sort_keys=True, ensure_ascii=False),
                        media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="{stem}.json"'})
    raise HTTPException(404, "export must be brief.md, brief.html or brief.json")
