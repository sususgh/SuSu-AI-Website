from __future__ import annotations

import ipaddress
import json
import os
import re
import socket
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from fastapi import FastAPI, File, Header, HTTPException, Query, UploadFile
from pydantic import BaseModel, HttpUrl

# Allow the research service to import the repository-level security package
# when launched from the research-center directory as documented.
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from security.prompt_guard import assess_untrusted_content, wrap_as_untrusted
from security.si_mode import get_mode, set_si_mode, action_requires_confirmation

load_dotenv()
DATA_DIR = Path(os.getenv("RESEARCH_DATA_DIR", "./data")).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
SOURCES_FILE = DATA_DIR / "sources.jsonl"
MAX_BYTES = int(os.getenv("MAX_PAGE_BYTES", "5000000"))
TIMEOUT = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "20"))
TOKEN = os.getenv("RESEARCH_API_TOKEN", "")
USER_AGENT = "SuSuAIResearchBot/0.1 (+https://github.com/sususgh/SuSu-AI-Website)"

app = FastAPI(title="SuSu AI Research Center", version="0.1.0",
              description="Browser reading, respectful crawling, paper discovery and multimodal ingestion.")

class URLRequest(BaseModel):
    url: HttpUrl
    max_links: int = 30

class SIModeRequest(BaseModel):
    enabled: bool

LEARNING_POLICY = {
    "enabled_in_standard_and_si": True,
    "standard": {"speed": "medium", "concurrency": "limited", "priority": "scheduled"},
    "si": {"speed": "high", "concurrency": "increased_within_resource_quotas", "priority": "elevated"},
    "knowledge_base_auto_update": "planned_with_review_and_source_provenance",
    "model_weight_auto_update": False,
    "model_weight_changes_require_human_approval": True,
    "authorized_sources_only": True,
    "video_learning_requires_video_ingestion_pipeline": True,
    "implementation_status": "policy_defined_scheduler_and_video_pipeline_not_yet_implemented"
}

def authorize(value: str | None):
    # Local development may omit token. Production must configure one.
    if TOKEN and value != f"Bearer {TOKEN}":
        raise HTTPException(401, "Missing or invalid research API token")

def check_public_url(raw: str) -> str:
    p = urlparse(raw)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise HTTPException(400, "Only public HTTP(S) URLs are accepted")
    host = p.hostname.lower()
    if host in ("localhost",) or host.endswith((".local", ".internal")):
        raise HTTPException(400, "Local and internal network hosts are not allowed")
    try:
        addresses = socket.getaddrinfo(host, p.port or (443 if p.scheme == "https" else 80))
        for item in addresses:
            ip = ipaddress.ip_address(item[4][0])
            if not ip.is_global:
                raise HTTPException(400, "Private, loopback and reserved IP ranges are not allowed")
    except socket.gaierror:
        raise HTTPException(400, "Host could not be resolved")
    return raw

def save_record(record: dict):
    record["captured_at"] = datetime.now(timezone.utc).isoformat()
    with SOURCES_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record

def robots_allowed(url: str) -> bool:
    p = urlparse(url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        # Fail closed if robots policy cannot be checked.
        return False

async def fetch_html(url: str) -> tuple[str, str]:
    check_public_url(url)
    if not robots_allowed(url):
        raise HTTPException(403, "robots.txt disallows this URL or could not be checked")
    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False,
                                 headers={"User-Agent": USER_AGENT}) as client:
        response = await client.get(url)
    if response.is_redirect:
        target = urljoin(url, response.headers.get("location", ""))
        check_public_url(target)
        raise HTTPException(400, f"Redirect blocked; submit the destination URL directly: {target}")
    response.raise_for_status()
    if len(response.content) > MAX_BYTES:
        raise HTTPException(413, "Page exceeds configured size limit")
    ctype = response.headers.get("content-type", "")
    if "text/html" not in ctype and "application/xhtml+xml" not in ctype:
        raise HTTPException(415, "URL did not return HTML")
    return response.text, str(response.url)

@app.get("/health")
def health():
    return {"status": "ok", "service": "susu-ai-research-center", "version": "0.1.0"}

@app.get("/api/system/mode")
def system_mode(authorization: str | None = Header(default=None)):
    authorize(authorization)
    state = get_mode()
    return {"mode": state.mode, "si_enabled": state.si_enabled,
            "safety_invariants": list(state.safety_invariants),
            "learning_policy": LEARNING_POLICY,
            "note": "SI is an advanced research profile, not a safety bypass or a claim of achieved superintelligence."}

@app.post("/api/system/mode")
def change_system_mode(req: SIModeRequest, authorization: str | None = Header(default=None)):
    authorize(authorization)
    state = set_si_mode(req.enabled)
    return {"mode": state.mode, "si_enabled": state.si_enabled,
            "safety_invariants": list(state.safety_invariants),
            "learning_policy": LEARNING_POLICY,
            "note": "High-impact actions still require separate human approval."}

@app.get("/api/system/learning-policy")
def learning_policy(authorization: str | None = Header(default=None)):
    authorize(authorization)
    state = get_mode()
    profile = LEARNING_POLICY["si"] if state.si_enabled else LEARNING_POLICY["standard"]
    return {"learning_enabled": True, "active_mode": state.mode,
            "active_profile": profile, "policy": LEARNING_POLICY}


@app.get("/api/system/action-policy/{action}")
def action_policy(action: str, authorization: str | None = Header(default=None)):
    authorize(authorization)
    return {"action": action, "requires_human_confirmation": action_requires_confirmation(action),
            "mode": get_mode().mode}


@app.post("/api/research/crawl")
async def crawl(req: URLRequest, authorization: str | None = Header(default=None)):
    authorize(authorization)
    html, final_url = await fetch_html(str(req.url))
    soup = BeautifulSoup(html, "html.parser")
    for node in soup(["script", "style", "noscript", "svg"]):
        node.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    text = re.sub(r"\\n{3,}", "\\n\\n", soup.get_text("\\n", strip=True))
    links = []
    for a in soup.select("a[href]")[:max(0, min(req.max_links, 100))]:
        href = urljoin(final_url, a.get("href", ""))
        if urlparse(href).scheme in ("http", "https"):
            links.append({"title": a.get_text(" ", strip=True)[:200], "url": href})
    risk = assess_untrusted_content(text[:200000])
    record = save_record({"kind": "web", "url": final_url, "title": title,
                          "text": text[:200000], "links": links, "review_status": "pending",
                          "security_risk": risk.risk, "security_flags": risk.flags})
    return {"title": title, "url": final_url, "text": text[:200000], "links": links,
            "untrusted_content": wrap_as_untrusted(text[:200000], final_url),
            "security": {"risk": risk.risk, "flags": risk.flags, "requires_review": risk.requires_review},
            "source_id": record["captured_at"], "review_status": "pending"}

@app.post("/api/research/browser")
async def browser_read(req: URLRequest, authorization: str | None = Header(default=None)):
    authorize(authorization)
    url = check_public_url(str(req.url))
    # Playwright opens a real Chromium page and waits for client-rendered content.
    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=os.getenv("BROWSER_HEADLESS", "true").lower() == "true")
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=int(TIMEOUT * 1000))
            await page.wait_for_timeout(1200)
            title = await page.title()
            text = await page.locator("body").inner_text(timeout=8000)
            links = await page.locator("a[href]").evaluate_all(
                "(els, n) => els.slice(0,n).map(a => ({title:(a.innerText||a.getAttribute('aria-label')||'').trim().slice(0,200),url:a.href}))",
                max(0, min(req.max_links, 100)))
            final_url = page.url
            await browser.close()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502, f"Browser read failed: {type(e).__name__}")
    risk = assess_untrusted_content(text[:200000])
    record = save_record({"kind": "browser", "url": final_url, "title": title,
                          "text": text[:200000], "links": links, "review_status": "pending",
                          "security_risk": risk.risk, "security_flags": risk.flags})
    return {"title": title, "url": final_url, "text": text[:200000], "links": links,
            "untrusted_content": wrap_as_untrusted(text[:200000], final_url),
            "security": {"risk": risk.risk, "flags": risk.flags, "requires_review": risk.requires_review},
            "source_id": record["captured_at"], "review_status": "pending"}

@app.get("/api/research/papers")
async def papers(q: str = Query(min_length=2, max_length=300), per_page: int = 10,
                 authorization: str | None = Header(default=None)):
    authorize(authorization)
    per_page = max(1, min(per_page, 25))
    params = {"search": q, "per_page": per_page, "select": "id,doi,title,publication_year,authorships,primary_location,open_access"}
    key = os.getenv("OPENALEX_API_KEY")
    if key:
        params["api_key"] = key
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        r = await client.get("https://api.openalex.org/works", params=params,
                             headers={"User-Agent": USER_AGENT})
    if r.status_code != 200:
        raise HTTPException(502, "OpenAlex paper search failed")
    payload = r.json()
    results = []
    for w in payload.get("results", []):
        results.append({"id": w.get("id"), "doi": w.get("doi"), "title": w.get("title"),
                        "year": w.get("publication_year"), "open_access": w.get("open_access"),
                        "landing_page": (w.get("primary_location") or {}).get("landing_page_url")})
    return {"query": q, "count": payload.get("meta", {}).get("count"), "results": results,
            "provider": "OpenAlex"}

@app.post("/api/research/ingest")
async def ingest(file: UploadFile = File(...), authorization: str | None = Header(default=None)):
    authorize(authorization)
    name = Path(file.filename or "upload").name
    suffix = Path(name).suffix.lower()
    if suffix not in {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt", ".md"}:
        raise HTTPException(415, "Supported formats: PDF, PNG, JPG, WEBP, TXT, MD")
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File too large")
    extracted = ""
    if suffix == ".pdf":
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(data))
        extracted = "\\n".join(page.extract_text() or "" for page in reader.pages)
    elif suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        try:
            import io
            from PIL import Image
            import pytesseract
            extracted = pytesseract.image_to_string(Image.open(io.BytesIO(data)))
        except Exception:
            raise HTTPException(501, "Image OCR requires Pillow, pytesseract and system Tesseract")
    else:
        extracted = data.decode("utf-8", errors="replace")
    record = save_record({"kind": "upload", "filename": name, "text": extracted[:200000],
                          "review_status": "pending"})
    return {"filename": name, "characters_extracted": len(extracted),
            "source_id": record["captured_at"], "review_status": "pending"}

@app.get("/api/research/sources")
def sources(authorization: str | None = Header(default=None)):
    authorize(authorization)
    if not SOURCES_FILE.exists():
        return {"count": 0, "items": []}
    items = []
    for line in SOURCES_FILE.read_text(encoding="utf-8").splitlines()[-200:]:
        try:
            row = json.loads(line)
            row.pop("text", None)
            items.append(row)
        except json.JSONDecodeError:
            continue
    return {"count": len(items), "items": items}
