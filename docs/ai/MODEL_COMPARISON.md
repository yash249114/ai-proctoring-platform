# Model Comparison Report

## Provider Overview

| Provider | API Key Env Var | Default Model | Free Tier |
|----------|----------------|---------------|-----------|
| OpenRouter | `OPENROUTER_API_KEY` | gpt-4o | Yes (gemma-3-12b-it:free) |
| OpenAI | `OPENAI_API_KEY` | gpt-4o | No |
| Anthropic | `ANTHROPIC_API_KEY` | claude-sonnet-4-20250514 | No |
| Groq | `GROQ_API_KEY` | llama-3.1-70b-versatile | Yes (rate-limited) |

## Model Specifications

| Model | Provider | Context | Input Cost/1M | Output Cost/1M | Best For |
|-------|----------|---------|---------------|----------------|----------|
| gpt-4o | OpenAI/OR | 128K | $2.50 | $10.00 | Evaluation, Feedback, Grading |
| gpt-4o-mini | OpenAI | 128K | $0.15 | $0.60 | Fast tasks, MCQ |
| claude-sonnet-4-20250514 | Anthropic | 200K | $3.00 | $15.00 | Premium grading, Interview feedback |
| claude-3-haiku | Anthropic | 200K | $0.25 | $1.25 | Fast, high-volume |
| deepseek-coder | OpenRouter | 128K | $0.14 | $0.28 | Code analysis |
| gemma-3-12b-it:free | OpenRouter | 8K | $0.00 | $0.00 | Proctoring, Search (free) |
| llama-3.1-8b-instant | Groq | 128K | $0.10 | $0.40 | Proctoring, Search (fast) |
| llama-3.1-70b-versatile | Groq | 128K | $0.59 | $0.79 | Balanced tasks |

## Recommended Usage by Task

### Evaluation & Grading
**Best:** gpt-4o ($2.50/$10 per 1M tokens)  
**Budget:** claude-sonnet-4-20250514 ($3.00/$15 per 1M tokens)  
**Fast:** gpt-4o-mini ($0.15/$0.60 per 1M tokens)

### Code Analysis
**Best:** deepseek-coder ($0.14/$0.28 per 1M tokens)  
**Fallback:** gpt-4o

### Feedback Generation
**Best:** gpt-4o (best quality-to-cost ratio)  
**Premium:** claude-sonnet-4-20250514 (best for nuanced feedback)

### Proctoring Risk Analysis
**Best Free:** gemma-3-12b-it:free ($0.00)  
**Best Paid:** llama-3.1-8b-instant ($0.10/$0.40 per 1M tokens)

### Semantic Search
**Best Free:** gemma-3-12b-it:free ($0.00)  
**Best Paid:** gpt-4o-mini ($0.15/$0.60 per 1M tokens)

### Tutoring
**Best:** gpt-4o (best educational quality)  
**Budget:** claude-sonnet-4-20250514

### Interview Question Generation
**Best:** gpt-4o (creative + structured)  
**Budget:** gpt-4o-mini

## Fallback Chain

```
FAST:      openrouter → groq → openai
BALANCED:  openrouter → anthropic → openai
PREMIUM:   openrouter → anthropic → openai
CODE:      openrouter → openai
```

## Cost Estimation

### Per-Task Cost Estimates (typical)

| Task | Model | Avg Input Tokens | Avg Output Tokens | Cost per Call |
|------|-------|-----------------|------------------|---------------|
| Code Evaluation | gpt-4o | 800 | 400 | $0.0060 |
| MCQ Evaluation | gpt-4o-mini | 200 | 50 | $0.00006 |
| Feedback | gpt-4o | 600 | 300 | $0.0045 |
| Proctoring | gemma-3 | 300 | 150 | $0.00000 |
| Tutoring | gpt-4o | 1000 | 500 | $0.0075 |
| Interview Q | gpt-4o | 500 | 300 | $0.0043 |
| Search Expand | gpt-4o-mini | 100 | 50 | $0.000045 |

### Monthly Cost Projection (10,000 calls)

| Scenario | Cost |
|----------|------|
| All gpt-4o | ~$55 |
| All gpt-4o-mini | ~$2 |
| Mixed (recommended) | ~$15 |
| All free tier | $0.00 (limited capabilities) |

## Latency Benchmarks

*Note: These are estimated based on typical performance. Actual latency varies by provider load.*

| Model | Avg Latency | P50 | P99 |
|-------|------------|-----|-----|
| gemma-3-12b-it:free | ~1500ms | ~1200ms | ~5000ms |
| gpt-4o-mini | ~500ms | ~400ms | ~1500ms |
| gpt-4o | ~1200ms | ~1000ms | ~3000ms |
| claude-sonnet-4 | ~1500ms | ~1300ms | ~3500ms |
| deepseek-coder | ~800ms | ~700ms | ~2000ms |
| llama-3.1-8b-instant | ~400ms | ~300ms | ~1200ms |
| llama-3.1-70b-versatile | ~800ms | ~700ms | ~2000ms |

Run `python -m backend.benchmarks.benchmark_models` to get live benchmarks for your specific setup.
