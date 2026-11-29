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
        Services["Services: Collector, Entity Extractor, Fact Checker, Angle Gen, Policy Filter, Ollama"]
    end

    subgraph Agents["Modular Agent Roster"]
        A1["1. Football Research Agent (OPERATIONAL - Phase 3)"]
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
│   ├── database.py                   # SQLite engine, sessionmaker, schema init & migrations
│   ├── logging_config.py             # Unified system logger
│   ├── main.py                       # FastAPI app entrypoint, CORS, startup seeders
│   │
│   ├── models/                       # SQLAlchemy 2.0 Database Models
│   │   ├── __init__.py
│   │   ├── base.py                   # Declarative Base & TimestampMixin
│   │   ├── content.py                # Re-exports & legacy content items
│   │   ├── policy.py                 # PolicySource, PolicySnapshot, PolicyChange, PolicyRule
│   │   ├── research.py               # ResearchCategoryConfig, ResearchSource, ResearchTopic
│   │   └── system.py                 # AgentExecutionRecord, SystemLog
│   │
│   ├── schemas/                      # Pydantic V2 Request & Response Schemas
│   │   ├── __init__.py
│   │   ├── agent.py                  # AgentMetadata, AgentRunRequest, AgentRunResponse
│   │   ├── content.py                # TopicCreate, ContentItemCreate schemas
│   │   ├── health.py                 # HealthResponse, SystemInfoResponse schemas
│   │   ├── policy.py                 # PolicySourceResponse, PolicyRuleResponse, PolicyChangeResponse
│   │   └── research.py               # ResearchTopicResponse, TopicDiscoverRequest, CategoryToggleRequest
│   │
│   ├── agents/                       # Specialized Agent Implementations
│   │   ├── __init__.py               # Central AGENT_REGISTRY & lookup helpers
│   │   ├── base_agent.py             # Abstract BaseAgent class & AgentStatus enum
│   │   ├── policy_agent.py           # Policy Intelligence Agent (ACTIVE - Phase 2)
│   │   ├── research_agent.py         # Football Research Agent (ACTIVE - Phase 3)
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
│   │   ├── research.py               # /api/v1/research/* endpoints (Phase 3)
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
│       └── research_service.py       # Master 10-step research workflow orchestrator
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
└── tests/                            # Automated Pytest Suite (43 Unit & Integration Tests)
    ├── __init__.py
    ├── conftest.py                   # Automatic test database fixture
    ├── test_agents.py                # Agent registry & placeholder execution tests
    ├── test_database.py              # SQLite CRUD & model tests
    ├── test_health.py                # Health endpoint tests
    ├── test_policy.py                # Phase 2 Policy Intelligence unit tests
    ├── test_audit_production.py      # Phase 2 audit & edge-case tests
    └── test_research.py              # Phase 3 Football Research Agent tests
```

---

## 🔎 Phase 3: Football Research Agent

The **Football Research Agent** autonomously collects football articles from official and reputable journalism sources, classifies stories into 12 distinct categories, performs Named Entity Recognition, verifies factual claims against independent sources, isolates transfer speculation, generates vertical 9:16 video angles, computes a 6-factor interest score, and pre-screens topics against Policy Intelligence rules.

### 1. The 12 Research Categories
Each category can be independently enabled or disabled and assigned custom priority weights:
1. **Breaking Football News**: Matchday developments, managerial changes, injury confirmations.
2. **Transfer News & Rumours**: Signings, loans, bids, and insider agent reports.
3. **Player Stories & Career Journeys**: Human interest, academy rise, overcoming adversity.
4. **Football History & Forgotten Moments**: Vintage World Cups, historic upsets, retro shootouts.
5. **Tactical Analysis**: Formations, pressing traps, half-space exploitation, xG analysis.
6. **Player Comparisons**: Head-to-head radar comparisons, prime vs prime debates.
7. **Football Statistics & Records**: Goal milestones, clean sheet streaks, statistical anomalies.
8. **Club Rivalries & Controversies**: Derby tensions, referee controversies, fan culture.
9. **Champions League Stories**: European nights, historic comebacks, tournament narratives.
10. **Real Madrid & Barcelona Content**: El Clasico lore, Bernabeu/Camp Nou developments.
11. **Messi & Ronaldo-Related Stories**: GOAT debates, MLS/Saudi league records, late-career journeys.
12. **Underrated Football Stories**: Overlooked wonderkids, lower league giants, grassroots triumphs.

### 2. Reliable Football Sources Registry
Only official sporting bodies and reputable journalism publications are monitored via standard RSS/Atom feeds:
- **Official Feeds**: FIFA Official, UEFA News, Premier League Official, La Liga Official.
- **Reputable Journalism**: BBC Sport Football, Sky Sports Football, The Guardian Football, ESPN FC.
- *Strict Policy*: No paywall bypassing, no CAPTCHA circumvention, and complete preservation of source attribution URLs and publication dates.

### 3. The 10-Step Autonomous Research Workflow
```mermaid
flowchart TD
    S1[1. Collect Articles via RSS Feeds] --> S2[2. Clean & Sanitize Metadata]
    S2 --> S3[3. Extract Football Entities: Clubs, Players, Managers, Leagues]
    S3 --> S4[4. Deduplicate via Deterministic Title Hashes]
    S4 --> S5[5. Classify into 12 Football Categories]
    S5 --> S6[6. Extract Claims & Classify Rumours vs Facts]
    S6 --> S7[7. Multi-Source Cross-Corroboration]
    S7 --> S8[8. Generate 9:16 Vertical Video Angles with Ollama]
    S8 --> S9[9. Compute Transparent 6-Factor Interest Score]
    S9 --> S10[10. Screen against Policy Intelligence Rules & Persist to SQLite]
```

### 4. Fact Verification & Rumour Isolation
- **Rumour Classification**: Lexical analysis distinguishes confirmed official club statements from transfer rumors and speculation.
- **Speculation Tagging**: Rumors are explicitly labeled `speculation` so scripts never present rumors as confirmed facts.
- **Multi-Source Corroboration**: Cross-references candidate entities and narrative claims across other collected articles; stories corroborated by 2+ independent feeds are elevated to `verified_multi_source`.
- **Timeliness Guard**: Preserves original publication timestamps and flags articles older than 30 days as `outdated_historical`.

### 5. Creative 9:16 Vertical Video Angle Generator
- Tailored specifically for **YouTube Shorts**, **Instagram Reels**, and **TikTok**.
- Powered by local **Ollama** (e.g. `llama3:8b`, `mistral`) when available, with a deterministic heuristic fallback engine when offline.
- Generates 3 creative angles per topic:
  - *Angle Title*: Short, punchy framing.
  - *Hook Concept*: The critical 3-second visual and spoken opening hook.
  - *Target Platform*: Recommended vertical format.
  - *Retention Strategy*: Curiosity loops, controversy debates, or unexpected statistical reveals.

### 6. Transparent 6-Factor Interest Scoring
Topics are scored on a scale from `0.0` to `10.0` with full breakdown transparency:
- **Audience Interest (25%)**: Draw of featured clubs, players, or tournaments.
- **Storytelling Potential (20%)**: Narrative tension, hero's journey, tactical intrigue.
- **Information Availability (15%)**: Multi-source verified evidence vs unconfirmed gossip.
- **Timeliness (15%)**: Freshness relative to publication timestamp.
- **Originality (15%)**: Tactical analysis and deep lore vs saturated breaking news.
- **Football Relevance (10%)**: Sporting stakes and entity co-occurrence.
- *Disclaimer*: Clearly indicates scores are content relevance heuristics, not guaranteed viewer predictions.

### 7. Policy Intelligence Integration
Every discovered topic is screened against active `PolicyRule` records:
- **Broadcast Copyright Warning**: Detects match action keywords and alerts creators to avoid raw TV broadcast footage (> 3.5s), advising tactical telestrations and stat overlays instead.
- **Clickbait & Speculation Precaution**: Warns against definitive transfer claims when covering rumors.
- **AI Synthetic Content Disclosure**: Reminds creators to toggle platform synthetic media disclosures when using AI voiceovers.

### 8. Research REST API Endpoints
- `POST /api/v1/research/discover`: Triggers the 10-step research workflow across enabled sources.
- `GET /api/v1/research/topics`: Lists researched topics with category, status, and keyword filtering.
- `GET /api/v1/research/topics/{id}`: Detailed topic view with claim evidence, video angles, and policy flags.
- `PATCH /api/v1/research/topics/{id}/status`: Approves or rejects topics for production pipeline progression.
- `POST /api/v1/research/topics/{id}/angles`: Regenerates vertical video angles using AI/heuristics.
- `GET /api/v1/research/categories`: Lists the 12 research categories and enabled states.
- `PATCH /api/v1/research/categories/{id}`: Enables/disables individual categories and sets priority weights.
- `GET /api/v1/research/sources`: Lists configured reliable football RSS feeds and health status.
- `POST /api/v1/research/sources`: Registers a new reliable research feed URL.
- `PATCH /api/v1/research/sources/{id}/toggle`: Activates or pauses a research feed.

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

---

## 🚀 Windows 11 Startup Commands

### 1. Run Automated Test Suite (43 Tests)
```powershell
python -m pytest tests/ -v
```

### 2. Start Backend API
```powershell
python run_backend.py
```
- API Endpoint: `http://127.0.0.1:8000`
- Interactive Swagger Documentation: `http://127.0.0.1:8000/docs`
- Research Endpoints: `http://127.0.0.1:8000/api/v1/research/topics`
- Policy Status Endpoint: `http://127.0.0.1:8000/api/v1/policy/status`

### 3. Start Streamlit Control Room
```powershell
python run_dashboard.py
```
- Open browser at `http://localhost:8501`
- Navigate to **Research** to explore topics, inspect claims, review AI video angles, and approve topics for scripting.
- Navigate to **Policy Intelligence** to review platform compliance rules, diffs, and audit logs.
