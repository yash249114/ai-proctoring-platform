# AI Architecture (ALBUS 2.1)

## Overview

The AI subsystem provides code evaluation, proctoring, tutoring, interview coaching, question generation, adaptive learning, and knowledge management for the Albus platform. It follows a modular, layered architecture with clear separation of concerns.

```
┌───────────────────────────────────────────────────────────────────┐
│                        AI Agents Layer                            │
│  ┌──────────┐  ┌──────────┐  ┌────────┐  ┌──────────────┐        │
│  │Evaluation│  │Proctoring│  │  Tutor │  │  Interview   │        │
│  │  Agent   │  │  Agent   │  │  Agent │  │    Agent     │        │
│  └────┬─────┘  └────┬─────┘  └───┬────┘  └──────┬───────┘        │
│       │             │            │              │                │
│  ┌────┴─────────────┴────────────┴──────────────┴──────────┐     │
│  │             Adaptive Learning Engine                    │     │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │     │
│  │  │KnowledgeState│  │SpacedRep     │  │AdaptiveStudy │  │     │
│  │  │  Tracker     │  │Scheduler     │  │  Planner     │  │     │
│  │  └──────────────┘  └──────────────┘  └──────────────┘  │     │
│  └────────────────────┬───────────────────────────────────┘     │
│                       │                                         │
│  ┌────────────────────┴────────────────────────────────────┐    │
│  │          Generator Agent & Workflow Engine              │    │
│  └─────────────────────┬───────────────────────────────┘    │
│                        │                                    │
├────────────────────────┼────────────────────────────────────┤
│                        │                                    │
│  ┌─────────────────────┴───────────────────────────────┐    │
│  │              LLM Router (LiteLLM)                   │    │
│  │  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────────┐  │    │
│  │  │OpenAI│ │Anthrop│ │Groq  │ │O'Router│ │Fallback │  │    │
│  │  └──────┘ └──────┘ └──────┘ └──────┘ └──────────┘  │    │
│  └─────────────────────┬───────────────────────────────┘    │
│                        │                                    │
├────────────────────────┼────────────────────────────────────┤
│                        │                                    │
│  ┌─────────────────────┴───────────────────────────────┐    │
│  │              RAG Layer                              │    │
│  │  ┌──────────┐  ┌──────────┐  ┌────────────────┐    │    │
│  │  │ Qdrant   │  │Embeddings│  │ Hybrid Search  │    │    │
│  │  │ Store    │  │(BGE M3)  │  │Vector + BM25   │    │    │
│  │  │(13 cols)│  │          │  │+ MMR Diversity │    │    │
│  │  └──────────┘  └──────────┘  └────────────────┘    │    │
│  │  ┌──────────┐  ┌────────────────────────────────┐   │    │
│  │  │Knowledge │  │   RAG Pipeline                 │   │    │
│  │  │  Graph   │  │  Retrieve→Rank→Assemble        │   │    │
│  │  └──────────┘  └────────────────────────────────┘   │    │
│  └─────────────────────┬───────────────────────────────┘    │
│                        │                                    │
├────────────────────────┼────────────────────────────────────┤
│                        │                                    │
│  ┌─────────────────────┴───────────────────────────────┐    │
│  │           Observability & Analytics Layer           │    │
│  │  ┌──────────┐  ┌──────────┐  ┌────────────────┐    │    │
│  │  │ Metrics  │  │ Tracing  │  │AnalyticsService│    │    │
│  │  │(In-Memory│  │(OTel+    │  │ (Dashboards,   │    │    │
│  │  │ →Prom)   │  │ Langfuse)│  │  Cost, Trends) │    │    │
│  │  └──────────┘  └──────────┘  └────────────────┘    │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │           Evaluation & Benchmarking                 │    │
│  │  ┌──────────────┐  ┌────────────┐  ┌─────────────┐  │    │
│  │  │ RAGEvaluator │  │GradingEval │  │ Benchmark   │  │    │
│  │  │ (Precision,  │  │(Accuracy,  │  │ Runner      │  │    │
│  │  │  Recall,     │  │  F1, MAE)  │  │(Latency,    │  │    │
│  │  │  NDCG, MRR)  │  │            │  │ Tokens,Cost)│  │    │
│  │  └──────────────┘  └────────────┘  └─────────────┘  │    │
│  └─────────────────────────────────────────────────────┘    │
└───────────────────────────────────────────────────────────────┘
```

## Key Design Decisions

### 1. LLM Router (LiteLLM Gateway)
- **Location:** `backend/ai/llm/router.py`
- Provides a unified interface for all LLM calls with automatic fallback across providers
- Maps task types to model tiers (fast, balanced, premium, code)
- Supports 4 providers: OpenAI, Anthropic, Groq, OpenRouter
- Built-in cost estimation per model
- Every call is traced with latency, tokens, and cost

### 2. RAG Pipeline & Hybrid Search
- **Location:** `backend/ai/rag/`
- **Hybrid Search** (`hybrid_search.py`): Combines vector semantic search (BGE-M3) with BM25 keyword search using configurable alpha weighting (default 0.7 vector / 0.3 keyword)
- **BM25 Index** (`keyword_index.py`): In-memory Okapi BM25 index built lazily by scrolling Qdrant collection payloads. Managed per-collection with configurable text fields.
- **MMR Diversity Ranking**: Maximum Marginal Relevance re-ranks results to balance relevance and diversity, preventing result collapse
- **Semantic Search** (`search.py`): Query expansion via LLM, multi-collection search with score normalization
- Three retrieval modes: evaluation, tutoring, interview
- 13 Qdrant collections (8 standard + 4 legacy KB + 1 legacy learning_paths)
- Score normalization across collections for fair ranking

### 3. Knowledge Graph
- **Location:** `backend/ai/knowledge/knowledge_graph.py`
- Directed graph of topics, concepts, and skills with typed relationships
- **Node types**: topic, concept, skill
- **Edge types**: prerequisite, related, is_a, requires_mastery
- BFS/DFS traversal for prerequisite chains and learning path generation
- LLM-powered extraction from knowledge articles to auto-populate the graph
- Sibling detection and related topic discovery
- All operations in-memory, stats exportable via `to_dict()` / `get_stats()`

### 4. Adaptive Learning Engine
- **Location:** `backend/ai/services/adaptive_learning.py`
- **KnowledgeState**: Bayesian-like mastery tracking per student/topic (learning rate = 0.3)
  - Updates after each assessment with SM-2 spaced repetition parameters
  - Tracks: mastery (0-1), avg_score, ease_factor, interval_hours, next_review_at
  - Persists to Qdrant student_profiles payload
- **SpacedRepetitionScheduler**: Review queue prioritized by urgency × importance
  - Urgency = hours overdue, Importance = 1 - mastery
- **AdaptiveStudyPlanner**: Multi-day study plans using knowledge graph prerequisite chains
- **AdaptiveTutor**: Difficulty adjustment (beginner/intermediate/advanced) based on current mastery

### 5. Interview Coach
- **Location:** `backend/ai/agents/interview/interview_agent.py`
- Full session lifecycle: start → submit_answer (multi-round) → end_session
- Structured evaluation: technical, communication, problem-solving scores per question
- Follow-up question generation targeting specific weaknesses
- Hiring recommendation with confidence scoring:
  - strong_hire (≥85), hire (≥70), consider (≥50), no_hire (<50)
  - Requires ≥2 questions for minimum confidence
- Session history retrieval and text-based embedding for future similarity search

### 6. Evaluation System
- **Location:** `backend/ai/evaluation/grading.py`
- ExplainableGrader with rubric-based scoring (5 criteria)
- Confidence calculation using 4 factors:
  1. LLM self-reported confidence
  2. Data availability (complexity, evidence, reasoning)
  3. RAG context quality (relevance scores)
  4. Rubric score consistency (low variance = high confidence)
- Weighted scoring with configurable rubrics

### 7. Prompt Management
- **Location:** `backend/ai/core/prompts.py`
- 14 registered prompt templates
- All prompts include chain-of-thought reasoning, strict JSON schema, and hallucination guardrails
- Business logic never contains hardcoded prompt strings

### 8. Observability & Analytics
- **Location:** `backend/ai/observability/` and `backend/ai/services/analytics.py`
- **MetricsService**: In-memory collection with per-task-type LLM metrics, cost tracking, counters, timers
- **AnalyticsService**: Dashboard-ready data aggregation
  - LLM breakdown by model and task type
  - Cost analysis with daily breakdown and monthly projections
  - Latency distributions (P50, P95, P99) by model and task
  - Error analysis by model and task type
  - Pipeline health metrics and retrieval quality stats
  - Executive performance summary with health status
- OpenTelemetry + Langfuse tracing (graceful degradation)
- All metrics exportable to Prometheus

### 9. Refactored Knowledge Services
- **Location:** `backend/ai/knowledge/`
- `KnowledgeBase` and `StudentProfileManager` now delegate all Qdrant operations to the shared `qdrant_store` singleton
- Lazy initialization eliminates import-time Qdrant connection hangs
- Legacy collections (learning_resources, code_patterns, common_mistakes, best_practices, learning_paths) added to `qdrant_store.COLLECTIONS` for lifecycle management

## Data Flow

### Evaluation Flow
```
Student Submission
  → RAG Pipeline (retrieve similar questions, solutions, history)
  → Prompt Assembly (rubric + RAG context)
  → LLM Router (tier: balanced → premium fallback)
  → ExplainableGrader (parse, score, confidence)
  → EvaluationResult (structured output)
```

### Hybrid Search Flow
```
Query
  ├── Vector Search: embed_query() → Qdrant search → normalize scores
  └── Keyword Search: tokenize → BM25 scoring → normalize scores
  → Merge: hybrid_score = α * vector_score + (1-α) * keyword_score
  → MMR Rerank: λ * relevance - (1-λ) * max_similarity
  → Ranked Results with diversity
```

### Adaptive Learning Flow
```
Assessment Result (student_id, topic, score)
  → KnowledgeState.update()
    → Compute new mastery (Bayesian update)
    → Update SM-2 parameters (ease, interval)
    → Persist to Qdrant student_profiles
  → SpacedRepetitionScheduler.get_review_queue()
    → Compute priority = urgency * importance
    → Return topics due for review
  → AdaptiveStudyPlanner.generate_plan()
    → Query knowledge graph for prerequisite gaps
    → Distribute topics across daily sessions
    → Return structured study plan
```

### Interview Coach Flow
```
Session Start
  → generate_question(target_role, experience_level)
  → Store session in Qdrant (interview_sessions)

Answer Submission (loop)
  → evaluate_response(question, answer, criteria)
    → Returns: score, technical_score, communication_score, problem_solving_score
  → Store evaluation in session
  → generate_question() for next
  → Return evaluation + next question

Session End
  → Aggregate all evaluations (avg scores, dimension scores)
  → Generate hiring recommendation
  → Store final report + embedding in Qdrant
  → Return structured interview report
```

### Proctoring Flow
```
Video/Audio Frame
  → FaceDetector.analyze_frame()
  → GazeTracker.track_gaze()
  → PhoneDetector.detect()
  → AudioAnalyzer.analyze_audio()
  → Risk Calculation (weighted scoring)
  → Action Decision (continue / warning / disqualify)
```

## Quality Assurance

Four evaluation modules measure AI quality:

| Evaluator | Metrics | File |
|-----------|---------|------|
| RAGEvaluator | Precision@K, Recall@K, NDCG@K, MRR, MAP | `rag_evaluator.py` |
| GradingQualityEvaluator | MAE, RMSE, F1, Agreement Rate, Correlation | `quality_benchmarks.py` |
| HallucinationDetector | Hallucination Rate, Factual Accuracy | `quality_benchmarks.py` |
| ResponseConsistencyEvaluator | Score Std Dev, Verdict Consistency | `quality_benchmarks.py` |
| BenchmarkRunner | Latency, Tokens, Cost, Success Rate | `benchmark_runner.py` |

## Test Coverage (198 tests)

| Test File | Tests | Coverage |
|-----------|-------|----------|
| `tests/test_evaluation_quality.py` | 23 | RAG evaluator, grading quality, hallucination, consistency, benchmarking |
| `tests/test_albus21.py` | 43 | BM25 index, hybrid search, knowledge graph, adaptive learning, interview coach, analytics |
| `tests/test_rag.py` | ~10 | Embeddings, Qdrant store, pipeline, semantic search |
| `tests/test_ai.py` | ~10 | Core types, config, prompts, utils |

## Model Tier Mapping

| Task Type | Tier | Example Models |
|-----------|------|----------------|
| EVALUATION | balanced | claude-sonnet-4, gpt-4o |
| CODE_ANALYSIS | code | deepseek-coder |
| FEEDBACK | premium | gpt-4o, claude-sonnet-4 |
| GRADING | balanced | claude-sonnet-4, gpt-4o |
| PROCTORING | fast | gemma-3, llama-3.1-8b |
| SEARCH | fast | gemma-3, llama-3.1-8b |
| TUTORING | balanced | claude-sonnet-4, gpt-4o |
