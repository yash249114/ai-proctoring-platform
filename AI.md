# AI Pipeline — Albus AI Proctoring Platform

> **Version:** 2.0.0 | **Last updated:** 2026-04-25

## Table of Contents

1. [Overview](#overview)
2. [Proctoring Pipeline](#proctoring-pipeline)
3. [Evaluation Pipeline](#evaluation-pipeline)
4. [Model Details](#model-details)
5. [Fairness & Bias](#fairness--bias)
6. [Latency & Performance](#latency--performance)
7. [Observability](#observability)

---

## Overview

Albus uses two distinct AI pipelines:

1. **Proctoring Pipeline** — Real-time violation detection during exams (tab switches, phone detection, face tracking)
2. **Evaluation Pipeline** — Asynchronous LLM-powered code grading and MCQ evaluation

Both pipelines are designed for **low latency** (proctoring) and **high accuracy** (evaluation), with **graceful degradation** when AI services are unavailable.

## Proctoring Pipeline

### Architecture

```
┌────────────┐
│  Browser   │
│  (Student) │
└─────┬──────┘
      │ WebSocket
      ▼
┌──────────────────────────────────────────┐
│           FastAPI WebSocket Handler       │
│                                           │
│  ┌──────────┐  ┌─────────┐  ┌─────────┐ │
│  │ Proctor  │  │  Code   │  │ Webcam  │ │
│  │ Events   │  │ Changes │  │Snapshots│ │
│  └─────┬────┘  └─────────┘  └────┬────┘ │
│        │                         │       │
└────────┼─────────────────────────┼───────┘
         │                         │
         ▼                         ▼
┌──────────────────┐    ┌──────────────────┐
│ check_disqualify │    │  Save to Storage │
│ (thresholds)     │    │  (Local / S3)    │
└──────┬───────────┘    └──────────────────┘
       │
       ├── OK? → Send warning via WebSocket
       └── Threshold exceeded? → Disqualify + save
```

### Detection Mechanisms

All detection logic runs **client-side in the browser** and sends events to the server via WebSocket. The server only evaluates thresholds and decides on disqualification.

#### Tab Switch Detection

| Mechanism | Implementation |
|-----------|---------------|
| **Page Visibility API** | `document.visibilityState` changes → `tab_switch` event with `gap_seconds` |
| **Window Blur** | `window.blur` → `focus_loss` event |
| **Fullscreen Exit** | `document.fullscreenElement` → `fullscreen_exit` event |

#### Phone Detection (Simulated)

Phone detection events can be triggered by the proctoring interface. The server tracks the count and disqualifies after 3 detections.

#### Face Away Detection

Face-away events include a `duration_seconds` field. If a single event exceeds 15 seconds, the student is disqualified.

### Disqualification Thresholds

| Violation Type | Max Allowed | Action |
|----------------|-------------|--------|
| Tab switches with extended absence (>10s) | 5 | Disqualification |
| Phone detections | 3 | Disqualification |
| Consecutive face away | 15 seconds | Disqualification |
| Fullscreen exits | 3 | Critical event sent |

### Webcam Snapshots

- **Frequency:** Every 30 seconds during active exam
- **Resolution:** 320×240 (configurable)
- **Storage:** Local filesystem or S3 (configurable via `STORAGE_BACKEND`)
- **Format:** JPEG, quality 0.5
- **Path:** `uploads/webcam/{session_id}_{timestamp}.jpg`

## Evaluation Pipeline

### Architecture

```
Student submits exam
         │
         ▼
┌────────────────────┐
│  /exam/submit       │
│  (FastAPI endpoint) │
└─────────┬──────────┘
          │ BackgroundTasks
          ▼
┌────────────────────┐
│ evaluate_submission│
│ (services/eval_    │
│  engine.py)        │
└─────────┬──────────┘
          │
          ├───────────────────┐
          ▼                   ▼
┌──────────────────┐  ┌──────────────────┐
│  Coding Question │  │   MCQ Question   │
└────────┬─────────┘  └────────┬─────────┘
         │                     │
         ▼                     ▼
┌──────────────────┐  ┌──────────────────┐
│  LLM Evaluation  │  │ Exact Match      │
│  (OpenRouter)    │  │ (string compare) │
└────────┬─────────┘  └────────┬─────────┘
         │                     │
         └──────────┬──────────┘
                    ▼
┌──────────────────────────────┐
│  Create Submission Document   │
│  • Per-question scores        │
│  • Proctoring summary         │
│  • Time taken                 │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  WebSocket: evaluation_complete│
│  Notify student of results    │
└──────────────────────────────┘
```

### Coding Evaluation

For each coding question, the system sends a structured prompt to the LLM:

```
You are a coding evaluator. Evaluate the following code submission.

Problem: {question.title}
Description: {question.description}
Constraints: {question.constraints}
Sample Input: {question.sample_input}
Sample Output: {question.sample_output}

Student's Code:
```
{answer}
```

Return a JSON object with:
- "score": integer 0-100
- "verdict": "correct" / "partially_correct" / "wrong" / "compilation_error"
- "time_complexity": estimated time complexity (e.g. "O(n)")
- "space_complexity": estimated space complexity (e.g. "O(1)")
- "hints": brief constructive feedback (1-2 sentences)
```

**LLM Parameters:**

| Parameter | Value |
|-----------|-------|
| Model | google/gemma-3-12b-it:free (configurable) |
| Temperature | 0.1 (low variance for consistent grading) |
| Max tokens | 500 |
| Response format | JSON (parsed from LLM output) |

### MCQ Evaluation

MCQ answers are evaluated by exact string comparison against the stored `correct_answer`:

- **Match:** Score = 100, Verdict = "correct"
- **No match:** Score = 0, Verdict = "wrong"
- **No correct answer set:** Score = 0, Verdict = "no_correct_answer_set"

### Submission Scoring

- **Per-question score:** Determined by LLM (coding) or exact match (MCQ)
- **Total score:** Average of all per-question scores
- **Edge cases:**
  - Empty answers → score 0, verdict "wrong"
  - API key not configured → score 0, verdict "API key not configured"
  - LLM error → score 0, verdict "evaluation_error"

## Model Details

### Default Model

| Property | Value |
|----------|-------|
| Provider | OpenRouter |
| Default Model | `google/gemma-3-12b-it:free` |
| Fallback Options | `openai/gpt-4`, `anthropic/claude-3` |
| API Format | OpenAI-compatible (AsyncOpenAI SDK) |
| Base URL | `https://openrouter.ai/api/v1` |

### Model Selection Criteria

| Criterion | Requirement |
|-----------|-------------|
| Cost | Free tier preferred for evaluation |
| Consistency | Low temperature (0.1) for reproducible scoring |
| Speed | < 10s per evaluation |
| Output Format | Reliable JSON generation |
| Context Window | Minimum 4K tokens for code + prompt |

### Fallback Strategy

If the primary model fails (rate limit, downtime, error):

1. Retry once with same model
2. Fall back to backup model configured in `OPENROUTER_MODEL`
3. Return evaluation error if all attempts fail

## Fairness & Bias

### Current Safeguards

| Measure | Implementation |
|---------|---------------|
| Standardized prompts | All coding questions use the same prompt template |
| Low temperature | 0.1 temperature reduces output variance |
| Structured output | Scored on 0-100 scale with predefined verdicts |
| MCQ exact match | No AI interpretation for MCQs — pure string comparison |

### Limitations & Future Work

| Limitation | Impact | Planned Improvement |
|------------|--------|---------------------|
| LLM bias potential | Different phrasing may yield different scores | Add rubric-based evaluation |
| No cross-question normalization | Scores may not be comparable across assessments | Implement score calibration |
| Single model dependency | Model changes may shift scoring patterns | Multi-model consensus scoring |
| No language-specific tuning | Code quality assessment may vary by language | Language-specific prompts |
| No plagiarism detection | Copied code not detected | Add Moss/JPlag integration |

### Recommendations for Production

1. **Calibration:** Run a set of benchmark answers through the pipeline regularly to detect scoring drift
2. **Human review:** Flag evaluations below confidence threshold for manual review
3. **A/B testing:** Compare LLM grades with human expert grades periodically
4. **Diverse test sets:** Ensure evaluation benchmarks cover varied coding styles and problem types

## Latency & Performance

### Proctoring Pipeline

| Operation | P50 | P95 | P99 |
|-----------|-----|-----|-----|
| Event processing (`check_disqualify`) | < 5ms | < 10ms | < 25ms |
| WebSocket message delivery | < 10ms | < 30ms | < 100ms |
| Webcam snapshot save | < 50ms | < 150ms | < 500ms |

**Note:** No LLM calls in the proctoring path — all processing is lightweight database lookups and threshold checks.

### Evaluation Pipeline

| Operation | P50 | P95 | P99 |
|-----------|-----|-----|-----|
| Coding evaluation (LLM) | 3-5s | 8s | 15s |
| MCQ evaluation | < 1ms | < 1ms | < 1ms |
| Submission creation + save | < 20ms | < 50ms | < 100ms |

**Total evaluation time** for a 5-question exam (3 coding + 2 MCQ): ~12-20 seconds.

### Scaling Considerations

| Bottleneck | Solution |
|------------|----------|
| LLM rate limits | Queue evaluations with retry logic |
| Concurrent evaluations | Limit parallel LLM calls per instance |
| WebSocket connections | Horizontally scale backend replicas |
| MongoDB writes | Use connection pooling, index hot queries |

## Observability

### Metrics (Prometheus)

| Metric | Type | Description |
|--------|------|-------------|
| `albus_evaluations_total` | Counter | Total evaluations performed |
| `albus_evaluation_duration_seconds` | Histogram | Evaluation latency distribution |
| `albus_proctor_events_total` | Counter | Proctoring events by type |
| `albus_disqualifications_total` | Counter | Disqualification events |
| `albus_ws_messages_total` | Counter | WebSocket message counts |

### Tracing (OpenTelemetry)

- **Operation:** `evaluate_submission` — spans for each LLM call and DB write
- **Operation:** `proctor_event` — spans for event validation and threshold check
- **Attributes:** `session_id`, `question_id`, `event_type`, `violation_count`

### Logging

- **Level:** INFO for evaluations, WARNING for disqualifications, ERROR for LLM failures
- **Format:** JSON structured logs
- **Aggregation:** Loki → Grafana

### LLM Observability (Langfuse)

- **Enabled via:** Optional integration via `langfuse>=2.55`
- **Captured:** Prompt templates, LLM responses, latency, token usage
- **Fallback:** No-op wrapper when not configured — no performance impact
