# ⚡ ReviveAI — AI Revenue Recovery OS for Razorpay Merchants

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB.svg?style=flat&logo=react&logoColor=black)](https://reactjs.org)
[![Razorpay](https://img.shields.io/badge/Razorpay-Payment_APIs-0C2340.svg?style=flat&logo=razorpay&logoColor=white)](https://razorpay.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![Redis](https://img.shields.io/badge/Redis-Queue_%26_Streams-DC382D.svg?style=flat&logo=redis&logoColor=white)](https://redis.io)
[![QA Tests](https://img.shields.io/badge/QA_Tests-22%2F22_Passed_(100%25)-2ea44f.svg?style=flat)](./test.md)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Razorpay Buildathon Project:** An autonomous, multi-channel payment failure recovery operating system that recaptures lost Gross Merchandise Value (GMV) for Indian merchants using real-time Razorpay Webhooks, ML recovery probability scoring, policy guardrails, and dynamic Razorpay Payment Links.

---

## 📌 The Problem & Business Opportunity

In the Indian payment ecosystem, **15% to 25% of all digital transactions fail** at the moment of checkout or recurring auto-debit renewal (UPI switch latency, bank network drops, card limit rejections, and user context-switch dropouts).

### The Flaw with Current Solutions:
- **Dumb Fixed Retries:** Retrying the same failed card immediately triggers bank fraud velocity filters and declines.
- **Spammy Email Blasts:** Sub-3% click-through rate with high customer unsubscribe churn.
- **Manual Chasing:** Takes 24–48 hours, by which time the customer has already purchased from a competitor.

### The ReviveAI Solution:
ReviveAI applies a **3-Tier Decision Cascade** to calculate the **Expected Recovery Value (ERV)** and executes the most optimal, frictionless recovery channel in real time:

$$\text{Expected Recovery Value (ERV)} = [P(\text{Recovery}) \times \text{Transaction Amount}] - \text{Intervention Cost}$$

---

## 🏛️ High-Level System Architecture

```mermaid
flowchart TB
    %% Level 1: Ingestion
    subgraph S1 ["1. Webhook Ingestion & Ingress"]
        direction LR
        RZP["Razorpay Gateway<br/>(payment.failed)"] --> API["FastAPI Ingestion Pods"]
        API --> HMAC["HMAC-SHA256 Validator"]
        HMAC --> IDEM[("Redis Idempotency<br/>(24h TTL)")]
    end

    %% Level 2: Event Backbone
    subgraph S2 ["2. Distributed Event Backbone"]
        direction LR
        STREAM[("Redis Streams / Kafka Queue")]
        DLQ[("Dead-Letter Queue (DLQ)")]
    end

    %% Level 3: Decision & Intelligence Fleet
    subgraph S3 ["3. Decision & Intelligence Fleet"]
        direction TB
        WORKER["Asynchronous Recovery Workers"]
        
        subgraph ENGINES ["Tiered Evaluation Pipeline"]
            direction LR
            RULE["Tier 1: Rule Classifier<br/>(1ms / $0.00)"]
            ML["Tier 2: ML Model<br/>(8ms / $0.0001)"]
            LLM["Tier 3: LLM Diagnostic<br/>(1.2s / $0.003)"]
        end
        
        POLICY{"Policy & Guardrail Engine"}
        
        WORKER --> RULE
        RULE -->|"Ambiguous"| ML
        ML -->|"High Churn"| LLM
        RULE --> POLICY
        ML --> POLICY
        LLM --> POLICY
    end

    %% Level 4: Execution & Persistence
    subgraph S4 ["4. Multi-Channel Execution & Persistence"]
        direction LR
        subgraph ACTIONS ["Outbound Recovery Channels"]
            RZP_LINK["Dynamic Razorpay Links"]
            WA_MSG["WhatsApp (Meta HSM)"]
            EMAIL_MSG["Transactional Email"]
            APPROVAL["Human Approval Queue"]
        end
        
        subgraph STORAGE ["State & Audit Storage"]
            PG[("PostgreSQL 16 Database")]
            WS_FEED[("WebSocket Broadcaster")]
        end
    end

    %% Level 5: Merchant Observability
    subgraph S5 ["5. Real-Time Observability"]
        DASH["Merchant Executive React Dashboard"]
    end

    %% Inter-Tier Connections (Strictly Top-to-Bottom)
    IDEM -->|"Enqueue Verified Event"| STREAM
    STREAM --> WORKER
    WORKER -.->|"On Failure / Poison Pill"| DLQ
    
    POLICY -->|"Autonomous (< ₹1,00,000)"| RZP_LINK
    POLICY -->|"Autonomous (< ₹1,00,000)"| WA_MSG
    POLICY -->|"Autonomous (< ₹1,00,000)"| EMAIL_MSG
    POLICY -->|"High Value (≥ ₹1,00,000)"| APPROVAL
    APPROVAL -->|"Manager Approved"| RZP_LINK

    WORKER -->|"Audit Log & State"| PG
    WORKER -->|"Real-Time Event"| WS_FEED
    WS_FEED -->|"ws:// /ws/dashboard"| DASH
```

---

## ✨ Key Features & Capabilities

| Capability | Description |
| :--- | :--- |
| 🛡️ **Cryptographic Webhook Ingestion** | Sub-50ms HMAC-SHA256 signature verification with 24-hour Redis deduplication cache. |
| 🧠 **3-Tier Decision Intelligence** | Fast deterministic rule classification $\rightarrow$ ML recovery probability scoring $\rightarrow$ Contextual LLM reasoning. |
| 🛑 **Policy Engine & Guardrails** | Strict financial ceilings: Autonomous execution for $< \text{₹1,00,000}$; mandatory human manager approval for $\ge \text{₹1,00,000}$. |
| 🔗 **Dynamic Razorpay Payment Links** | Automatically generates pre-filled, short-lived Razorpay Payment Links with instant payment reconciliation. |
| ⚡ **Real-Time WebSocket Feed** | Full-duplex WebSocket stream (`ws://localhost:8000/ws/dashboard`) syncing metrics and live event logs instantly. |
| 🎮 **Interactive Sandbox Simulator** | Built-in test console on the frontend allowing judges to trigger low-value (₹2,500) and enterprise (₹3,00,000) recovery flows. |

---

## 🛠️ Technology Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Backend API** | Python 3.12, FastAPI 0.115, Pydantic v2, Uvicorn, Asyncio |
| **Database & ORM** | PostgreSQL 16, SQLAlchemy 2.0 (Asyncpg), Alembic |
| **Message Queue** | Redis 7+ (Streams & Queue Fallback) |
| **AI / ML Layer** | Scikit-learn, XGBoost, LangChain, OpenAI (`gpt-4o-mini`) |
| **Payment Gateway** | Razorpay Python SDK, Webhooks API, Payment Links API |
| **Frontend UI** | React 18, Vite 6, Tailwind CSS, Lucide Icons, Recharts |
| **Testing & QA** | Pytest, Pytest-Asyncio, HTTPX, WebSockets client |

---

## 🚀 Quick Start (Local Setup)

### Prerequisites
- **Python 3.11+** installed
- **Node.js 18+** & npm installed
- **PostgreSQL 16** running on `localhost:5432`
- **Redis** running on `localhost:6379`

### 1. Automated Setup (PowerShell)
```powershell
# From the project root:
.\start_local.ps1
```

### 2. Manual Step-by-Step Launch

#### Step A: Configure Environment Variables
Verify `.env` and `backend/.env`:
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/reviveai
REDIS_URL=redis://localhost:6379/0
RAZORPAY_KEY_ID=rzp_test_TSlGL3Mqw5dzH1
RAZORPAY_KEY_SECRET=M40khcqzGMVnicfinPLPVZK0
LLM_API_KEY=your_openai_key
```

#### Step B: Start Backend Server
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Step C: Start Background Event Worker (Optional for Queue Processing)
```powershell
cd backend
& ".\.venv\Scripts\python.exe" -m app.workers.event_worker
```

#### Step D: Start Frontend Dev Server
```powershell
cd frontend
npm install
npm run dev
```

---

## 🌐 Live Service Endpoints

| Component | URL | Description |
| :--- | :--- | :--- |
| **Frontend Web App** | [http://localhost:5173](http://localhost:5173) | Interactive FinOps Dashboard |
| **FastAPI Swagger Docs** | [http://localhost:8000/docs](http://localhost:8000/docs) | Interactive OpenAPI Explorer |
| **System Health Check** | [http://localhost:8000/health](http://localhost:8000/health) | Uptime & connection monitor |
| **WebSocket Feed** | `ws://localhost:8000/ws/dashboard` | Real-time event subscription |

---

## 🧪 Automated Testing & QA Suite

ReviveAI comes with a comprehensive **22-test automated verification suite** enforcing strict functional correctness across all layers:

```powershell
cd backend
& ".\.venv\Scripts\python.exe" test_suite.py
```

### Test Results Summary:

```text
============================================================
                FINAL QA TEST EXECUTION REPORT                  
============================================================
 Total Tests Executed : 22
 Tests Passed         : 22
 Tests Failed         : 0
 Overall Pass Rate    : 100.0%
 Total Execution Time : ~14.5s
============================================================
```

```
├── 1. Unit Tests (Engine, ML, Policy, Classification)  -> 5/5 PASSED
├── 2. API & Web Route Tests (REST & OpenAPI Specs)     -> 7/7 PASSED
├── 3. End-to-End Recovery Pipeline & Human Approval    -> 5/5 PASSED
├── 4. Webhook Security & Idempotency Tests             -> 2/2 PASSED
└── 5. WebSocket Real-Time Communication Tests          -> 3/3 PASSED
```

---

## 🎮 How to Demo (Judge's 1-Minute Walkthrough)

1. Open **[http://localhost:5173](http://localhost:5173)** in your browser.
2. In the **Simulation Console**, click:
   - **"Simulate Low-Value Payment Failure (₹2,500)"**:
     - *Result:* Autonomous recovery pipeline triggers $\rightarrow$ ML assigns `PAYMENT_LINK` strategy $\rightarrow$ WebSocket delivers instant toast and feed entry.
   - **"Simulate High-Value Failure (₹3,00,000)"**:
     - *Result:* Policy Engine detects amount $\ge \text{₹1,00,000}$ $\rightarrow$ Enforces `AWAITING_APPROVAL` status.
3. Navigate to **Recovery Cases** $\rightarrow$ Click on the case with badge `Awaiting Approval` $\rightarrow$ Click **Approve AI Strategy** to verify the human-in-the-loop workflow.
4. Check the **Analytics** view to observe recovered revenue and conversion funnels.

---

## ⚖️ Compliance & FinOps Safety

* **TRAI DND Compliance:** Enforces Quiet Hours (no customer outreach between 21:00 and 09:00 IST).
* **Meta WhatsApp Policy:** Utilizes pre-approved HSM templates with strict parameter substitution (no unconstrained LLM hallucinations).
* **Financial Integrity:** All recovery link amounts are derived deterministically from the original Razorpay payment entity.
* **Idempotency Guarantee:** Duplicate webhooks are acknowledged safely without creating duplicate recovery cases or messages.

---

## 📚 Complete Project Documentation

- 📐 [System Design Document (SDD)](./SystemDesign.md)
- 🏛️ [System Architecture Specification](./SystemArchitecture.md)
- 🎨 [Frontend UI/UX Architecture](./FrontendDesign.md)
- 💳 [Razorpay API & Webhook Specifications](./Razorpay.md)
- 🤖 [Machine Learning & Scoring Documentation](./ML.md)
- 🧪 [Software Testing & QA Specification](./test.md)
- 🔒 [Security & Data Protection Standards](./security.md)
- ⚡ [Scalability & Performance Architecture](./Scalability.md)
- 📈 [Optimization & Database Tuning](./Optimization.md)
- 🚀 [Deployment Guide (Docker & Cloud)](./Deployment.md)
- 📋 [Product Requirements Document (PRD)](./Prd.md)
- 📝 [Technical Requirements Document (TRD)](./Trd.md)

---

## 👥 Authors & Team
Built with ❤️ for the **Razorpay Buildathon**.
