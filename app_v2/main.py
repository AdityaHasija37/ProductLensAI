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
from .accounts import (MAX_ACTIVE_SHARES_PER_USER, MAX_ITEMS_PER_USER, TOKEN_RE, UUID_RE, AccountError,
                       WriteLimiter, is_finalized_example, new_share_token)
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


def spa_csp(extra_connect=""):
    return ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            f"connect-src 'self'{(' ' + extra_connect) if extra_connect else ''}; font-src 'self'; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def create_app(*, dist=DIST, academic=True, academic_root=None, accounts=None):
    """accounts: None (sign-in off) or a dict with `auth` (has .user(token)), `repo` (storage) and `public`
    (what the browser may know: the Supabase URL and publishable key)."""
    examples = build_examples()
    acad = Academic(academic_root) if academic else None
    limiter = WriteLimiter()
    csp = spa_csp(accounts["public"]["url"] if accounts else "")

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
            try:
                body = await _read_capped(request)
            except HTTPException:
                return JSONResponse({"error": "request too large"}, status_code=413)
            status, headers, data = await run_in_threadpool(
                acad.forward, request.method, path, request.url.query, dict(request.headers), body)
            return Response(content=data, status_code=status, headers=dict(headers))
        if int(request.headers.get("content-length") or 0) > MAX_BODY:
            resp = JSONResponse({"error": "request too large"}, status_code=413)
        else:
            resp = await call_next(request)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        if resp.headers.get("content-type", "").startswith("text/html"):
            resp.headers.setdefault("Content-Security-Policy", csp)
        if path.startswith("/v2/api/"):
            resp.headers.setdefault("Cache-Control", "no-store")
        if path.startswith(("/s/", "/auth/", "/research/", "/v2/api/shared/")):
            # share links, sign-in links and private pages: never indexed, never cached
            resp.headers["X-Robots-Tag"] = "noindex, nofollow"
            resp.headers["Cache-Control"] = "no-store"
        return resp

    # ---- API

    @app.get("/v2/api/health")
    def health():
        return {"ok": True, "version": ENGINE_VERSION}

    @app.get("/v2/api/config")
    def config():
        return {"version": ENGINE_VERSION, "live": LIVE, "links": LINKS,
                "creator": {"name": "Aditya Hasija", "url": LINKS["portfolio"]},
                "accounts": ({"enabled": True, **accounts["public"]} if accounts else {"enabled": False})}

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

    # ---- accounts: saved research and share links (all scoped to the signed-in visitor)

    async def _user(request: Request):
        if not accounts:
            raise HTTPException(503, "accounts are not set up on this server")
        auth = request.headers.get("authorization", "")
        token = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        try:
            return await run_in_threadpool(accounts["auth"].user, token)
        except AccountError as e:
            raise HTTPException(e.status, e.message)

    async def _repo(fn, *args):
        try:
            return await run_in_threadpool(fn, *args)
        except AccountError as e:
            raise HTTPException(e.status, e.message)

    def _write(uid):
        try:
            limiter.check(uid)
        except AccountError as e:
            raise HTTPException(e.status, e.message)

    def _rid(rid):
        if not UUID_RE.match(rid):
            raise HTTPException(404, "not found")
        return rid

    def _row_in(body):
        """Validate a saved item. Drafts carry a request; briefs must be a finalized example (see accounts.py)."""
        kind = body.get("kind")
        if kind == "draft":
            req = body.get("request")
            if not isinstance(req, dict):
                raise HTTPException(422, "a draft needs a request")
            clean = {k: v for k, v in req.items() if not (k in ("audience", "constraints") and not str(v).strip())}
            try:
                req = validate(clean, REQUEST, "request")
            except SchemaError as e:
                raise HTTPException(422, str(e))
            return {"kind": "draft", "title": req["product"], "status": "draft", "request": req, "brief": None,
                    "example_id": None}
        if kind == "brief":
            slug = is_finalized_example(body.get("brief"), examples)
            if not slug:
                raise HTTPException(422, "only a finalized example brief can be saved while live research is off")
            b = body["brief"]
            return {"kind": "brief", "title": b["request"]["product"][:200], "status": "finalized",
                    "request": None, "brief": b, "example_id": slug}
        raise HTTPException(422, "kind must be draft or brief")

    @app.get("/v2/api/me")
    async def me(request: Request):
        return await _user(request)

    @app.delete("/v2/api/me")
    async def delete_account(request: Request):
        """Delete every saved item, every share link, and the sign-in account. Needs {"confirm": true}."""
        u = await _user(request)
        if (await _json(request)).get("confirm") is not True:
            raise HTTPException(422, 'send {"confirm": true} to delete the account')
        _write(u["id"])
        await _repo(accounts["repo"].delete_all, u["id"])
        await _repo(accounts["auth"].delete_user, u["id"])
        token = request.headers.get("authorization", "")[7:].strip()
        forget = getattr(accounts["auth"], "forget", None)
        if forget:
            forget(token)
        return {"deleted": True}

    @app.get("/v2/api/me/research")
    async def my_research(request: Request):
        u = await _user(request)
        items = await _repo(accounts["repo"].list_research, u["id"])
        shares = await _repo(accounts["repo"].list_shares, u["id"])
        shared = {s["research_id"] for s in shares}
        return [dict(i, shared=i["id"] in shared) for i in items]

    @app.post("/v2/api/me/research")
    async def save_research(request: Request):
        u = await _user(request)
        row = _row_in(await _json(request))
        _write(u["id"])
        existing = await _repo(accounts["repo"].list_research, u["id"])
        if len(existing) >= MAX_ITEMS_PER_USER:
            raise HTTPException(409, f"you can keep up to {MAX_ITEMS_PER_USER} items; delete some first")
        if row["kind"] == "brief":
            same = next((i for i in existing if i["kind"] == "brief" and i["example_id"] == row["example_id"]), None)
            if same:  # one saved copy per example: replace it
                return await _repo(accounts["repo"].update_research, u["id"], same["id"],
                                   {"brief": row["brief"], "title": row["title"], "status": "finalized"})
        return await _repo(accounts["repo"].insert_research, u["id"], row)

    @app.get("/v2/api/me/research/{rid}")
    async def get_my_research(rid: str, request: Request):
        u = await _user(request)
        item = await _repo(accounts["repo"].get_research, u["id"], _rid(rid))
        if not item:
            raise HTTPException(404, "not found")
        return item

    @app.put("/v2/api/me/research/{rid}")
    async def update_my_draft(rid: str, request: Request):
        u = await _user(request)
        row = _row_in(await _json(request))
        if row["kind"] != "draft":
            raise HTTPException(422, "only drafts can be edited")
        _write(u["id"])
        item = await _repo(accounts["repo"].get_research, u["id"], _rid(rid))
        if not item or item["kind"] != "draft":
            raise HTTPException(404, "not found")
        return await _repo(accounts["repo"].update_research, u["id"], rid,
                           {"request": row["request"], "title": row["title"]})

    @app.delete("/v2/api/me/research/{rid}")
    async def delete_my_research(rid: str, request: Request):
        u = await _user(request)
        _write(u["id"])
        if not await _repo(accounts["repo"].delete_research, u["id"], _rid(rid)):
            raise HTTPException(404, "not found")
        return {"deleted": True}

    @app.get("/v2/api/me/research/{rid}/shares")
    async def list_my_shares(rid: str, request: Request):
        u = await _user(request)
        return await _repo(accounts["repo"].list_shares, u["id"], _rid(rid))

    @app.post("/v2/api/me/research/{rid}/shares")
    async def create_share(rid: str, request: Request):
        u = await _user(request)
        _write(u["id"])
        item = await _repo(accounts["repo"].get_research, u["id"], _rid(rid))
        if not item:
            raise HTTPException(404, "not found")
        if item["kind"] != "brief" or item["status"] != "finalized":
            raise HTTPException(422, "only a finalized brief can be shared")
        if len(await _repo(accounts["repo"].list_shares, u["id"])) >= MAX_ACTIVE_SHARES_PER_USER:
            raise HTTPException(409, f"you can have up to {MAX_ACTIVE_SHARES_PER_USER} active links; revoke some first")
        share = await _repo(accounts["repo"].insert_share, u["id"], rid, new_share_token())
        return {"token": share["token"], "created_at": share["created_at"], "path": f"/s/{share['token']}"}

    @app.delete("/v2/api/me/shares/{token}")
    async def revoke_share(token: str, request: Request):
        u = await _user(request)
        if not TOKEN_RE.match(token):
            raise HTTPException(404, "not found")
        _write(u["id"])
        if not await _repo(accounts["repo"].revoke_share, u["id"], token):
            raise HTTPException(404, "not found")
        return {"revoked": True}

    @app.get("/v2/api/shared/{token}")
    async def shared(token: str):
        """Public, read-only. Returns only the brief and the date it was shared: never the owner."""
        if not accounts or not TOKEN_RE.match(token):
            raise HTTPException(404, "this link does not exist or was revoked")
        s = await _repo(accounts["repo"].get_shared, token)
        if not s or s["kind"] != "brief" or s["status"] != "finalized" or not hash_ok(s["brief"] or {}):
            raise HTTPException(404, "this link does not exist or was revoked")
        return {"shared_at": s["shared_at"], "brief": s["brief"]}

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


async def _read_capped(request: Request):
    """Read the body, stopping at MAX_BODY even when no Content-Length was sent (chunked uploads)."""
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_BODY:
            raise HTTPException(413, "request too large")
        chunks.append(chunk)
    return b"".join(chunks)


async def _json(request: Request):
    raw = await _read_capped(request)
    try:
        data = json.loads(raw or b"{}")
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
