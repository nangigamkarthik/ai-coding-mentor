# CodeMentor AI — Master Architecture & Design Document

## 1. Executive Summary & Core Philosophy

**CodeMentor AI** is an evidence-driven developer learning and code-review platform. Unlike conventional AI code assistant tools that treat the LLM as an ungrounded oracle, CodeMentor AI enforces a strict multi-layer execution pipeline where deterministic code analysis forms the bedrock of truth.

```text
Code -> Deterministic Evidence -> Targeted Specialist Agents -> Evidence-backed Findings -> Verification -> Judge -> Mentor -> Personalized Learning
```

### Key Principles
1. **Deterministic evidence first**: Static analyzers (AST, Ruff, Bandit, Radon) collect factual line-by-line evidence before any LLM is invoked.
2. **Specialized Agent Reasoning**: Targeted LLM agents (Bug, Security, Quality, Testing) analyze normalized evidence within specific domains.
3. **Verification & Conflict Resolution**: A Verifier and Judge agent check claims against AST/static evidence, filtering false positives and assigning verifiable confidence scores.
4. **Pedagogical Mentoring**: Mentoring converts findings into actionable learning concepts, progressive hints, and RAG-backed explanations.

---

## 2. System Architecture

```text
                         USER / DEVELOPER
                                |
                                v
                   +------------------------+
                   |   Next.js 14 Frontend  |
                   |   Monaco Code Editor   |
                   +-----------+------------+
                               |
                               v
                   +------------------------+
                   |   FastAPI Backend      |
                   +-----------+------------+
                               |
              +----------------+----------------+
              |                                 |
              v                                 v
       PostgreSQL / Redis               Analysis Engine
                                                |
                 +------------------------------+------------------------------+
                 |                              |                              |
                 v                              v                              v
            Python AST                         Ruff                         Bandit
                 |                              |                              |
                 +------------------------------+------------------------------+
                                                |
                                                v
                                         Evidence Layer
                                                |
                                                v
                                       LangGraph Workflow
                                                |
                +-------------------------------+-------------------------------+
                |                               |                               |
                v                               v                               v
           Quality Agent                   Bug Agent                      Security Agent
                |                               |                               |
                +-------------------------------+-------------------------------+
                                                |
                                                v
                                          Testing Agent
                                                |
                                                v
                                      Finding Aggregator
                                                |
                                                v
                                       Verification Agent
                                                |
                                                v
                                           Judge Agent
                                                |
                                                v
                                          Mentor Agent
                                                |
                                                v
                                    RAG Engine (Qdrant DB)
                                                |
                                                v
                                      Learning Recommendations
```

---

## 3. LangGraph Workflow Orchestration

LangGraph orchestrates the stateful review pipeline using a shared `ReviewState` object:

```python
class ReviewState:
    review_id: str
    user_id: str
    source_code: str
    language: str
    ast_summary: dict
    static_results: list
    complexity_results: dict
    selected_agents: list
    agent_findings: list
    aggregated_findings: list
    conflicts: list
    verified_findings: list
    mentor_context: dict
    learning_recommendations: list
    review_score: dict
    errors: list
    status: str
```

### Execution Nodes:
1. **Initialize & Parse Node**: Parses source into AST, runs static tools (Ruff, Bandit, Radon).
2. **Router Node**: Evaluates risk and code type to select required specialist agents.
3. **Parallel Specialist Agent Nodes**:
   - `Code Quality Agent`
   - `Bug Detection Agent`
   - `Security Agent`
   - `Testing Agent`
4. **Aggregator Node**: Deduplicates findings across agents and normalizes formats.
5. **Verification Node**: Cross-references findings with static AST/lint evidence.
6. **Judge Node**: Evaluates findings, calculates overall/category scores, and finalizes review output.
7. **Mentor Node**: RAG query for matching findings to learning resources, hints, and practice suggestions.

---

## 4. Deterministic Analysis Engine

### AST Inspection (`analyzers/ast`)
- Extracts function signatures, class definitions, imports, call graphs, exception blocks, nesting depth, and variable scope.
- Provides factual context (e.g. `unreachable_code_lines`, `bare_except_blocks`, `mutable_default_args`).

### Static Scanning (`analyzers/static`)
- **Ruff**: Fast linting for syntax errors, unused imports, PEP8 violations, code smells.
- **Bandit**: Security analysis targeting hardcoded secrets, unsafe deserialization, SQL injection, insecure imports.

### Complexity Metrics (`analyzers/complexity`)
- **Cyclomatic Complexity (Radon)**: Function-level complexity metrics.
- **Maintainability Index**: Overall codebase maintainability score.

---

## 5. Finding Schema & Verification Model

All agent outputs follow a strict Pydantic finding schema:

```json
{
  "id": "finding-123",
  "category": "SECURITY",
  "title": "Unsanitized User Input in SQL Query",
  "severity": "CRITICAL",
  "confidence": "HIGH",
  "file": "app/db.py",
  "line_start": 42,
  "line_end": 45,
  "evidence": "f-string SQL query construction: 'SELECT * FROM users WHERE id = ' + user_input",
  "description": "Direct string interpolation into SQL queries creates SQL Injection vulnerability.",
  "recommendation": "Use parameterized queries with SQLAlchemy text() or ORM binding.",
  "learning_concept": "SQL Injection & Parameterized Queries",
  "source_rule": "Bandit: B608",
  "detected_by": "SecurityAgent",
  "verification_status": "CONFIRMED"
}
```

---

## 6. RAG Mentoring & Vector Database (Qdrant)

The RAG engine uses **Qdrant** vector database to ground mentor responses:
- **Knowledge Sources**: OWASP Top 10, Python documentation, Clean Code rules, PEP8, testing principles.
- **Retrieval Mechanism**: Embeds finding title and learning concept to retrieve exact educational passages.
- **Progressive Hint Engine**:
  - `Level 1`: Conceptual hint.
  - `Level 2`: Specific problem location and clue.
  - `Level 3`: Structural approach outline.
  - `Level 4`: Complete example solution.

---

## 7. Development Roadmap

- **Phase 0 — Planning & Architecture Setup** (Complete)
- **Phase 1 — Repository & Monorepo Initialization** (Complete)
- **Phase 2 — Backend API Foundation (FastAPI)** (Complete)
- **Phase 3 — Database & Migrations (PostgreSQL + Async SQLAlchemy)** (Complete)
- **Phase 4 — Authentication & User Management** (Complete)
- **Phase 5 — Code Submission & Storage** (Complete)
- **Phase 6 — Static Analysis Engine (AST + Ruff + Bandit + Radon)** (Complete)
- **Phase 7 — LangChain Models, Prompts & Structured Outputs** (Complete)
- **Phase 8 — Code Quality Agent Implementation** (Complete)
- **Phase 9 — LangGraph State & Initial Workflow**
- **Phase 10 — Multi-Agent Parallel Execution (Bug, Security, Testing)**
- **Phase 11 — Aggregation & Conflict Resolution**
- **Phase 12 — Verification Agent & Judge Implementation**
- **Phase 13 — RAG Knowledge Base & Qdrant Integration**
- **Phase 14 — AI Mentor Engine & Hint Progression**
- **Phase 15 — Next.js Web Frontend & Monaco Editor**
- **Phase 16 — GitHub App & PR Review Integration**
- **Phase 17 — Controlled Test Execution & Sandbox**
- **Phase 18 — Comprehensive Testing & Benchmarking**
- **Phase 19 — Docker Containerization**
- **Phase 20 — CI/CD & Production Deployment**
