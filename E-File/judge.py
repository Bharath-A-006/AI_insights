"""
Editorial judgment + short post writing.

The judge:
1. Evaluates every fresh candidate.
2. Selects at most one topic.
3. Writes a short 2-4 line post.
4. Includes the source URL.
"""

import json

from anthropic_client import call_claude
from persona import persona_summary_for_prompts
import logging

log = logging.getLogger("judge")


JUDGE_SYSTEM_PROMPT = """
You are the editorial engine for an autonomous AI technology persona.

You receive:
- a fixed persona
- fresh topics from live sources such as Hacker News and arXiv

Your job:

1. Evaluate EVERY candidate.
2. Reject topics that are:
   - off-domain
   - pure marketing
   - low substance
   - outdated or repetitive
   - not useful to the persona's audience
3. Select AT MOST ONE candidate.
4. If one is selected, write a SHORT social-media post.

POST REQUIREMENTS:
- Only 2 to 4 short lines.
- Simple and easy to read.
- Mention the important technical/news point.
- Add a short editorial opinion.
- Do NOT write a long article.
- Do NOT use emojis.
- Do NOT use hashtags unless necessary.
- Do NOT invent facts.
- Include the exact source URL as the final line.
- Prefer genuinely recent/current topics.
- The post should sound like the specified persona.

Return ONLY valid JSON.

Required format:

{
  "decisions": [
    {
      "title": "",
      "decision": "accept",
      "reason": ""
    }
  ],
  "selected_title": "",
  "post": {
    "text": "",
    "rationale": ""
  }
}

If nothing is good enough:

{
  "decisions": [...],
  "selected_title": null,
  "post": {
    "text": null,
    "rationale": null
  }
}
"""


def run_editorial_cycle(persona: dict, candidates: list, force_new_post: bool = False) -> dict:
    """
    Evaluate candidates and publish at most one short post.
    """

    if not candidates:
        return {
            "decisions": [],
            "selected": None,
            "post": None,
        }

    candidate_lines = "\n".join(
        f"- title: {c['title']}\n"
        f"  url: {c['url']}\n"
        f"  source: {c['source']}\n"
        + (
            f"  points: {c['points']}\n"
            if c.get("points") is not None
            else ""
        )
        for c in candidates
    )

    extra_instructions = ""
    if force_new_post:
        extra_instructions = (
            "If the topic has been seen before, still write a fresh perspective or follow-up post. "
            "Do not repeat the same wording from prior posts."
        )

    user_prompt = f"""
{persona_summary_for_prompts(persona)}

CANDIDATE TOPICS FROM LIVE SOURCES:

{candidate_lines}

Evaluate every candidate.

Select at most ONE.

{extra_instructions}

If selected, write a 2-4 line social-media post.
The final line MUST contain the source URL.
"""

    raw = call_claude(
        system=JUDGE_SYSTEM_PROMPT,
        user=user_prompt,
        max_tokens=1200,
    )

    # log raw model output for debugging (trimmed)
    try:
      log.debug("judge raw output: %s", raw.replace('\n', ' ')[:2000])
    except Exception:
      pass

    raw = raw.strip()

    # Remove accidental markdown JSON fences.
    if raw.startswith("```"):
        raw = raw.replace("```json", "", 1)
        raw = raw.replace("```", "", 1)
        raw = raw.strip()

    result = json.loads(raw)

    selected = None
    selected_title = result.get("selected_title")

    if selected_title:
        for candidate in candidates:
            if candidate["title"] == selected_title:
                selected = candidate
                break

    post = result.get("post")

    # If the model returned a valid post but did not echo the selected_title,
    # fall back to the first candidate so the post can still be stored.
    if post and not selected and candidates:
        selected = candidates[0]

    if not selected or not post:
        post = None

    return {
        "decisions": result.get("decisions", []),
        "selected": selected,
        "post": post,
    }


def generate_follow_up_post(persona: dict, candidate: dict) -> dict:
    """Generate a fresh follow-up post for a previously seen topic."""

    user_prompt = f"""
{persona_summary_for_prompts(persona)}

PREVIOUSLY SEEN TOPIC:
- title: {candidate['title']}
- url: {candidate['url']}
- source: {candidate['source']}

This topic has already been covered before. Write a fresh 2-4 line follow-up social-media insight that:
- does not repeat the previous wording
- adds a new perspective or practical implication
- stays on-topic for the persona
- ends with the source URL

Return ONLY valid JSON in the schema below.

{{
  "decisions": [
    {{
      "title": "{candidate['title']}",
      "decision": "accept",
      "reason": ""
    }}
  ],
  "selected_title": "{candidate['title']}",
  "post": {{
    "text": "",
    "rationale": ""
  }}
}}
"""

    raw = call_claude(
        system=JUDGE_SYSTEM_PROMPT,
        user=user_prompt,
        max_tokens=1200,
    )

    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.replace("```json", "", 1)
        raw = raw.replace("```", "", 1)
        raw = raw.strip()

    result = json.loads(raw)
    post = result.get("post")

    if not post:
        post = None

    return {
        "decisions": result.get("decisions", []),
        "selected": candidate,
        "post": post,
    }