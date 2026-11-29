# ⚽ FootyFlow AI — Football Short-Form Content Automation

An automated AI-powered video production platform engineered to research, script, voice, produce, audit, and distribute original football short-form media for:

- **YouTube Shorts** (9:16 vertical)
- **Instagram Reels** (9:16 vertical)
- **TikTok** (9:16 vertical)

---

## 🏗️ Architecture Overview

FootyFlow AI uses a **modular multi-agent architecture** built on top of a high-performance Python FastAPI backend, an interactive dark football-themed Streamlit dashboard, a local SQLite database, and local AI (Ollama-compatible) models.

```mermaid
flowchart TD
    subgraph Frontend["Frontend Layer"]
        Dashboard["Streamlit Control Room (Port 8501)"]
    end

    subgraph Backend["FastAPI Backend (Port 8000)"]
        API["FastAPI REST Endpoints (/api/v1)"]
        DB[(SQLite DB: footyflow.db)]
        Services["Services: Collector, NER, Fact Checker, Scriptwriter, Policy Filter, Ollama"]
    end

    subgraph Agents["Modular Agent Roster"]
        A1["1. Football Research Agent (OPERATIONAL - Phase 3)"]
        A2["2. Script Generation Agent (OPERATIONAL - Phase 4)"]
        A3["3. Voice Generation Agent (Placeholder - Phase 5)"]
        A4["4. Visual Generation Agent (Placeholder)"]
        A5["5. Video Production Agent (Placeholder)"]
        A6["6. Monetization Guardian (Placeholder)"]
        A7["7. Policy Intelligence Agent (OPERATIONAL - Phase 2)"]
        A8["8. Publishing Agent (Placeholder)"]
        A9["9. Analytics Agent (Placeholder)"]
    end

    Dashboard <--> API
    API <--> DB
    API <--> Services
    API <--> Agents
```

---

## 📂 Project Folder Structure

```text
Football content automation/
├── .env                              # Active local environment variables
├── .env.example                      # Documented configuration template
├── .gitignore                        # Git ignore rules (DB, temp media, logs, cache)
├── README.md                         # Architecture, installation, and usage guide
├── requirements.txt                  # Production dependencies
├── run_backend.py                    # Windows launcher for FastAPI backend
├── run_dashboard.py                  # Windows launcher for Streamlit dashboard
│
├── backend/                          # Core FastAPI Application
│   ├── __init__.py
│   ├── config.py                     # Pydantic Settings & environment loader
│   ├── database.py                   # SQLite engine, sessionmaker, schema init & migrations
│   ├── logging_config.py             # Unified system logger
│   ├── main.py                       # FastAPI app entrypoint, CORS, startup seeders
│   │
│   ├── models/                       # SQLAlchemy 2.0 Database Models
│   │   ├── __init__.py
│   │   ├── base.py                   # Declarative Base & TimestampMixin
│   │   ├── content.py                # Legacy content items & VideoJob
│   │   ├── policy.py                 # PolicySource, PolicySnapshot, PolicyChange, PolicyRule
│   │   ├── research.py               # ResearchCategoryConfig, ResearchSource, ResearchTopic
│   │   ├── script.py                 # Script, ScriptVersion (PHASE 4 OPERATIONAL)
│   │   └── system.py                 # AgentExecutionRecord, SystemLog
│   │
│   ├── schemas/                      # Pydantic V2 Request & Response Schemas
│   │   ├── __init__.py
│   │   ├── agent.py                  # AgentMetadata, AgentRunRequest, AgentRunResponse
│   │   ├── content.py                # TopicCreate, ContentItemCreate schemas
│   │   ├── health.py                 # HealthResponse, SystemInfoResponse schemas
│   │   ├── policy.py                 # PolicySourceResponse, PolicyRuleResponse, PolicyChangeResponse
│   │   ├── research.py               # ResearchTopicResponse, TopicDiscoverRequest, CategoryToggleRequest
│   │   └── script.py                 # ScriptResponse, ScriptGenerateRequest, ScriptStatusUpdateRequest
│   │
│   ├── agents/                       # Specialized Agent Implementations
│   │   ├── __init__.py               # Central AGENT_REGISTRY & lookup helpers
│   │   ├── base_agent.py             # Abstract BaseAgent class & AgentStatus enum
│   │   ├── policy_agent.py           # Policy Intelligence Agent (ACTIVE - Phase 2)
│   │   ├── research_agent.py         # Football Research Agent (ACTIVE - Phase 3)
│   │   ├── script_agent.py           # AI Scriptwriter Agent (ACTIVE - Phase 4)
│   │   ├── voice_agent.py            # Voice Generation Agent (Placeholder - Phase 5)
│   │   ├── visual_agent.py           # Visual Generation Agent (Placeholder)
│   │   ├── video_agent.py            # Video Production Agent (Placeholder)
│   │   ├── monetization_agent.py     # Monetization Guardian (Placeholder)
│   │   ├── publishing_agent.py       # Publishing Agent (Placeholder)
│   │   └── analytics_agent.py        # Analytics Agent (Placeholder)
│   │
│   ├── routers/                      # FastAPI Route Handlers
│   │   ├── __init__.py
│   │   ├── health.py                 # /api/v1/health & /api/v1/system/info
│   │   ├── agents.py                 # /api/v1/agents endpoints
│   │   ├── content.py                # /api/v1/content/topics & content items
│   │   ├── policy.py                 # /api/v1/policy/* endpoints (Phase 2)
│   │   ├── research.py               # /api/v1/research/* endpoints (Phase 3)
│   │   ├── scripts.py                # /api/v1/scripts/* endpoints (Phase 4)
│   │   └── settings.py               # /api/v1/settings
│   │
│   └── services/                     # External Integration & Domain Services
│       ├── __init__.py
│       ├── ffmpeg_service.py         # FFmpeg binary detector
│       ├── ollama_service.py         # Local Ollama connection & model inspector
│       ├── policy_registry.py        # Authoritative official platform policy URLs
│       ├── policy_crawler.py         # HTML text extractor with error & retry guards
│       ├── policy_diff.py            # Diff analyzer with critical keyword scoring
│       ├── policy_interpreter.py     # Ollama AI + heuristic creator rule extractor
│       ├── policy_scheduler.py       # Async concurrency lock for crawl jobs
│       ├── policy_service.py         # Policy database orchestrator
│       ├── research_registry.py      # 12 categories & reliable football journalism sources
│       ├── research_collector.py     # RSS/Atom parser with timeouts & sanitization
│       ├── entity_extractor.py       # Football NER for clubs, players, managers, competitions
│       ├── fact_checker.py           # Rumour classifier, claim extractor, multi-source verifier
│       ├── angle_generator.py        # AI 9:16 vertical video angle generator (Ollama + fallback)
│       ├── topic_scorer.py           # Transparent 6-factor interest scoring engine
│       ├── policy_filter.py          # Policy Intelligence topic screening & precaution generator
│       ├── research_service.py       # Master 10-step research workflow orchestrator
│       ├── script_validator.py       # Pacing, word counts, cliché filter & rumour validator
│       ├── script_templates.py       # High-retention vertical script templates & visual director
│       └── script_generator.py       # Master AI Scriptwriter generator & lifecycle orchestrator
│
├── dashboard/                        # Modern Streamlit Football-Themed UI
│   ├── __init__.py
│   ├── app.py                        # Streamlit main entrypoint & navigation router
│   ├── styles.py                     # Pitch-dark CSS (#0A0E14) with neon green (#00FF87)
│   ├── components.py                 # Reusable UI widgets & API client
│   └── pages/                        # 9 Navigation Sections
│       ├── __init__.py
│       ├── overview.py               # Command Center & agent pipeline overview
│       ├── policy.py                 # Policy Intelligence (PHASE 2 OPERATIONAL UI)
│       ├── research.py               # Football Research Agent (PHASE 3 OPERATIONAL UI)
│       ├── content_studio.py         # AI Scriptwriter Studio (PHASE 4 OPERATIONAL UI)
│       ├── video_production.py       # 9:16 vertical render preview & queue
│       ├── monetization.py           # Fair use checklist & copyright rules
│       ├── publishing.py             # Scheduling queue & n8n webhook setup
│       ├── analytics.py              # Retention curves & format benchmarks
│       └── settings.py               # Subsystem health & SQLite inspector
│
├── data/                             # SQLite persistence directory
│   ├── .gitkeep
│   └── footyflow.db                  # Local SQLite database
│
└── tests/                            # Automated Pytest Suite (54 Unit & Integration Tests)
    ├── __init__.py
    ├── conftest.py                   # Automatic test database fixture
    ├── test_agents.py                # Agent registry & placeholder execution tests
    ├── test_database.py              # SQLite CRUD & model tests
    ├── test_health.py                # Health endpoint tests
    ├── test_policy.py                # Phase 2 Policy Intelligence unit tests
    ├── test_audit_production.py      # Phase 2 audit & edge-case tests
    ├── test_research.py              # Phase 3 Football Research Agent tests
    └── test_scriptwriter.py          # Phase 4 AI Scriptwriter Agent tests
```

---

## 📝 Phase 4: AI Scriptwriter Agent

The **AI Scriptwriter Agent** transforms approved football research topics from Phase 3 into engaging, factually accurate, original vertical video scripts for YouTube Shorts, Instagram Reels, and TikTok.

### 1. Three Vertical Duration Options
Scripts are generated with strict word-count pacing calculated for natural speech (~145 words per minute / 2.4 words per second):
- **Short (30 seconds)**: ~65–75 words (ideal for rapid curiosities, statistical milestones, and breaking transfer buzz).
- **Medium (45 seconds)**: ~105–115 words (balanced narrative for tactical breakdowns and rivalry moments).
- **Long (60 seconds)**: ~140–155 words (in-depth player journeys and tactical masterclasses).

### 2. 6-Segment Narrative Structure
Every script strictly adheres to vertical retention architecture:
1. **Hook (0-3s, max 15 words)**: Arresting opening visual and spoken line that halts swiping without cheesy clickbait.
2. **Introduction (3-8s)**: Immediate context setting without generic filler ("In this video we will look at...").
3. **Main Story (8-30s)**: Fact-based conversational storytelling explaining the core football narrative.
4. **Interesting Detail (30-40s)**: A surprising, verified statistical metric or tactical anomaly.
5. **Conclusion (40-50s)**: A punchy, definitive closing perspective.
6. **Call to Action (Last 3-5s)**: Natural conversational question driving organic debate in the comments.

### 3. Factual Integrity & Strict Rumour Qualification
- **Gatekeeper**: Unapproved or pending research topics are strictly prohibited from script generation (returns HTTP 400).
- **Confirmed Facts**: Derived directly from Phase 3 research claims and preserved verbatim with original source links.
- **Transfer Speculation Standard**: Gossip and unconfirmed rumours are automatically qualified with phrasing like *"According to reports..."* or *"Negotiations are reportedly ongoing..."*.
- **No False Confirmations**: Forbids fabricated quotes and sensationalist phrases like *"Officially signed"* or *"Done deal confirmed"* on unconfirmed rumours.

### 4. Scene-by-Scene Visual Directions
Each script includes precise instructions for future video production:
- `segment_idx`: Sequential scene number (1 to 6).
- `narration_text`: Audio narration segment.
- `visual_type`: Tactical Diagram, Animated Stat Radar, Media Headline Perspective, or Dynamic Typography.
- `visual_description`: Detailed art guidance prioritizing graphics, data visualizations, and licensed stills.
- `on_screen_text`: Kinetic text captions for mute viewing.
- `transition`: Whip pans, zooms, and hard cuts with sound hit suggestions.
- `approx_duration_sec`: Duration matching spoken audio.
- *Strict Rule*: Explicitly warns against downloading raw TV match broadcasts (> 3.5s) to ensure zero copyright risk.

### 5. AI Prompting with Deterministic Fallback
- **Local Ollama LLM**: Invokes configured local models (`llama3:8b`, `mistral`) using structured JSON constraints.
- **Deterministic Heuristic Engine**: Seamlessly falls back to domain-crafted templates in `script_templates.py` if Ollama is offline or returns invalid JSON, ensuring zero system downtime.
- **Script Validation**: Automatically scans for robotic clichés, word count boundary violations, and missing segments.

### 6. Script REST API Endpoints
- `POST /api/v1/scripts/generate`: Generates a script from an approved research topic (`topic_id`, `duration_target_sec`, `tone`).
- `GET /api/v1/scripts`: Lists scripts with status, topic, and duration filters.
- `GET /api/v1/scripts/{id}`: Detailed script view with segments, visual directions, sources, and validation results.
- `PATCH /api/v1/scripts/{id}/status`: Approves or rejects a script (`approved`, `rejected`, `draft`).
- `POST /api/v1/scripts/{id}/regenerate`: Regenerates a script with new pacing/notes, archiving previous revisions to `ScriptVersion`.
- `GET /api/v1/scripts/{id}/sources`: Retrieves verifiable source links and claim evidence.

---

## 🔎 Phase 3: Football Research Agent

The **Football Research Agent** autonomously collects football articles from official and reputable journalism sources, classifies stories into 12 distinct categories, performs Named Entity Recognition, verifies factual claims against independent sources, isolates transfer speculation, generates vertical 9:16 video angles, computes a 6-factor interest score, and pre-screens topics against Policy Intelligence rules.

---

## 🛡️ Phase 2: Policy Intelligence Module

The **Policy Intelligence** module continuously monitors official content and monetization policies across YouTube, Instagram, and TikTok to ensure all generated football videos remain eligible for monetization and protected from copyright strikes.

---

## 🚀 Windows 11 Startup Commands

### 1. Run Automated Test Suite (54 Tests)
```powershell
python -m pytest tests/ -v
```

### 2. Start Backend API
```powershell
python run_backend.py
```
- API Endpoint: `http://127.0.0.1:8000`
- Interactive Swagger Documentation: `http://127.0.0.1:8000/docs`
- Scripts Endpoints: `http://127.0.0.1:8000/api/v1/scripts`
- Research Endpoints: `http://127.0.0.1:8000/api/v1/research/topics`
- Policy Status Endpoint: `http://127.0.0.1:8000/api/v1/policy/status`

### 3. Start Streamlit Control Room
```powershell
python run_dashboard.py
```
- Open browser at `http://localhost:8501`
- Navigate to **Content Studio** to select approved topics, choose 30s/45s/60s duration, generate scripts, inspect scene-by-scene visual directions, and review policy warnings.
