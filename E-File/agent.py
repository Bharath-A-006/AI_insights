"""
One full autonomous cycle for a single agent:

  discover candidates -> drop ones already seen -> editorial judge (accept/reject) ->
  if something was accepted -> store post, mark everything considered as seen
  else -> mark rejected topics as seen, publish nothing this cycle

This is the function the scheduler calls on a timer, and also once immediately
at init so the feed isn't empty on the first evaluator check.
"""

import logging
import memory
import discovery
import judge

log = logging.getLogger("agent")


def run_cycle(agent_id: str):
    agent_row = memory.get_agent(agent_id)
    if not agent_row:
        log.warning("run_cycle called for unknown agent_id=%s", agent_id)
        return

    persona = agent_row["persona"]
    core_interests = persona.get("core_interests") or [persona["domain"]]

    raw_candidates = discovery.discover_candidates(core_interests)

    # drop anything this agent has already considered (published or rejected before)
    fresh = [c for c in raw_candidates if not memory.is_seen(agent_id, c["title"])]

    force_new_post = False
    if not fresh and raw_candidates:
        # nothing fresh is available yet; consider a republish on an existing topic
        candidate = raw_candidates[0]
        # avoid republishing the same candidate repeatedly in quick succession
        from datetime import datetime, timezone, timedelta

        recent_posts = memory.get_posts(agent_id)
        published_recently = False
        for p in recent_posts:
            try:
                if candidate.get("url") in (p.get("sources") or []):
                    created = datetime.fromisoformat(p["createdAt"].replace("Z", "+00:00"))
                    if datetime.now(timezone.utc) - created < timedelta(seconds=120):
                        published_recently = True
                        break
            except Exception:
                continue

        if published_recently:
            log.info("agent=%s candidate was published recently; skipping republish this cycle", agent_id)
            return

        log.info("agent=%s no fresh candidates, forcing republish on an existing topic", agent_id)
        fresh = [candidate]
        force_new_post = True

    if not fresh:
        log.info("agent=%s no candidates available this cycle", agent_id)
        return

    result = judge.run_editorial_cycle(persona, fresh, force_new_post=force_new_post)

    # every candidate the judge looked at is now "seen", accepted or not
    for c in fresh:
        memory.mark_seen(agent_id, c["title"])

    for d in result["decisions"]:
        if d.get("decision") == "reject":
            memory.add_rejected(agent_id, d.get("title", ""), d.get("reason", ""))

    if result["selected"] and result["post"] and result["post"].get("text"):
        post = result["post"]
        sources = [result["selected"]["url"]]
        stored = memory.add_post(
            agent_id=agent_id,
            text=post["text"],
            rationale=post["rationale"],
            sources=sources,
        )
        log.info("agent=%s published post id=%s title=%s", agent_id, stored["id"], result["selected"]["title"])
    else:
        log.info("agent=%s evaluated %d candidates, published nothing this cycle", agent_id, len(fresh))
