# Roadmap — Albus AI Proctoring Platform

> **Version:** 2.0.0 | **Last updated:** 2026-04-25

This document outlines the planned development roadmap for Albus. Priorities and timelines may shift based on community feedback, security requirements, and business needs.

## Current Release: v2.0.0

Albus 2.0 is a production-ready release featuring:
- Full AI proctoring pipeline with WebSocket real-time monitoring
- LLM-powered code evaluation via OpenRouter
- Multi-tenant architecture (admin, company, student)
- Production observability stack (OTel, Prometheus, Grafana, Loki)
- CI/CD with security scanning and Docker deployment
- 132 passing tests, multi-stage Docker builds

## Short-term (v2.1 — v2.3)

### v2.1 — Evaluation & Feedback Improvements
- [x] **Background:** Implement LlamaIndex-style query engine for assessments
- [ ] **Rubric-based evaluation:** Allow companies to define custom grading rubrics
- [ ] **Multi-model consensus:** Use 2-3 LLMs per evaluation, combine scores for higher accuracy
- [ ] **Confidence thresholding:** Flag low-confidence evaluations for human review
- [ ] **Plagiarism detection:** Integrate with Moss or implement local code similarity analysis
- [ ] **Student feedback enhancements:** Per-question code suggestions, learning resource recommendations

### v2.2 — Proctoring Enhancements
- [ ] **AI eye/gaze tracking:** Replace simulated phone/face detection with real ML-based gaze tracking (MediaPipe/TensorFlow.js)
- [ ] **Audio proctoring:** Detect multiple voices/suspicious background noise
- [ ] **Screen recording:** Server-side recording of student screen during exam (with consent)
- [ ] **Proctoring dashboard:** Enhanced real-time view for human proctors to monitor multiple sessions
- [ ] **Configurable violation policies:** Per-assessment threshold customization

### v2.3 — Platform & UX
- [ ] **Assessment templates:** Pre-built exam templates for common coding topics
- [ ] **Batch student uploads:** CSV/Excel bulk import with validation
- [ ] **Advanced analytics:** Score distribution trends, question difficulty analysis, student performance clustering
- [ ] **Notification system:** Email/SMS reminders, real-time browser notifications
- [ ] **Dark mode:** Full theme support

## Mid-term (v3.0 — v3.5)

### v3.0 — Scale & Performance
- [ ] **Kubernetes support:** Helm charts for production Kubernetes deployment
- [ ] **Horizontal scaling:** Redis pub/sub for cross-instance WebSocket relay
- [ ] **Database optimization:** MongoDB sharding strategy for session-heavy workloads
- [ ] **CDN support:** Global content delivery for static assets and uploads
- [ ] **Load testing baseline:** 10,000 concurrent exam sessions
- [ ] **Performance budget:** p99 latency under 1s for all API endpoints

### v3.1 — Enterprise Features
- [ ] **SSO integration:** SAML/OIDC for enterprise identity providers (Okta, Azure AD, Google Workspace)
- [ ] **SCIM provisioning:** Automatic user/group provisioning from HR systems
- [ ] **Audit logging:** Immutable audit trail for compliance (SOC 2, GDPR)
- [ ] **Custom branding:** White-label assessments with company logos and themes
- [ ] **API tokens:** Machine-to-machine API access with scoped tokens

### v3.2 — Knowledge & RAG
- [ ] **Knowledge base:** Companies can upload reference materials, lecture notes, textbooks
- [ ] **RAG-powered hints:** Semantic search over knowledge base for context-aware hints during exams
- [ ] **Concept mapping:** AI-generated concept maps from assessment content
- [ ] **Question generation:** AI-assisted question creation from topic descriptions
- [ ] **Adaptive testing:** Dynamic question selection based on student performance

### v3.3 — Security & Compliance
- [ ] **Penetration testing:** Third-party security audit
- [ ] **SOC 2 Type II:** Compliance certification
- [ ] **GDPR compliance:** Data retention policies, right to erasure, data portability
- [ ] **Encryption at rest:** MongoDB and file storage encryption
- [ ] **WAF integration:** Web application firewall rules
- [ ] **DDoS protection:** Rate limiting at load balancer level

## Long-term (v4.0+)

### v4.0 — AI-Next
- [ ] **Proctoring AI:** On-device ML models for real-time suspicious behavior detection
- [ ] **Voice authentication:** Speaker verification during exam start
- [ ] **Keystroke biometrics:** Behavioral biometrics for continuous authentication
- [ ] **Emotion detection:** Stress/frustration detection for UX improvements
- [ ] **Auto-grading explainability:** LLM-generated explanations tied to specific rubric criteria

### v4.1 — Ecosystem
- [ ] **Plugin system:** Third-party proctoring and evaluation plugins
- [ ] **LMS integration:** Canvas, Moodle, Blackboard LTI 1.3 support
- [ ] **Marketplace:** Shared question banks and assessment templates
- [ ] **Public API:** External developers can build on the Albus platform
- [ ] **Mobile apps:** Native iOS/Android exam experience

### v4.2 — Community
- [ ] **Open-source governance:** Formalized contribution process with maintainers
- [ ] **Localization:** Multi-language support for UI and assessments
- [ ] **Accessibility:** WCAG 2.1 AA compliance for all user interfaces
- [ ] **Demo environment:** Public sandbox for evaluation and testing

## Non-goals (Explicitly Out of Scope)

- **Real-time video streaming:** We do not plan to add continuous video streaming (bandwidth/cost prohibitive)
- **Blockchain/verifiable credentials:** No immediate plans for blockchain-based certification
- **Self-hosted LLM:** We will continue using managed API providers (OpenRouter) rather than self-hosting models
- **Desktop application:** The platform is web-first; offline mode is not planned

## How to Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and guidelines.

We welcome contributions in these areas:
- **Bug fixes and stability improvements** (highest priority)
- **Test coverage** (unit, integration, E2E)
- **Documentation improvements** (tutorials, examples, troubleshooting)
- **Performance optimizations** (query tuning, caching, async improvements)
- **Security enhancements** (dependency upgrades, vulnerability fixes)

**To propose a roadmap item:** Open a GitHub Discussion with the "Roadmap" label. Community feedback helps us prioritize.

## Release Cadence

| Version | Expected | Focus |
|---------|----------|-------|
| v2.1 | Q3 2026 | Evaluation & Feedback |
| v2.2 | Q4 2026 | Proctoring Enhancements |
| v2.3 | Q1 2027 | Platform & UX |
| v3.0 | Q2 2027 | Scale & Performance |
| v3.1 | Q3 2027 | Enterprise Features |
| v3.2 | Q4 2027 | Knowledge & RAG |
| v3.3 | Q1 2028 | Security & Compliance |
| v4.0 | Q3 2028 | AI-Next |

Timelines are approximate and subject to change based on priorities and contributions.
