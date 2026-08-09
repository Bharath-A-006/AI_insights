import asyncio
import json
from typing import AsyncGenerator, Dict, Set

# Map agent_id -> set of asyncio.Queue subscribers
_subscribers: Dict[str, Set[asyncio.Queue]] = {}
_lock = asyncio.Lock()


async def subscribe(agent_id: str) -> AsyncGenerator[dict, None]:
    q: asyncio.Queue = asyncio.Queue()
    async with _lock:
        _subscribers.setdefault(agent_id, set()).add(q)
    try:
        while True:
            data = await q.get()
            yield data
    finally:
        async with _lock:
            s = _subscribers.get(agent_id)
            if s and q in s:
                s.remove(q)


def publish_sync(agent_id: str, data: dict):
    """Publish from synchronous contexts (e.g. memory.add_post).

    Uses the running event loop to put items into subscriber queues.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        # no running loop in this thread; try to get the default loop
        loop = asyncio.get_event_loop()

    subs = list(_subscribers.get(agent_id, set()))
    if not subs:
        return

    payload = data
    for q in subs:
        try:
            loop.call_soon_threadsafe(q.put_nowait, payload)
        except Exception:
            # ignore subscriber errors; they'll be cleaned up on next iteration
            continue
