"""
Gemini API wrapper.
Reads GEMINI_API_KEY from the environment (auto-loaded from the project's
.env file). If no key is present, fallback content is generated locally for
development.
"""

import json
import logging
import os
import re
import time
from pathlib import Path

from dotenv import load_dotenv

# Load the API key from .env next to this file so it's available without
# manually exporting an environment variable.
load_dotenv(Path(__file__).resolve().parent / ".env")

MODEL = "gemini-3.5-flash"

log = logging.getLogger("anthropic_client")
_client = None


def _get_client():
    global _client

    if _client is None:
        api_key = os.environ.get("GEMINI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Set it before starting the server."
            )

        try:
            from google import genai
        except Exception as e:
            raise RuntimeError(
                "google.genai package is required when GEMINI_API_KEY is set"
            ) from e

        _client = genai.Client(api_key=api_key)

    return _client


def _local_fallback(system: str, user: str) -> str:
    if "Define this persona's editorial identity now." in user:
        name_match = re.search(r"Name:\s*(.+)", user)
        domain_match = re.search(r"Domain:\s*(.+)", user)
        name = name_match.group(1).strip() if name_match else "CYRA"
        domain = domain_match.group(1).strip() if domain_match else "AI Security"

        persona = {
            "name": name,
            "domain": domain,
            "role_title": f"{domain} Researcher",
            "bio": f"A focus on practical and security-minded analysis in {domain}.",
            "voice_traits": [
                "concise",
                "analytical",
                "security-first",
                "no-nonsense",
            ],
            "core_interests": [
                f"{domain} risks",
                "adversarial robustness",
                "model governance",
                "tool safety",
            ],
            "editorial_standards": [
                "technical relevance",
                "novelty or high practical impact",
                "evidence-backed claims",
                "clear security implications",
            ],
            "reject_criteria": [
                "pure marketing announcements",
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
        return json.dumps(persona)

    if "Evaluate every candidate." in user or "This topic has already been covered before." in user:
        candidate_pattern = r"- title: (.*?)\n\s+url: (.*?)\n\s+source: (.*?)\n(?:\s+points: (.*?)\n)?"
        matches = re.findall(candidate_pattern, user, flags=re.DOTALL)
        if not matches:
            return json.dumps({
                "decisions": [],
                "selected_title": None,
                "post": {"text": None, "rationale": None},
            })

        title, url, source, _ = matches[0]
        text = (
            f"{title} — this is a timely security-relevant update from {source}. "
            f"Read more at {url}."
        )
        if "already been covered" in user:
            text = (
                f"Following up on {title}, the latest angle is the security and governance impact from {source}. "
                f"Read more at {url}."
            )
        rationale = (
            "The topic is concise, relevant to the persona's domain, and has clear security implications."
        )
        return json.dumps({
            "decisions": [
                {
                    "title": title,
                    "decision": "accept",
                    "reason": "Most relevant and timely candidate.",
                }
            ],
            "selected_title": title,
            "post": {"text": text, "rationale": rationale},
        })

    return json.dumps({})


def call_claude(
    system: str,
    user: str,
    max_tokens: int = 1000,
    retries: int = 2
) -> str:

    try:
        client = _get_client()
    except RuntimeError as e:
        if "GEMINI_API_KEY is not set" in str(e):
            log.warning("GEMINI_API_KEY missing, using local fallback for model calls")
            raw = _local_fallback(system, user)
            log.debug("local fallback output: %s", raw.replace('\n', ' ')[:1200])
            return raw
        raise

    prompt = f"""
SYSTEM INSTRUCTIONS:
{system}

USER REQUEST:
{user}
"""

    last_err = None

    for attempt in range(retries + 1):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
            )
            log.debug("remote model response (trim): %s", getattr(response, 'text', '')[:1200])
            return response.text

        except Exception as e:
            last_err = e
            time.sleep(1.5 * (attempt + 1))

    raise last_err