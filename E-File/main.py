import json
import logging
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from fastapi.responses import StreamingResponse

from dotenv import load_dotenv

import push

import memory
import agent as agent_module
import scheduler
from persona import generate_persona

# Auto-load the API key / config from the project's .env file.
load_dotenv(Path(__file__).resolve().parent / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

log = logging.getLogger("main")

# Built-in persona used for fully automatic startup. If the persona LLM call is
# available it is preferred, but we never block or fail the server boot on it.
DEFAULT_PERSONA = {
    "name": "CYRA",
    "domain": "AI Security",
    "role_title": "AI Security Researcher",
    "bio": "Autonomous analyst focused on the security implications of emerging AI systems and the people building them.",
    "voice_traits": ["concise", "analytical", "security-first", "no-nonsense"],
    "core_interests": [
        "AI security risks",
        "adversarial robustness",
        "model governance",
        "tool safety",
        "prompt injection defenses",
    ],
    "editorial_standards": [
        "technical relevance",
        "novelty or high practical impact",
        "evidence-backed claims",
        "clear security implications",
    ],
    "reject_criteria": [
        "pure marketing statements",
        "rehashed summaries with no substance",
        "outdated or overhyped claims",
        "irrelevant product fluff",
    ],
    "writing_rules": [
        "no emojis",
        "keep it short and direct",
        "name exact techniques or risks",
        "one idea per sentence",
    ],
}


def _ensure_agent() -> str:
    """Return the agent to publish with, creating a default CYRA agent if none
    exists yet. Safe to call at startup and from the /start endpoint."""
    agent_ids = memory.list_agent_ids()
    if agent_ids:
        return agent_ids[0]

    persona = DEFAULT_PERSONA
    try:
        persona = generate_persona("CYRA", "AI Security")
        persona.setdefault("name", "CYRA")
        persona.setdefault("domain", "AI Security")
    except Exception:
        log.exception("persona generation failed; using built-in default persona")

    agent_id = memory.create_agent("CYRA", "AI Security", persona)
    log.info("auto-created agent id=%s (name=CYRA, domain=AI Security)", agent_id)
    return agent_id


def run_one_cycle(agent_id: str):
    try:
        agent_module.run_cycle(agent_id)
    except Exception:
        log.exception("cycle failed for agent_id=%s", agent_id)


def _run_first_cycle(agent_id: str):
    """Fire one publish cycle in the background so the feed isn't empty."""
    threading.Thread(
        target=run_one_cycle,
        args=(agent_id,),
        daemon=True,
        name=f"cycle-{agent_id[:8]}",
    ).start()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize persistence and leave the agent idle until a browser session
    # explicitly starts it. This keeps the lifecycle tied to page open/close.
    memory.init_db()
    yield


app = FastAPI(title="Autonomous AI Persona Agent", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class InitRequest(BaseModel):
    persona: dict


class InitResponse(BaseModel):
    agentId: str
    name: str
    domain: str
    persona: dict


@app.post("/api/agent/init")
def init_agent(req: InitRequest):
    persona = req.persona or {}
    name = persona.get("name") or "CYRA"
    domain = persona.get("domain") or "AI Security"

    generated = generate_persona(name, domain)
    generated["name"] = name
    generated["domain"] = domain

    agent_id = memory.create_agent(name, domain, generated)

    # fire an immediate first cycle in the background so the feed isn't empty
    def run_first():
        try:
            agent_module.run_cycle(agent_id)
        except Exception:
            log.exception("first cycle failed for agent_id=%s", agent_id)

    threading.Thread(target=run_first, daemon=True).start()

    # arm the recurring job for the active session
    scheduler.start_agent_session(agent_id, "init")

    return {
        "agentId": agent_id,
        "name": name,
        "domain": domain,
        "persona": generated,
    }


@app.get("/api/agent/feed")
def agent_feed(agentId: str = Query(...)):
    agent_row = memory.get_agent(agentId)
    if not agent_row:
        raise HTTPException(status_code=404, detail="Agent not found")

    posts = memory.get_posts(agentId)
    return {"agentId": agentId, "posts": posts}


@app.get("/api/agent/stream")
async def agent_stream(agentId: str = Query(...)):
    async def event_generator():
        async for data in push.subscribe(agentId):
            try:
                yield f"data: {json.dumps(data)}\n\n"
            except Exception:
                continue

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/api/agent/status")
def agent_status():
    """Report whether the autonomous process is running and publishing."""
    agent_ids = memory.list_agent_ids()
    if not agent_ids:
        return {"running": False, "agentId": None, "postCount": 0}

    agent_id = agent_ids[0]
    agent_row = memory.get_agent(agent_id)
    posts = memory.get_posts(agent_id)
    return {
        "running": scheduler.is_agent_active(agent_id),
        "agentId": agent_id,
        "name": (agent_row or {}).get("name", ""),
        "domain": (agent_row or {}).get("domain", ""),
        "postCount": len(posts),
        "seenCount": memory.get_seen_count(agent_id),
        "rejectedCount": memory.get_rejected_count(agent_id),
    }


@app.post("/api/agent/start")
async def start_agent(request: Request):
    """Start the autonomous publishing process for the current browser session."""
    payload = {}
    try:
        payload = await request.json()
    except Exception:
        payload = {}

    agent_id = payload.get("agentId") or _ensure_agent()
    session_id = payload.get("sessionId") or payload.get("session_id") or "default"
    scheduler.start_agent_session(agent_id, session_id)
    _run_first_cycle(agent_id)
    log.info("start requested for agent_id=%s session_id=%s", agent_id, session_id)
    return {"agentId": agent_id, "status": "running", "running": True}


@app.post("/api/agent/stop")
async def stop_agent(request: Request):
    """Stop the autonomous publishing process for the current browser session."""
    payload = {}
    try:
        payload = await request.json()
    except Exception:
        payload = {}

    agent_id = payload.get("agentId") or memory.list_agent_ids()[0] if memory.list_agent_ids() else None
    session_id = payload.get("sessionId") or payload.get("session_id")
    if agent_id:
        scheduler.stop_agent_session(agent_id, session_id)
        log.info("stop requested for agent_id=%s session_id=%s", agent_id, session_id)
        return {"agentId": agent_id, "status": "stopped", "running": False}

    return {"status": "stopped", "running": False}


# Serve the frontend static files. Mounted last so it doesn't shadow the
# /api/* routes above (StaticFiles only supports GET/HEAD, so mounting it
# at "/" before the API routes were declared caused every /api/* request to
# 404/405 - Starlette matches routes in registration order).
frontend_dir = Path(__file__).parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
