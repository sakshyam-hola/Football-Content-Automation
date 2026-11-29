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
        Services["Services: Crawler, Diff Engine, Interpreter, FFmpeg, Ollama"]
    end

    subgraph Agents["Modular Agent Roster"]
        A1["1. Football Research Agent (Placeholder)"]
        A2["2. Script Generation Agent (Placeholder)"]
        A3["3. Voice Generation Agent (Placeholder)"]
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
│   ├── database.py                   # SQLite engine, sessionmaker, and schema init
│   ├── logging_config.py             # Unified system logger
│   ├── main.py                       # FastAPI app entrypoint, CORS, and lifespans
│   │
│   ├── models/                       # SQLAlchemy 2.0 Database Models
│   │   ├── __init__.py
│   │   ├── base.py                   # Declarative Base & TimestampMixin
│   │   ├── content.py                # ResearchTopic, ContentItem, VideoJob
│   │   ├── policy.py                 # PolicySource, PolicySnapshot, PolicyChange, PolicyRule
│   │   └── system.py                 # AgentExecutionRecord, SystemLog
│   │
│   ├── schemas/                      # Pydantic V2 Request & Response Schemas
│   │   ├── __init__.py
│   │   ├── agent.py                  # AgentMetadata, AgentRunRequest, AgentRunResponse
│   │   ├── content.py                # TopicCreate, ContentItemCreate schemas
│   │   ├── health.py                 # HealthResponse, SystemInfoResponse schemas
│   │   └── policy.py                 # PolicySourceResponse, PolicyRuleResponse, PolicyChangeResponse
│   │
│   ├── agents/                       # Specialized Agent Implementations
│   │   ├── __init__.py               # Central AGENT_REGISTRY & lookup helpers
│   │   ├── base_agent.py             # Abstract BaseAgent class & AgentStatus enum
│   │   ├── policy_agent.py           # Policy Intelligence Agent (ACTIVE - Phase 2)
│   │   ├── research_agent.py         # Football Research Agent (Placeholder)
│   │   ├── script_agent.py           # Script Generation Agent (Placeholder)
│   │   ├── voice_agent.py            # Voice Generation Agent (Placeholder)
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
│       └── policy_service.py         # Policy database orchestrator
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
│       ├── research.py               # Football Research Agent queue
│       ├── content_studio.py         # Script Studio & voice setup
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
└── tests/                            # Automated Pytest Suite (22 Unit Tests)
    ├── __init__.py
    ├── conftest.py                   # Automatic test database fixture
    ├── test_agents.py                # Agent registry tests
    ├── test_database.py              # SQLite CRUD & model tests
    ├── test_health.py                # Health endpoint tests
    └── test_policy.py                # Phase 2 Policy Intelligence unit tests
```

---

## 🛡️ Phase 2: Policy Intelligence Module

The **Policy Intelligence** module continuously monitors official content and monetization policies across YouTube, Instagram, and TikTok to ensure all generated football videos remain eligible for monetization and protected from copyright strikes.

### 1. Centralized Official Policy Source Registry
Strictly authoritative platform domains are monitored:

- **YouTube**:
  - `https://support.google.com/youtube/answer/1311392` — YouTube Partner Program Overview & Eligibility
  - `https://support.google.com/youtube/answer/6162278` — Reused & Repetitious Content Policy
  - `https://support.google.com/youtube/answer/2801973` — Copyright & Fair Use Guidelines
  - `https://support.google.com/youtube/answer/14328491` — Altered or Synthetic Content Disclosures
- **Instagram / Meta**:
  - `https://transparency.meta.com/policies/monetization-content/` — Content Monetization Policies
  - `https://transparency.meta.com/policies/partner-monetization-policies/` — Partner Monetization Policies
  - `https://transparency.meta.com/policies/community-standards/` — Community Standards
- **TikTok**:
  - `https://support.tiktok.com/en/business-and-creator/creator-rewards-program` — Creator Rewards Program
  - `https://www.tiktok.com/community-guidelines/` — Community Guidelines
  - `https://www.tiktok.com/legal/page/global/copyright-policy/en` — Global Copyright Policy

### 2. Policy Collection & Deduplication Engine
- **Polite Crawler**: Custom User-Agent (`FootyFlowAI-PolicyBot/1.0`), reasonable timeouts (12s), retry limits, and non-aggressive pacing.
- **Access Resilience**: Never attempts to bypass CAPTCHAs or platform rate limits; marks restricted URLs as `unavailable` rather than assuming deletion.
- **Cryptographic Deduplication**: Computes SHA-256 hash of cleaned text. Identical hashes do not create redundant database rows.

### 3. Change Detection & Diff Analysis
- **Semantic Diffing**: Evaluates added, modified, and removed paragraph sections.
- **Importance Scoring**: Categorizes updates into `Critical`, `High`, `Medium`, and `Low` based on domain keywords (e.g., strikes, demonetization, synthetic AI, reused content).
- **Ambiguity Guard**: Removals are automatically flagged as `flagged_for_manual_review` so an auditor can confirm policy status.

### 4. AI Policy Interpreter with Heuristic Fallback
- **Ollama AI Integration**: Automatically transforms raw policy text into structured creator rules when Ollama is online.
- **Offline Fallback**: Seamlessly falls back to domain-tailored heuristic rules if Ollama is unavailable, guaranteeing zero downtime.
- **Traceability**: Every rule specifies:
  - `rule_description`: Core requirement.
  - `avoid_guidance`: Clear list of what creators MUST AVOID.
  - `do_guidance`: Clear list of what creators MUST DO.
  - `source_url`: Verifiable link to the official documentation.
  - `confidence_level` & `human_verification_status`.

### 5. Policy REST API Endpoints
- `GET /api/v1/policy/status`: System currency check, snapshot counts, unreviewed diffs, and outdated data alerts.
- `GET /api/v1/policy/sources`: Official source registry with platform filters (`?platform=youtube`).
- `POST /api/v1/policy/collect`: Triggers asynchronous collection with concurrency locking.
- `GET /api/v1/policy/snapshots`: Historical policy text snapshots.
- `GET /api/v1/policy/changes`: Detected diffs with importance levels.
- `PATCH /api/v1/policy/changes/{id}/review`: Human review verification endpoint.
- `GET /api/v1/policy/rules`: Creator rules library with keyword search and category filters.
- `PATCH /api/v1/policy/rules/{id}/verify`: Human rule verification toggle (`verified`, `rejected`, `unreviewed`).

---

## 🚀 Windows 11 Startup Commands

### 1. Run Automated Test Suite (22 Tests)
```powershell
python -m pytest tests/
```

### 2. Start Backend API
```powershell
python run_backend.py
```
- API Endpoint: `http://127.0.0.1:8000`
- Swagger Documentation: `http://127.0.0.1:8000/docs`
- Policy Status Endpoint: `http://127.0.0.1:8000/api/v1/policy/status`

### 3. Start Streamlit Control Room
```powershell
python run_dashboard.py
```
- Open browser at `http://localhost:8501`
- Navigate to **Policy Intelligence** in the sidebar to review live rules, inspect diffs, and trigger collections.
