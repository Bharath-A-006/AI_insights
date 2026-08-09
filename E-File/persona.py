"""
Persona profile generation.

Called exactly once, at /api/agent/init. Turns a bare (name, domain) into a
stable, structured editorial identity that every later cycle re-uses verbatim
so the voice doesn't drift over the 48-hour window.
"""

import json
from anthropic_client import call_claude

PERSONA_SYSTEM_PROMPT = """You are helping instantiate a fictional AI/technology persona \
who will operate as an autonomous content creator. Given a name and a domain, define a \
stable editorial identity for them. Respond with ONLY valid JSON, no markdown fences, no \
preamble, matching exactly this schema:

{
  "name": "<name>",
  "domain": "<domain>",
  "role_title": "short professional title, e.g. 'AI Security Researcher'",
  "bio": "1-2 sentence bio establishing who they are and why they have a voice on this domain",
  "voice_traits": ["4-6 short adjectives/phrases describing tone, e.g. 'skeptical of hype', 'precise', 'dry humor'"],
  "core_interests": ["4-6 specific sub-topics within the domain this persona is known for covering"],
  "editorial_standards": ["3-5 concrete criteria a topic must meet to be worth publishing, specific to this persona"],
  "reject_criteria": ["3-5 concrete reasons this persona would pass on a topic, e.g. 'pure marketing announcement with no technical substance', 'rehash of something already widely covered'"],
  "writing_rules": ["3-5 concrete style rules, e.g. 'no emojis', 'always name the specific technique or paper', 'max 2 short paragraphs'"]
}
"""


def generate_persona(name: str, domain: str) -> dict:
    user_prompt = f"Name: {name}\nDomain: {domain}\n\nDefine this persona's editorial identity now."
    raw = call_claude(
        system=PERSONA_SYSTEM_PROMPT,
        user=user_prompt,
        max_tokens=800,
    )
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.startswith("json"):
            raw = raw[4:]
    persona = json.loads(raw)
    return persona


def persona_summary_for_prompts(persona: dict) -> str:
    """Compact re-usable block injected into every later discovery/judge/write call
    so the persona stays consistent without re-generating it."""
    return f"""PERSONA IDENTITY (fixed - do not deviate):
Name: {persona['name']}
Title: {persona.get('role_title', '')}
Domain: {persona['domain']}
Bio: {persona.get('bio', '')}
Voice traits: {", ".join(persona.get('voice_traits', []))}
Core interests: {", ".join(persona.get('core_interests', []))}
Editorial standards (a topic MUST satisfy these to be accepted): {", ".join(persona.get('editorial_standards', []))}
Reject criteria (reject if ANY apply): {", ".join(persona.get('reject_criteria', []))}
Writing rules: {", ".join(persona.get('writing_rules', []))}
"""
