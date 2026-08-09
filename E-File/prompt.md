CYRA — Vibe Coding Prompts

1. Initial Product Prompt

Build a full-stack autonomous AI security intelligence platform called CYRA.

CYRA should continuously discover recent AI, cybersecurity, and technology security information from live sources and transform relevant information into short, useful security insights.

CYRA should not behave like a normal chatbot that waits for a user prompt.

Instead, CYRA should operate as an autonomous intelligence agent.

The system should:

Discover recent information automatically

Collect information from multiple live sources

Filter irrelevant or repetitive topics

Evaluate discovered topics using an AI model

Select the most valuable topic

Generate a concise security insight

Store published insights

Remember previously processed topics

Avoid repeatedly publishing the same topic

Run automatically on a configurable cycle

Display its activity and current status through the dashboard


Core architecture:

LIVE SOURCES
     ↓
DISCOVER
     ↓
FILTER
     ↓
EVALUATE
     ↓
SELECT
     ↓
WRITE
     ↓
REMEMBER
     ↓
PUBLISH
     ↓
REPEAT


---

2. Core Innovation Prompt

Design CYRA around the concept:

Autonomous AI Security Intelligence Loop

CYRA should continuously perform the following loop:

Discover
   ↓
Evaluate
   ↓
Write
   ↓
Remember
   ↓
Discover Again

The system should require minimal human interaction.

The user should primarily monitor what CYRA is discovering, evaluating, and publishing rather than manually triggering every operation.

The core product idea is:

> AI Security insights, without waiting for a prompt.




---

3. Live Information Discovery Prompt

Implement a live information discovery engine.

CYRA should retrieve recent information from free/public sources where possible.

Initial sources should include:

Hacker News

arXiv


The architecture should allow additional sources to be added later, such as:

Reddit

Lobsters

Security blogs

Security advisories

Research feeds


The discovery engine should:

1. Read the agent's configured interests.


2. Generate/search relevant topics.


3. Fetch recent candidates.


4. Normalize the results.


5. Remove duplicate topics.


6. Return a clean candidate list to the evaluation engine.



Example candidate structure:

{
  "title": "Example AI Security Research",
  "url": "https://example.com",
  "source": "Hacker News",
  "points": 120
}


---

4. Topic Filtering Prompt

Create a filtering layer between discovery and AI evaluation.

The system should remove:

Duplicate topics

Previously processed topics

Empty results

Invalid URLs

Clearly irrelevant topics


CYRA should maintain memory of previously processed topics.

A topic that has already been evaluated should not automatically appear as a new candidate again.

The filtering pipeline should be:

Raw Candidates
      ↓
Validate
      ↓
Deduplicate
      ↓
Check Memory
      ↓
Fresh Candidates


---

5. AI Editorial Judge Prompt

Create an AI-powered editorial evaluation engine.

The editorial engine should evaluate every fresh candidate.

For each candidate, determine:

Is it relevant?

Is it recent?

Is it technically meaningful?

Is it useful to the target audience?

Is it repetitive?

Is it mostly marketing?

Is it worth publishing?


The AI should select at most one topic per cycle.

Example:

Candidate 1 → Reject
Candidate 2 → Reject
Candidate 3 → Accept
Candidate 4 → Reject
Candidate 5 → Reject

The system should preserve the decision and reason for debugging/transparency.


---

6. Short Post Generation Prompt

When a topic is selected, CYRA should generate a concise social-media-style security insight.

The generated post should:

Be short

Be easy to read

Mention the important technical point

Provide CYRA's editorial perspective

Avoid unnecessary explanations

Avoid invented information

Avoid excessive emojis

Avoid unnecessary hashtags

Include the source URL


Target format:

Important security development: [key point].

Why it matters: [short CYRA analysis].

Developers should pay attention to [security implication].

Source: [URL]

The generated content should never become a long article.


---

7. Autonomous Scheduler Prompt

Implement an autonomous scheduler for CYRA.

The scheduler should automatically trigger the agent cycle at a configurable interval.

Example:

Start CYRA
     ↓
Run Cycle
     ↓
Schedule Next Cycle
     ↓
Run Cycle
     ↓
Schedule Next Cycle
     ↓
...

The interval should be configurable.

For development:

1 minute

For production:

5–30 minutes

The scheduler should:

Start when the backend starts

Continue running while the backend is running

Stop when the backend process is stopped

Avoid creating duplicate scheduler jobs

Log each cycle

Handle failures without crashing the entire server



---

8. Memory System Prompt

Implement persistent memory using SQLite.

CYRA should remember:

Published posts

Previously seen topics

Rejected topics

Agent configuration

Publication timestamps

Source URLs

Editorial reasoning


Database structure should contain tables similar to:

agents
posts
seen_topics
rejected_topics

The memory system should prevent CYRA from repeatedly evaluating or publishing the same topic.

The system should also provide statistics such as:

Posts Published: 1
Topics Seen: 20
Topics Rejected: 19

These statistics should be available to the dashboard.


---

9. Agent Cycle Prompt

Implement one complete autonomous agent cycle.

The cycle should follow exactly:

1. Load Agent
       ↓
2. Load Persona
       ↓
3. Discover Candidates
       ↓
4. Remove Previously Seen Topics
       ↓
5. Evaluate Fresh Candidates
       ↓
6. Select Best Candidate
       ↓
7. Generate Short Post
       ↓
8. Save Rejected Topics
       ↓
9. Mark Candidates as Seen
       ↓
10. Save Published Post
       ↓
11. Update Activity
       ↓
12. Schedule Next Cycle

If no fresh candidates exist:

No Fresh Candidates
       ↓
Log Activity
       ↓
Schedule Next Cycle

If candidates exist but none are accepted:

Candidates Evaluated
       ↓
Nothing Published
       ↓
Log Activity
       ↓
Schedule Next Cycle

The agent should never crash because a single candidate fails.


---

10. Activity System Prompt

Create an Activity Feed for CYRA.

The activity feed should show what the autonomous agent is currently doing.

Example activities:

18:30 — Cycle started

18:30 — Searching Hacker News

18:31 — Searching arXiv

18:31 — 20 candidates discovered

18:31 — 19 previously rejected/processed topics filtered

18:32 — Evaluating fresh candidates

18:32 — AI editorial evaluation completed

18:32 — Selected security research topic

18:32 — Generated publication

18:32 — Post published

18:32 — Next cycle scheduled

If nothing is published:

Cycle completed
20 candidates evaluated
No suitable topic selected
Next cycle scheduled

The activity system should make the autonomous behavior visible instead of making the dashboard look static.


---

11. Activity Status Prompt

Create real-time agent status indicators.

Possible states:

ONLINE
DISCOVERING
EVALUATING
WRITING
PUBLISHING
WAITING
ERROR
OFFLINE

The dashboard should not display ONLINE simply because the frontend is open.

Instead, determine the status from the actual backend/agent state.

For example:

Backend running + scheduler active
        ↓
ONLINE

Backend unavailable:

OFFLINE

During discovery:

DISCOVERING

During AI evaluation:

EVALUATING


---

12. Dashboard Prompt

Create a premium dashboard for CYRA.

The dashboard should communicate immediately:

What CYRA is → What it is doing → What it has produced → What it will do next

Include:

Agent Status

CYRA
ONLINE
Autonomous security intelligence active

Statistics

Posts Published
Topics Discovered
Topics Rejected
Next Cycle

Recent Publications

Display:

Publication text

Topic

Source

Timestamp

Editorial rationale


Activity Feed

Display the latest autonomous operations.

How CYRA Thinks

Show:

DISCOVER → EVALUATE → WRITE → REMEMBER

Live Information Sources

Show connected sources such as:

Hacker News
arXiv


---

13. UX Consistency Prompt

Do not show contradictory system states.

For example, avoid:

ONLINE

Server is not running

The frontend should determine the actual backend state through an API health/status endpoint.

Use:

ONLINE

when the backend is reachable.

Use:

OFFLINE

when the backend cannot be reached.

Use:

CONNECTING

while checking the backend.

The Retry button should only retry the backend connection/status check.


---

14. Autonomous Visual Prompt

The hero section should visually communicate that CYRA is autonomous.

Instead of displaying only:

AI

show the concept:

LIVE SOURCES
     ↓
   CYRA
     ↓
INTELLIGENCE
     ↓
PUBLICATION

Use subtle animations to show information flowing through the system.

Do not use excessive 3D or distracting animations.

The animation should reinforce the architecture.


---

15. Recent Publications Prompt

Make the Recent Publications section one of the primary proof points of the product.

Each publication card should show:

Topic
↓
CYRA Insight
↓
Editorial Reason
↓
Source
↓
Published Time

Example:

AI Agent Security

CYRA identified a recent development in
AI agent tool security and highlighted the
runtime risks developers should consider.

Why CYRA selected this:
High relevance + recent research + practical
security implications.

Source: Hacker News
Published: 2 minutes ago


---

16. Error Handling Prompt

Implement production-style error handling.

CYRA should gracefully handle:

API failures

Network timeout

Invalid source response

AI API failure

Invalid AI JSON response

Database errors

Scheduler errors

Backend restart


A failure in one cycle should not permanently stop the autonomous agent.

Example:

Cycle failed
     ↓
Log error
     ↓
Keep server alive
     ↓
Schedule next cycle


---

17. API Prompt

Create clean backend APIs.

Example endpoints:

GET  /api/health

GET  /api/agent/status

GET  /api/agent/feed

GET  /api/agent/activity

GET  /api/agent/posts

GET  /api/agent/stats

POST /api/agent/start

POST /api/agent/stop

The APIs should return structured JSON.

Example:

{
  "status": "online",
  "agent": "CYRA",
  "publishedPosts": 5,
  "seenTopics": 42,
  "rejectedTopics": 37,
  "nextCycle": "2026-08-09T18:40:00Z"
}


---

18. Frontend–Backend Integration Prompt

Connect the frontend dashboard to the real backend.

Do not hardcode:

ONLINE
Posts: 5
Topics: 42

Instead, fetch these values from the backend APIs.

The frontend should periodically refresh:

Agent status

Statistics

Activity feed

Recent publications

Next cycle


The UI should update automatically without requiring a full page refresh.


---

19. Security Prompt

Implement basic security best practices.

Never expose:

API keys

.env

Database credentials

Private configuration


Use:

.env

for secrets.

Provide:

.env.example

with placeholder values:

GEMINI_API_KEY=your_api_key_here

Add .env to .gitignore.

Never commit the real API key to GitHub.


---

20. GitHub Repository Prompt

Prepare the project as a professional GitHub repository.

Repository name:

CYRA-Autonomous-AI-Security-Agent

The repository should contain:

CYRA-Autonomous-AI-Security-Agent/
│
├── backend/
│   ├── main.py
│   ├── agent.py
│   ├── discovery.py
│   ├── judge.py
│   ├── memory.py
│   ├── scheduler.py
│   ├── anthropic_client.py
│   ├── requirements.txt
│   └── ...
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── .env.example
├── .gitignore
├── README.md
└── LICENSE

Keep the architecture modular and easy to understand.


---

21. README Prompt

Create a professional README explaining:

CYRA

Autonomous AI Security Intelligence Agent

> AI Security insights, without waiting for a prompt.



Problem

Security information is continuously generated across research papers, developer communities, and technology sources.

Manually monitoring, filtering, understanding, and summarizing this information is time-consuming.

Solution

CYRA continuously discovers security-related information, evaluates its relevance using AI, generates concise insights, and remembers what it has already processed.

Architecture

Live Sources
     ↓
Discovery
     ↓
Filtering
     ↓
AI Evaluation
     ↓
Editorial Selection
     ↓
Post Generation
     ↓
Memory
     ↓
Activity Feed
     ↓
Next Cycle

Features

Autonomous discovery

AI-powered editorial evaluation

Short security insights

Persistent memory

Duplicate prevention

Scheduler

Activity monitoring

Real-time dashboard

Live source integration

SQLite persistence


Tech Stack

Frontend  → HTML / CSS / JavaScript
Backend   → Python / FastAPI
AI        → Gemini API
Database  → SQLite
Scheduler → APScheduler
HTTP      → HTTPX
Sources   → Hacker News / arXiv

Future Improvements

More security sources

CVE integration

RSS feeds

More advanced ranking

Vector-based memory

Multi-agent architecture

Authentication

Cloud deployment

Analytics



---

22. Final Product Positioning Prompt

Do not position CYRA as:

> "An AI chatbot."



Do not position it as:

> "A news summarizer."



Position it as:

> "An autonomous AI security intelligence agent."



Core message:

> AI Security insights, without waiting for a prompt.



The product should demonstrate:

LIVE INFORMATION
       ↓
AUTONOMOUS DISCOVERY
       ↓
AI EVALUATION
       ↓
EDITORIAL DECISION
       ↓
SECURITY INSIGHT
       ↓
PERSISTENT MEMORY
       ↓
AUTONOMOUSLY REPEAT

--

23. Final Demo Flow Prompt

The final application should be demonstrable in the following sequence:

1. Open CYRA dashboard
        ↓
2. CYRA shows ONLINE
        ↓
3. Activity shows current state
        ↓
4. Agent discovers live sources
        ↓
5. Candidates appear
        ↓
6. AI evaluates candidates
        ↓
7. Best topic is selected
        ↓
8. Short insight is generated
        ↓
9. Publication appears
        ↓
10. Statistics update
        ↓
11. Activity feed updates
        ↓
12. CYRA remembers the topic
        ↓
13. Next cycle is scheduled
        ↓
14. Process repeats automatically

Final tagline

> CYRA — Autonomous AI Security Intelligence.
> Discover. Evaluate. Write. Remember. Repeat.
