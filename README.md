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
        Services["Services Layer: Ollama & FFmpeg"]
    end

    subgraph Agents["Modular Agent Roster (Phase 1 Scaffolding)"]
        A1["1. Football Research Agent"]
        A2["2. Script Generation Agent"]
        A3["3. Voice Generation Agent"]
        A4["4. Visual Generation Agent"]
        A5["5. Video Production Agent"]
        A6["6. Monetization Guardian"]
        A7["7. Policy Intelligence Agent"]
        A8["8. Publishing Agent"]
        A9["9. Analytics Agent"]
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
├── .env                          # Local environment variables (created from .env.example)
├── .env.example                  # Environment configuration template
├── .gitignore                    # Git ignore rules for Python, SQLite, temp files
├── README.md                     # Installation, startup, and architecture guide
├── requirements.txt              # Production and development dependencies
├── run_backend.py                # Single-command launcher for FastAPI backend
├── run_dashboard.py              # Single-command launcher for Streamlit dashboard
│
├── backend/                      # Core FastAPI Application
│   ├── __init__.py
│   ├── config.py                 # Pydantic Settings & environment loader
│   ├── database.py               # SQLite engine, sessionmaker, and schema init
│   ├── logging_config.py         # Unified system logger
│   ├── main.py                   # FastAPI app entrypoint, CORS, and lifespans
│   │
│   ├── models/                   # SQLAlchemy 2.0 Database Models
│   │   ├── __init__.py
│   │   ├── base.py               # Declarative Base & TimestampMixin
│   │   ├── content.py            # ResearchTopic, ContentItem, VideoJob models
│   │   └── system.py             # AgentExecutionRecord, SystemLog models
│   │
│   ├── schemas/                  # Pydantic V2 Request & Response Schemas
│   │   ├── __init__.py
│   │   ├── agent.py              # AgentMetadata, AgentRunRequest, AgentRunResponse
│   │   ├── content.py            # TopicCreate, ContentItemCreate schemas
│   │   └── health.py             # HealthResponse, SystemInfoResponse schemas
│   │
│   ├── agents/                   # Modular Agent System (Scaffolded Placeholders)
│   │   ├── __init__.py           # Central AGENT_REGISTRY & lookup helpers
│   │   ├── base_agent.py         # Abstract BaseAgent class & AgentStatus enum
│   │   ├── research_agent.py     # Football Research Agent
│   │   ├── script_agent.py       # Script Generation Agent
│   │   ├── voice_agent.py        # Voice Generation Agent
│   │   ├── visual_agent.py       # Visual Generation Agent
│   │   ├── video_agent.py        # Video Production Agent (FFmpeg ready)
│   │   ├── monetization_agent.py # Monetization Guardian
│   │   ├── policy_agent.py       # Policy Intelligence Agent
│   │   ├── publishing_agent.py   # Publishing Agent (n8n ready)
│   │   └── analytics_agent.py    # Analytics Agent
│   │
│   ├── routers/                  # FastAPI Route Handlers
│   │   ├── __init__.py
│   │   ├── health.py             # /api/v1/health & /api/v1/system/info
│   │   ├── agents.py             # /api/v1/agents, details, and execution triggers
│   │   ├── content.py            # /api/v1/content/topics & content items
│   │   └── settings.py           # /api/v1/settings
│   │
│   └── services/                 # External Integration Wrappers
│       ├── __init__.py
│       ├── ffmpeg_service.py     # FFmpeg availability detector
│       └── ollama_service.py     # Local Ollama connection & model inspector
│
├── dashboard/                    # Streamlit Football-Themed Dashboard
│   ├── __init__.py
│   ├── app.py                    # Main dashboard application & navigation router
│   ├── styles.py                 # Dark pitch theme CSS with neon green accents
│   ├── components.py             # Reusable UI widgets & API client
│   └── pages/                    # 9 Navigation Sections
│       ├── __init__.py
│       ├── overview.py           # Command Center KPI & agent pipeline view
│       ├── research.py           # Football Research Agent queue & topic creator
│       ├── content_studio.py     # Script Studio, 3s hook optimizer & voice setup
│       ├── video_production.py   # FFmpeg vertical 9:16 video render queue
│       ├── monetization.py       # Fair use validator & copyright protection
│       ├── policy.py             # Shorts, Reels, TikTok algorithm guidelines
│       ├── publishing.py         # Scheduling queue & n8n webhook connection
│       ├── analytics.py          # Retention curves & format benchmarks
│       └── settings.py           # Subsystem health & SQLite inspector
│
├── data/                         # Local database storage
│   ├── .gitkeep
│   └── footyflow.db              # SQLite database (auto-generated)
│
└── tests/                        # Automated Pytest Suite
    ├── __init__.py
    ├── conftest.py               # Test database fixtures
    ├── test_agents.py            # Agent registry & placeholder execution tests
    └── test_health.py            # Health endpoint & SQLite connectivity tests
```

---

## ⚙️ Technology Stack

| Component | Technology | Description |
| :--- | :--- | :--- |
| **Backend** | Python 3.10+ / FastAPI | High-performance asynchronous REST API |
| **Frontend** | Streamlit | Modern dark football-themed UI with `#00FF87` accents |
| **Database** | SQLite + SQLAlchemy 2.0 | Zero-setup, robust embedded local storage |
| **AI Integration** | Ollama / Local Models | Open-source local LLM inference (Llama 3.2 default) |
| **Video Engine** | FFmpeg | 9:16 vertical video stitching, audio sync, captions |
| **Automation** | Python & n8n | Scalable workflow orchestration |
| **Config** | python-dotenv + Pydantic | Environment-based configuration |

---

## 🚀 Windows 11 Installation & Startup Guide

Follow these step-by-step instructions in Windows PowerShell or Command Prompt.

### 1. Prerequisites Check
Ensure you have **Python 3.10+** and **FFmpeg** installed on your Windows machine:
```powershell
python --version
ffmpeg -version
```
*(Optional for AI generation)* Install and start [Ollama](https://ollama.ai) for local LLM inference:
```powershell
ollama run llama3.2:latest
```

---

### 2. Navigate to Project Directory
```powershell
cd "c:\Users\timsi\Downloads\Football content automation"
```

---

### 3. Create & Activate Virtual Environment (Recommended)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If script execution is disabled on PowerShell, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*

---

### 4. Install Dependencies
```powershell
pip install -r requirements.txt
```

---

### 5. Configure Environment
Copy the example environment file if `.env` does not already exist:
```powershell
Copy-Item .env.example .env
```
Default configuration values:
- `API_HOST`: `127.0.0.1`
- `API_PORT`: `8000`
- `DASHBOARD_PORT`: `8501`
- `DATABASE_URL`: `sqlite:///./data/footyflow.db`
- `OLLAMA_BASE_URL`: `http://localhost:11434`

---

### 6. Run the Test Suite
Verify that the database connection, API health checks, and all 9 agents are working:
```powershell
python -m pytest tests/
```

---

### 7. Start the Application

You run the backend and the dashboard in two separate terminal windows:

#### Terminal 1 — Start the FastAPI Backend:
```powershell
python run_backend.py
```
*Or using uvicorn directly:*
```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Base URL: `http://127.0.0.1:8000`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`
- Health Endpoint: `http://127.0.0.1:8000/api/v1/health`

#### Terminal 2 — Start the Streamlit Dashboard:
```powershell
python run_dashboard.py
```
*Or using streamlit directly:*
```powershell
streamlit run dashboard/app.py
```
- Streamlit Dashboard: `http://localhost:8501`

---

## 🤖 The 9 Main Application Modules

1. **Football Research Agent**: Scouts trending matches, transfer stories, and tactical data.
2. **Script Generation Agent**: Writes high-retention 30-60 second scripts with 3-second curiosity hooks.
3. **Voice Generation Agent**: Converts scripts into high-energy matchday commentary.
4. **Visual Generation Agent**: Prepares tactical pitch boards, stat radars, and visuals.
5. **Video Production Agent**: Orchestrates FFmpeg for 9:16 vertical rendering and dynamic captions.
6. **Monetization Guardian**: Scans for copyright risks, broadcast clip limits, and fair use compliance.
7. **Policy Intelligence Agent**: Keeps track of YouTube Shorts, Instagram Reels, and TikTok rules.
8. **Publishing Agent**: Manages multi-platform scheduling queues and n8n webhook triggers.
9. **Analytics Agent**: Evaluates 3-second hook drop-off, average retention rates, and virality.

---

## 🛡️ Monetization & Compliance Rules Enforced

- **Broadcast Footage Limit**: Recommends keeping unedited television match clips under 3.5 seconds.
- **Continuous Commentary**: Ensures original audio commentary dominates the mix to satisfy Fair Use and YouTube Reused Content policies.
- **Commercial Audio Shield**: Rejects copyrighted chart tracks in favor of original audio or platform-native audio libraries.
- **Transformative Pacing**: Incorporates graphical overlays (tactical diagrams, stats cards) to transform source footage.

---

## 🔮 Next Development Phases

- **Phase 2**: Live Football Research (RSS/Scraping) & LLM Prompting Pipeline.
- **Phase 3**: Local Audio TTS synthesis & FFmpeg 9:16 vertical video stitching engine.
- **Phase 4**: Automated Content ID & Monetization Guardian scanner.
- **Phase 5**: Publishing adapters & n8n webhook automation.
