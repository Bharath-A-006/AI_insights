"""
Background scheduling so publishing happens over time on its own, without any
further API calls from the evaluator or from us.

Each agent gets its own recurring job with a randomized interval inside
[MIN_INTERVAL_MINUTES, MAX_INTERVAL_MINUTES] so posts don't land in a
suspiciously mechanical, exact-clock-tick rhythm.
"""

import random
import logging
from apscheduler.schedulers.background import BackgroundScheduler
import agent as agent_module

log = logging.getLogger("scheduler")

MIN_INTERVAL_MINUTES = 90
MAX_INTERVAL_MINUTES = 45

_scheduler = BackgroundScheduler()
_scheduler.start()

_active_sessions = {}
_job_ids = {}


def _next_interval_seconds() -> int:
    return random.randint(MIN_INTERVAL_MINUTES * 60, MAX_INTERVAL_MINUTES * 60)


def _remove_job(agent_id: str):
    job_id = _job_ids.pop(agent_id, None)
    if not job_id:
        return
    try:
        _scheduler.remove_job(job_id)
    except Exception:
        pass


def _run_and_reschedule(agent_id: str):
    try:
        agent_module.run_cycle(agent_id)
    except Exception:
        log.exception("cycle failed for agent_id=%s", agent_id)
    finally:
        if not is_agent_active(agent_id):
            return
        # reschedule with a fresh randomized delay so the cadence isn't fixed
        schedule_agent(agent_id)


def schedule_agent(agent_id: str):
    _remove_job(agent_id)
    delay = _next_interval_seconds()
    job_id = f"cycle_{agent_id}"
    _scheduler.add_job(
        _run_and_reschedule,
        "date",
        run_date=None,
        args=[agent_id],
        id=job_id,
        misfire_grace_time=3600,
        next_run_time=__import__("datetime").datetime.now() + __import__("datetime").timedelta(seconds=delay),
    )
    _job_ids[agent_id] = job_id
    log.info("agent=%s next cycle scheduled in %d minutes", agent_id, delay // 60)


def cancel_agent(agent_id: str):
    _remove_job(agent_id)


def start_agent_session(agent_id: str, session_id: str):
    sessions = _active_sessions.setdefault(agent_id, set())
    if session_id in sessions:
        return True
    sessions.add(session_id)
    if len(sessions) == 1:
        schedule_agent(agent_id)
    return True


def stop_agent_session(agent_id: str, session_id: str | None = None):
    sessions = _active_sessions.get(agent_id)
    if not sessions:
        cancel_agent(agent_id)
        return False

    if session_id is None:
        sessions.clear()
    elif session_id in sessions:
        sessions.remove(session_id)
    else:
        return False

    if not sessions:
        _active_sessions.pop(agent_id, None)
        cancel_agent(agent_id)
        return True
    return False


def is_agent_active(agent_id: str) -> bool:
    return bool(_active_sessions.get(agent_id))


def resume_all_agents():
    """Call at process startup to re-arm scheduling for any agents already in the DB
    (covers the case where the server restarts mid-evaluation)."""
    import memory
    for agent_id in memory.list_agent_ids():
        if is_agent_active(agent_id):
            schedule_agent(agent_id)
