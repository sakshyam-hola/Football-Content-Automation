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
        Services["Services: Collector, NER, Fact Checker, Scriptwriter, TTS & Audio Processor, Policy Filter, Ollama"]
    end

    subgraph Agents["Modular Agent Roster"]
        A1["1. Football Research Agent (OPERATIONAL - Phase 3)"]
        A2["2. Script Generation Agent (OPERATIONAL - Phase 4)"]
        A3["3. Voice Generation Agent (OPERATIONAL - Phase 5)"]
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
│   │   ├── audio.py                  # AudioAsset, AudioSegment, VoiceProfile (PHASE 5 OPERATIONAL)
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
│   │   ├── script.py                 # ScriptResponse, ScriptGenerateRequest, ScriptStatusUpdateRequest
│   │   └── voice.py                  # AudioAssetResponse, AIVoiceGenerateRequest, VoiceRecordRequest
│   │
│   ├── agents/                       # Specialized Agent Implementations
│   │   ├── __init__.py               # Central AGENT_REGISTRY & lookup helpers
│   │   ├── base_agent.py             # Abstract BaseAgent class & AgentStatus enum
│   │   ├── policy_agent.py           # Policy Intelligence Agent (ACTIVE - Phase 2)
│   │   ├── research_agent.py         # Football Research Agent (ACTIVE - Phase 3)
│   │   ├── script_agent.py           # AI Scriptwriter Agent (ACTIVE - Phase 4)
│   │   ├── voice_agent.py            # Voice Generation Agent (ACTIVE - Phase 5)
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
│   │   ├── voice.py                  # /api/v1/voice/* endpoints (Phase 5)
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
│       ├── script_generator.py       # Master AI Scriptwriter generator & lifecycle orchestrator
│       ├── audio_validator.py        # Audio stream probe, silence & clipping validator
│       ├── audio_processor.py        # FFmpeg audio normalizer, loudness (-16 LUFS) & concat engine
│       ├── recording_service.py      # Creator microphone recording & upload orchestrator
│       └── tts_service.py            # Neural TTS synthesis, offline SAPI5 fallback, pronunciations
│
├── dashboard/                        # Modern Streamlit Football-Themed UI
│   ├── __init__.py
│   ├── app.py                        # Streamlit main entrypoint & navigation router
│   ├── styles.py                     # Pitch-dark CSS (#0A0E14) with neon green (#00FF87)
│   ├── components.py                 # Reusable UI widgets & API client (with file uploads)
│   └── pages/                        # 9 Navigation Sections
│       ├── __init__.py
│       ├── overview.py               # Command Center & agent pipeline overview
│       ├── policy.py                 # Policy Intelligence (PHASE 2 OPERATIONAL UI)
│       ├── research.py               # Football Research Agent (PHASE 3 OPERATIONAL UI)
│       ├── content_studio.py         # Script & Voice Studios (PHASE 4 & 5 OPERATIONAL UI)
│       ├── video_production.py       # 9:16 vertical render preview & queue
│       ├── monetization.py           # Fair use checklist & copyright rules
│       ├── publishing.py             # Scheduling queue & n8n webhook setup
│       ├── analytics.py              # Retention curves & format benchmarks
│       └── settings.py               # Subsystem health & SQLite inspector
│
├── data/                             # SQLite persistence directory
│   ├── .gitkeep
│   ├── footyflow.db                  # Local SQLite database
│   └── audio/                        # Physical audio file storage (outside DB)
│       ├── originals/                # Pristine preserved user uploads & microphone takes
│       ├── processed/                # Normalized master narration audio tracks (-16 LUFS)
│       └── segments/                 # Individual scene audio clips for video alignment
│
└── tests/                            # Automated Pytest Suite (66 Unit & Integration Tests)
    ├── __init__.py
    ├── conftest.py                   # Automatic test database fixture
    ├── test_agents.py                # Agent registry & placeholder execution tests
    ├── test_database.py              # SQLite CRUD & model tests
    ├── test_health.py                # Health endpoint tests
    ├── test_policy.py                # Phase 2 Policy Intelligence unit tests
    ├── test_audit_production.py      # Phase 2 audit & edge-case tests
    ├── test_research.py              # Phase 3 Football Research Agent tests
    ├── test_scriptwriter.py          # Phase 4 AI Scriptwriter Agent tests
    └── test_voice.py                 # Phase 5 Voice Generation Agent tests
```

---

## 🎙️ Phase 5: Voice Generation Agent

The **Voice Generation Agent** converts approved Phase 4 scripts into professional, broadcast-ready vertical narration audio. The agent unifies two distinct narration methods into a single audio management workflow:

### 1. Dual-Mode Narration Architecture
- **Mode A: AI Voice Narration**:
  - High-clarity **Edge-TTS Neural voices** (`en-US-ChristopherNeural`, `en-US-GuyNeural`, `en-GB-RyanNeural`, `en-GB-SoniaNeural`, `en-US-JennyNeural`).
  - **100% Offline SAPI5 Fallback** via `pyttsx3` (Microsoft David, Zira) ensures continuous operation even when completely disconnected from the network.
  - Zero large model downloads required; fully compatible with Windows 11 and NVIDIA RTX GPUs.
- **Mode B: Creator Personal Voice (Recording & Upload)**:
  - **Live In-Browser Microphone Recording**: Native HTML5 microphone capture directly in Streamlit via `st.audio_input` with instant playback, retake, and save actions.
  - **Audio File Upload**: Supports `.wav`, `.mp3`, `.m4a`, `.aac`, `.ogg` files up to 25MB.
  - **Pristine Preservation**: User recordings are saved untouched in `data/audio/originals/`. Processed copies are created in `data/audio/processed/` without destructive overwriting.
  - Strict privacy: No voice cloning or identity transformation without explicit permission.

### 2. Audio Processing & Normalization Engine (FFmpeg)
- **Loudness Normalization**: Normalizes speech to **-16 LUFS** (true peak -1.5 dBTP), the official broadcast standard for YouTube Shorts, Instagram Reels, and TikTok.
- **Format Standardization**: Normalizes sample rates (44.1kHz / 48kHz mono 16-bit PCM or 192kbps MP3).
- **Silence Trimming**: Gently eliminates dead air at start/end without cutting into speech.
- **Master Concatenation**: Assembles segment-by-segment audio clips into a seamless master narration track.

### 3. Scene-by-Scene Script Synchronization
- **Exact Timed Markers**: Records start and end timestamps (`AudioSegment`) for each script scene (Hook, Intro, Main Story, Interesting Detail, Conclusion, Call to Action).
- **Proportional Time Alignment**: For full personal recordings, calculates proportional segment durations based on relative word counts.
- **Video Production Ready**: Provides exact scene boundaries for the Phase 6 Video Production Agent.

### 4. Football Pronunciation Dictionary
- Corrects non-English football names and acronyms that TTS engines commonly mispronounce:
  - `Mbappé` ➔ `M-bah-pay`
  - `Kevin De Bruyne` ➔ `Kevin De Broy-nuh`
  - `Szczęsny` ➔ `Shes-nee`
  - `Arda Güler` ➔ `Arda Goo-ler`
  - `Lamine Yamal` ➔ `Lah-meen Yah-mahl`
  - `xG` ➔ `expected goals`
  - `UCL` ➔ `U C L`
  - `Santiago Bernabéu` ➔ `Santiago Bair-nah-bay-oo`
- Fully customizable via API and dashboard preview.

### 5. Automated Audio Quality Validation
Every generated or recorded audio track is analyzed for quality:
- File existence and non-zero size checks.
- Container and codec verification via `ffprobe`.
- Excessive silence detection (> 2.2s gaps flagged).
- Peak volume and digital clipping detection (0.0 dBFS).
- Duration tolerances compared against target script duration.

### 6. Voice REST API Endpoints
- `POST /api/v1/voice/generate-ai`: Synthesizes AI narration from an approved script.
- `POST /api/v1/voice/upload`: Uploads a personal voice recording file (multipart form data).
- `POST /api/v1/voice/record`: Decodes and saves an in-browser microphone recording.
- `GET /api/v1/voice/assets`: Lists audio assets with script, method, and status filters.
- `GET /api/v1/voice/assets/{id}`: Detailed audio metadata with synchronized scene segments.
- `PATCH /api/v1/voice/assets/{id}/status`: Approves or rejects an audio asset.
- `DELETE /api/v1/voice/assets/{id}`: Deletes an unapproved audio asset and cleans up disk files.
- `POST /api/v1/voice/assets/{id}/regenerate`: Regenerates AI speech with updated speed/persona.
- `GET /api/v1/voice/assets/{id}/segments`: Returns scene-level start/end timing markers.
- `GET /api/v1/voice/voices`: Lists curated AI voices.
- `GET /api/v1/voice/pronunciations`: Retrieves the football pronunciation dictionary.
- `PUT /api/v1/voice/pronunciations`: Updates pronunciation entries.
- `GET /api/v1/voice/stream/{asset_id}`: Safe, non-traversal audio streaming endpoint.

---

## 📝 Phase 4: AI Scriptwriter Agent

The **AI Scriptwriter Agent** transforms approved football research topics from Phase 3 into engaging, factually accurate, original vertical video scripts for YouTube Shorts, Instagram Reels, and TikTok.

---

## 🔎 Phase 3: Football Research Agent

The **Football Research Agent** autonomously collects football articles from official and reputable journalism sources, classifies stories into 12 distinct categories, performs Named Entity Recognition, verifies factual claims against independent sources, isolates transfer speculation, generates vertical 9:16 video angles, computes a 6-factor interest score, and pre-screens topics against Policy Intelligence rules.

---

## 🛡️ Phase 2: Policy Intelligence Module

The **Policy Intelligence** module continuously monitors official content and monetization policies across YouTube, Instagram, and TikTok to ensure all generated football videos remain eligible for monetization and protected from copyright strikes.

---

## 🚀 Windows 11 Startup Commands

### 1. Run Automated Test Suite (66 Tests)
```powershell
python -m pytest tests/ -v
```

### 2. Start Backend API
```powershell
python run_backend.py
```
- API Endpoint: `http://127.0.0.1:8000`
- Interactive Swagger Documentation: `http://127.0.0.1:8000/docs`
- Voice Endpoints: `http://127.0.0.1:8000/api/v1/voice/assets`
- Scripts Endpoints: `http://127.0.0.1:8000/api/v1/scripts`
- Research Endpoints: `http://127.0.0.1:8000/api/v1/research/topics`
- Policy Status Endpoint: `http://127.0.0.1:8000/api/v1/policy/status`

### 3. Start Streamlit Control Room
```powershell
python run_dashboard.py
```
- Open browser at `http://localhost:8501`
- Navigate to **Content Studio** ➔ **Voice Studio** tab to synthesize AI speech, record with your microphone, or upload custom audio tracks.
