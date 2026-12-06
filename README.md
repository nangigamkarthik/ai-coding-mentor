# CodeMentor AI — Multi-Agent AI Code Review & Developer Learning Platform

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14+-black.svg)](https://nextjs.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Stateful-orange.svg)](https://python.langchain.com/)

An evidence-driven AI developer platform combining static analysis, AST inspection, multi-agent LLM reasoning, RAG, verification, and personalized mentoring to review code and teach developers how to improve.

---

## 🎯 Core Architectural Philosophy

The core principle of CodeMentor AI is:

> **Code → Deterministic Evidence → Targeted Specialist Agents → Evidence-backed Findings → Verification → Judge → Mentor → Personalized Learning**

The LLM is **not** the source of truth. Deterministic analyzers (Python AST, Ruff, Bandit, Radon) generate empirical evidence first. LLM agents reason over that evidence, and a Verification & Judge layer validates important findings before they reach the developer.

---

## 🏗️ 4-Level Trust Layer Architecture

1. **Level 1 — Deterministic Evidence Layer**: AST parser, Ruff, Bandit, Radon complexity metrics.
2. **Level 2 — Specialist Reasoning Layer**: LangGraph stateful multi-agent execution (Bug, Security, Quality, Testing agents).
3. **Level 3 — Verification & Judge Layer**: Validates claims against evidence, deduplicates, resolves conflicts.
4. **Level 4 — Educational & Mentoring Layer**: RAG grounded in secure coding guidelines and documentation to teach concepts and suggest targeted practice.

---

## 🚀 Key Features (MVP Scope)

- **Python Analysis Pipeline**: AST parsing, Ruff linting, Bandit security checks, complexity analysis.
- **LangGraph Stateful Orchestration**: Dynamic routing, parallel execution of specialist agents, strict state management.
- **Specialist Agents**: Quality Agent, Bug Detection Agent, Security Agent, Testing Agent.
- **Verification Engine**: Verification Agent & Judge Agent to eliminate false positives and score confidence empirically.
- **AI Mentor & Hint Engine**: RAG knowledge retrieval with Qdrant vector store, progressive hint system (levels 1–4).
- **Modern REST API & Frontend**: FastAPI backend with async PostgreSQL/Redis, Next.js frontend with Monaco Editor.

---

## 📂 Directory Structure

```text
.
├── ai/                      # AI Layer: Agents, LangGraph, LangChain & RAG
│   ├── agents/              # Bug, Security, Quality, Testing, Verification, Judge, Mentor
│   ├── graph/               # LangGraph state, nodes, dynamic routers, workflow
│   ├── langchain/           # Model definitions, prompts, tool definitions, schemas
│   └── rag/                 # Knowledge ingestion, embeddings, Qdrant retrieval
├── analyzers/               # Deterministic Analyzers
│   ├── ast/                 # AST visitor & structural summary
│   ├── static/              # Ruff & Bandit wrappers
│   └── complexity/          # Radon & maintainability index
├── apps/                    # Frontend & Backend Applications
│   ├── api/                 # FastAPI REST API application
│   └── web/                 # Next.js web application
├── database/                # Database migrations & seeds
├── docs/                    # Architecture & ADR documentation
│   └── architecture/        # Master architectural documentation
├── infrastructure/          # Docker & deployment configs
├── packages/                # Shared schemas & utilities
├── scripts/                 # Development & utility scripts
├── tests/                   # Unit, integration, AI & evaluation test suites
├── docker-compose.yml       # Local PostgreSQL, Redis, Qdrant setup
├── pyproject.toml           # Python dependencies & tooling config
└── README.md
```

---

## 🛠️ Quick Start

### 1. Requirements
- Python 3.12+
- Node.js 18+
- Docker & Docker Desktop

### 2. Environment Setup
```bash
cp .env.example .env
```

### 3. Spin up Infrastructure (PostgreSQL, Redis, Qdrant)
```bash
docker compose up -d
```

---

## 📜 Documentation

- [Master Architecture Blueprint](file:///c:/Users/karth/Documents/antigravity/vibrant-hawking/docs/architecture/architecture.md)
