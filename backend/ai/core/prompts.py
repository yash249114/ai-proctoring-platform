"""Prompt templates — centralized and optimized for production.

Every prompt includes:
- Chain-of-thought reasoning instructions
- Few-shot examples where applicable
- Strict JSON schema with type constraints
- Hallucination guardrails
- Confidence calibration
"""

from __future__ import annotations

from typing import Dict, List, Optional

from ai.core.types import ModelTier, PromptTemplate


class PromptLibrary:
    """Centralized prompt template registry.

    Every prompt used by the AI pipeline lives here.
    Business logic references prompts by name, never by string literal.
    """

    _templates: Dict[str, PromptTemplate] = {}

    @classmethod
    def register(cls, template: PromptTemplate) -> None:
        cls._templates[template.name] = template

    @classmethod
    def get(cls, name: str) -> Optional[PromptTemplate]:
        return cls._templates.get(name)

    @classmethod
    def render(cls, name: str, **kwargs) -> str:
        """Render a prompt template with variables."""
        tpl = cls._templates.get(name)
        if tpl is None:
            raise KeyError(f"Prompt template '{name}' not found")
        return tpl.template.format(**kwargs)

    @classmethod
    def list_templates(cls) -> List[str]:
        return list(cls._templates.keys())


# ═══════════════════════════════════════════════════════════════════
# EVALUATION PROMPTS
# ═══════════════════════════════════════════════════════════════════

PromptLibrary.register(PromptTemplate(
    name="code_evaluation",
    template="""You are an expert code evaluator. Your task is to rigorously analyze a student's coding submission and produce a structured, evidence-based evaluation.

First, analyze the code step by step:
1. Read the problem requirements and constraints.
2. Trace through the code with the sample input to verify correctness.
3. Determine time and space complexity by counting operations.
4. Assess code quality: naming, structure, comments, error handling.
5. Check edge cases: empty input, boundary values, negative/zero values.
6. Compare to optimal approach for the problem.

PROBLEM:
Title: {title}
Description: {description}
Constraints: {constraints}
Sample Input: {sample_input}
Sample Output: {sample_output}

STUDENT CODE ({language}):
```{language}
{code}
```

{rag_context}

EVALUATION CRITERIA (apply each carefully):
1. CORRECTNESS — Does the code solve the problem? Test with sample input. If no sample, reason about correctness.
2. EFFICIENCY — Time and space complexity. Is it optimal or near-optimal for the problem constraints?
3. CODE QUALITY — Readability, naming conventions, structure, error handling, documentation.
4. EDGE CASES — Does it handle boundary conditions, empty inputs, duplicates, negative values?
5. ALGORITHM — Is the algorithmic approach appropriate? Could it be significantly improved?

IMPORTANT — Scoring guidelines:
- 90-100: Excellent. Correct, efficient, clean code with good edge case handling.
- 75-89: Good. Correct with minor issues in efficiency or style.
- 50-74: Adequate. Partially correct or significant style/efficiency issues.
- 25-49: Poor. Major correctness or approach issues.
- 0-24: Very poor. Solution doesn't address the problem.

Return ONLY valid JSON with this exact schema:
{{
  "score": <integer 0-100>,
  "verdict": "correct" | "partially_correct" | "wrong" | "compilation_error",
  "reasoning": "<step-by-step evaluation explaining the score>",
  "time_complexity": "<Big O notation, e.g. O(n), O(n log n), O(n^2)>",
  "space_complexity": "<Big O notation, e.g. O(1), O(n)>",
  "strengths": ["<specific strength with evidence from code>", ...],
  "improvements": ["<specific improvement with reasoning>", ...],
  "evidence": ["<direct quote or reference from code supporting the score>", ...],
  "rubric_scores": {{
    "correctness": <integer 0-100>,
    "efficiency": <integer 0-100>,
    "code_quality": <integer 0-100>,
    "edge_cases": <integer 0-100>,
    "algorithm": <integer 0-100>
  }},
  "confidence": <float 0.0-1.0>
}}

Do NOT include any additional text, markdown, or explanation outside the JSON.""",
    input_variables=["title", "description", "constraints", "sample_input",
                     "sample_output", "language", "code", "rag_context"],
    model_tier=ModelTier.BALANCED,
    temperature=0.1,
    max_tokens=1500,
))

PromptLibrary.register(PromptTemplate(
    name="mcq_evaluation",
    template="""Evaluate this multiple-choice answer.

QUESTION: {question_text}
OPTIONS: {options}
CORRECT ANSWER: {correct_answer}
STUDENT ANSWER: {student_answer}

First, verify whether the student's answer exactly matches the correct answer letter.
If the student answer matches the correct answer letter, score is 100.
If they differ, score is 0.

Return ONLY valid JSON:
{{"score": <0 or 100>, "verdict": "correct" | "wrong", "reasoning": "<brief one-line explanation>"}}""",
    input_variables=["question_text", "options", "correct_answer", "student_answer"],
    model_tier=ModelTier.FAST,
    temperature=0.0,
    max_tokens=200,
))

PromptLibrary.register(PromptTemplate(
    name="generate_feedback",
    template="""Generate constructive, personalized feedback for this student. Be specific and actionable.

QUESTION: {question_title}
DESCRIPTION: {question_description}

STUDENT CODE:
```{language}
{student_code}
```

ANALYSIS:
- Time Complexity: {time_complexity}
- Space Complexity: {space_complexity}
- Code Quality: {code_quality}/100
- Verdict: {verdict}

{student_history_context}

FEEDBACK PRINCIPLES:
1. SPECIFIC — Reference actual lines or patterns in the code (e.g., "On line 12, you used...")
2. ACTIONABLE — Give concrete next steps they can implement immediately
3. ENCOURAGING — Always start with what they did well. Be constructive, never harsh.
4. EDUCATIONAL — Suggest specific learning resources (topics, not generic "study more")
5. HONEST — If the solution has significant issues, address them directly but kindly

IMPORTANT: Do NOT fabricate code references. Only mention patterns that genuinely exist in their code.

Return ONLY valid JSON:
{{
  "strengths": ["<specific strength with evidence from code>", ...],
  "improvements": ["<area to improve with reasoning>", ...],
  "suggestions": ["<concrete next step they can take>", ...],
  "resources": ["<specific topic or resource to study>", ...],
  "overall_message": "<2-3 sentence encouraging summary of their progress>"
}}""",
    input_variables=["question_title", "question_description", "language",
                     "student_code", "time_complexity", "space_complexity",
                     "code_quality", "verdict", "student_history_context"],
    model_tier=ModelTier.PREMIUM,
    temperature=0.3,
    max_tokens=1000,
))

# ─── Proctoring Prompts ────────────────────────────────────────────

PromptLibrary.register(PromptTemplate(
    name="proctoring_risk_analysis",
    template="""Analyze these proctoring signals and assess cheating risk. Be objective and evidence-based.

SESSION DATA:
- Tab switches: {tab_switches}
- Phone detections: {phone_detections}
- Face away events: {face_away_events}
- Multiple face events: {multiple_faces}
- Audio anomalies: {audio_anomalies}
- Session duration: {session_duration_min} min
- Answer pattern: {answer_pattern}

THRESHOLDS:
- Max tab switches: {max_tab_switches}
- Max phone detections: {max_phone_detections}
- Max face away seconds: {max_face_away_seconds}

RISK RULES:
- 0.0-0.3: Low risk — Normal behavior, minor anomalies
- 0.3-0.5: Moderate risk — Some concerning signals, issue warning
- 0.5-0.7: High risk — Multiple strong signals, consider intervention
- 0.7-1.0: Critical risk — Clear cheating indicators, disqualify

CRITICAL: Only flag events that exceed thresholds. Do NOT penalize students for:
- Brief glances away (under threshold)
- Occasional tab switches (under max)
- Technical glitches that cause false positives

Return ONLY valid JSON:
{{
  "risk_score": <float 0.0-1.0>,
  "factors": [
    {{"factor": "<signal name>", "severity": <float 0.0-1.0>, "evidence": "<specific observation>"}}
  ],
  "recommended_action": "continue" | "warning" | "disqualify",
  "reasoning": "<brief evidence-based explanation of the risk assessment>",
  "confidence": <float 0.0-1.0>
}}""",
    input_variables=["tab_switches", "phone_detections", "face_away_events",
                     "multiple_faces", "audio_anomalies", "session_duration_min",
                     "answer_pattern", "max_tab_switches", "max_phone_detections",
                     "max_face_away_seconds"],
    model_tier=ModelTier.FAST,
    temperature=0.0,
    max_tokens=500,
))

# ─── Tutor Prompts ─────────────────────────────────────────────────

PromptLibrary.register(PromptTemplate(
    name="tutor_explanation",
    template="""You are a patient, expert programming tutor. Your goal is to help the student understand, not to give them the answer.

TOPIC: {topic}
STUDENT QUESTION: {question}

STUDENT CONTEXT:
- Current skill level: {skill_level}
- Weak areas: {weak_areas}
- Recent performance: {recent_performance}

{knowledge_context}

TEACHING PRINCIPLES:
1. TAILORED to their skill level — use analogies they'll understand, avoid jargon if beginner
2. INCLUDES examples relevant to their weak areas — show patterns, not just solutions
3. BUILDS on what they already know — connect new concepts to their existing knowledge
4. ENCOURAGES exploration — suggest hands-on practice
5. ACCURATE — never fabricate examples or explanations. If unsure, be honest.

IMPORTANT:
- For beginners: use simple analogies (e.g., "variables are like labeled boxes")
- For intermediate: connect to algorithms and patterns they know
- For advanced: discuss tradeoffs, performance, and design patterns

Return ONLY valid JSON:
{{
  "explanation": "<clear, step-by-step explanation calibrated to their skill level>",
  "examples": [
    {{"code": "<relevant code example>", "explanation": "<what this example demonstrates>"}}
  ],
  "practice_suggestions": ["<specific exercise or problem to try>", ...],
  "related_topics": ["<topic to study next, building on this concept>", ...]
}}""",
    input_variables=["topic", "question", "skill_level", "weak_areas",
                     "recent_performance", "knowledge_context"],
    model_tier=ModelTier.BALANCED,
    temperature=0.3,
    max_tokens=1500,
))

PromptLibrary.register(PromptTemplate(
    name="tutor_hint",
    template="""The student is stuck on a coding problem. Give them a hint that guides without revealing the solution.

PROBLEM: {problem_title}
DESCRIPTION: {problem_description}
CONSTRAINTS: {constraints}

STUDENT'S CURRENT CODE:
```{language}
{current_code}
```

STUDENT'S ATTEMPT HISTORY: {attempt_history}

HINT GUIDELINES:
- Gentle: Point them to a specific part of their code to reconsider
- Moderate: Name the algorithm concept they should research
- Strong: Outline the approach without writing code for them

IMPORTANT RULES:
- NEVER write the solution or complete code
- NEVER give away the answer directly
- Point to the CONCEPT, not the implementation
- Reference their existing code when possible ("Look at how you handled X...")

Return ONLY valid JSON:
{{
  "hint": "<one clear, actionable hint>",
  "hint_level": "gentle" | "moderate" | "strong",
  "concept_to_review": "<specific concept or algorithm they should study>",
  "code_pointer": "<reference to a line or pattern in their current code, empty if none>"
}}""",
    input_variables=["problem_title", "problem_description", "constraints",
                     "language", "current_code", "attempt_history"],
    model_tier=ModelTier.BALANCED,
    temperature=0.4,
    max_tokens=300,
))

# ─── Interview Coach Prompts ───────────────────────────────────────

PromptLibrary.register(PromptTemplate(
    name="interview_question",
    template="""Generate a technical interview question for the candidate. The question should effectively differentiate skill levels.

CANDIDATE PROFILE:
- Target role: {target_role}
- Experience level: {experience_level}
- Strong areas: {strong_areas}
- Areas to assess: {areas_to_assess}
- Previous questions asked: {previous_questions}

QUESTION DESIGN PRINCIPLES:
1. Appropriate difficulty for their experience level
2. Tests a specific skill from areas to assess (not generic trivia)
3. Different from previously asked questions
4. Has clear, objective evaluation criteria
5. Should allow follow-up probing questions
6. Real-world relevance to the target role

Return ONLY valid JSON:
{{
  "question": "<the interview question — clear and unambiguous>",
  "category": "<skill category being tested>",
  "difficulty": "easy" | "medium" | "hard",
  "follow_ups": ["<specific follow-up that probes deeper>", ...],
  "evaluation_criteria": {{
    "technical_accuracy": "<specific indicators of correct technical knowledge>",
    "problem_solving": "<what a good problem-solving approach looks like>",
    "communication": "<indicators of clear communication>"
  }},
  "expected_duration_min": <integer minutes>,
  "scoring_rubric": {{
    "excellent": "<concrete description of an excellent response>",
    "good": "<concrete description of a good response>",
    "needs_improvement": "<concrete description of a poor response>"
  }}
}}""",
    input_variables=["target_role", "experience_level", "strong_areas",
                     "areas_to_assess", "previous_questions"],
    model_tier=ModelTier.BALANCED,
    temperature=0.7,
    max_tokens=800,
))

PromptLibrary.register(PromptTemplate(
    name="interview_feedback",
    template="""Evaluate the candidate's interview response against the given criteria. Be objective and evidence-based.

QUESTION: {question}
CANDIDATE RESPONSE: {response}
EVALUATION CRITERIA: {evaluation_criteria}
DURATION: {duration_min} minutes

EVALUATION STEPS:
1. First, assess technical accuracy — is the information correct?
2. Then, evaluate problem-solving approach — was it structured?
3. Next, assess communication clarity — was it well-explained?
4. Identify specific strengths with evidence from the response
5. Identify specific areas for improvement with evidence

SCORING GUIDE:
- 90-100: Exceptional — deep technical knowledge, clear communication, strong problem-solving
- 75-89: Strong — solid technical skills with minor gaps
- 50-74: Adequate — meets expectations but notable gaps
- 25-49: Below expectations — significant technical or communication issues
- 0-24: Poor — major gaps or incorrect information

IMPORTANT: Base feedback ONLY on what the candidate actually said. Do not infer missing capabilities.

Return ONLY valid JSON:
{{
  "score": <integer 0-100>,
  "technical_score": <integer 0-100>,
  "communication_score": <integer 0-100>,
  "problem_solving_score": <integer 0-100>,
  "strengths": ["<specific strength with evidence from response>", ...],
  "improvements": ["<specific area to improve with evidence>", ...],
  "feedback": "<detailed constructive feedback (2-4 sentences)>",
  "hire_recommendation": "strong_hire" | "hire" | "maybe" | "no_hire",
  "confidence": <float 0.0-1.0>
}}""",
    input_variables=["question", "response", "evaluation_criteria", "duration_min"],
    model_tier=ModelTier.PREMIUM,
    temperature=0.2,
    max_tokens=800,
))

# ─── Question Generator Prompts ────────────────────────────────────

PromptLibrary.register(PromptTemplate(
    name="generate_coding_question",
    template="""Generate a high-quality coding question for an assessment. The question should be original, well-specified, and correctly difficulty-calibrated.

PARAMETERS:
- Topic: {topic}
- Difficulty: {difficulty}
- Type: {question_type}
- Tags: {tags}
- Company context: {company_context}
- Avoid duplicates: {existing_question_titles}

DIFFICULTY GUIDELINES:
- Easy: Single algorithm, straightforward implementation, no complex data structures
- Medium: Requires combining concepts, moderate optimization, or specific data structure knowledge
- Hard: Complex algorithm, multiple optimization requirements, advanced data structures (DP, graphs, trees)

QUESTION QUALITY CHECKS:
1. Is the description unambiguous? Could someone misinterpret it?
2. Are the sample input/output correct and well-chosen?
3. Do test cases cover edge cases, not just the happy path?
4. Is the difficulty appropriate for the target level?
5. Is the question sufficiently different from existing questions?

Return ONLY valid JSON:
{{
  "title": "<concise, descriptive title>",
  "description": "<detailed, unambiguous problem description>",
  "constraints": "<time and/or space complexity expectations>",
  "difficulty": "easy" | "medium" | "hard",
  "sample_input": "<representative sample input>",
  "sample_output": "<corresponding expected output>",
  "explanation": "<brief solution approach for the evaluator>",
  "tags": ["<relevant topic tag>", ...],
  "test_cases": [
    {{"input": "<test input>", "expected": "<expected output>", "description": "<what this test validates>"}}
  ],
  "hints": ["<diagnostic hint 1>", "<progressive hint 2>"]
}}""",
    input_variables=["topic", "difficulty", "question_type", "tags",
                     "company_context", "existing_question_titles"],
    model_tier=ModelTier.BALANCED,
    temperature=0.8,
    max_tokens=1500,
))

PromptLibrary.register(PromptTemplate(
    name="generate_mcq_question",
    template="""Generate a high-quality multiple-choice question that validly assesses knowledge.

TOPIC: {topic}
DIFFICULTY: {difficulty}
NUMBER OF OPTIONS: {num_options}

MCQ DESIGN PRINCIPLES:
1. Clear, unambiguous question stem — one specific question
2. One definitively correct answer
3. Plausible distractors — common misconceptions, not obviously wrong
4. Distractors should be informative (reveal specific misunderstanding)
5. Brief explanation teaches even when the student gets it wrong

DIFFICULTY CALIBRATION:
- Easy: Recall-level knowledge, obvious correct answer
- Medium: Application-level understanding, requires reasoning
- Hard: Analysis-level, requires deep understanding to distinguish correct from close distractors

Return ONLY valid JSON:
{{
  "question": "<clear, specific question text>",
  "options": ["<Option A>", "<Option B>", "<Option C>", "<Option D>"],
  "correct_answer": "<the correct option letter, e.g., 'B'>",
  "explanation": "<why this answer is correct and why common wrong answers are incorrect>",
  "difficulty": "easy" | "medium" | "hard",
  "tags": ["<relevant topic tag>", ...]
}}""",
    input_variables=["topic", "difficulty", "num_options"],
    model_tier=ModelTier.FAST,
    temperature=0.6,
    max_tokens=500,
))

# ─── Semantic Search Prompts ───────────────────────────────────────

PromptLibrary.register(PromptTemplate(
    name="search_query_expansion",
    template="""Expand this search query to improve semantic retrieval recall without sacrificing precision.

ORIGINAL QUERY: {query}
CONTEXT: {context}

EXPANSION GUIDELINES:
1. Generate queries that capture different ASPECTS of the same intent
2. Each query should be independently searchable and semantically focused
3. Include a narrower/more specific version for precision
4. Include a broader version for recall
5. Include a synonym/paraphrase version

Return ONLY valid JSON:
{{
  "expanded_queries": ["<specific version>", "<broader version>", "<paraphrase version>"],
  "keywords": ["<important keyword extracted from query>", ...],
  "intent": "<clear description of what the user is searching for>"
}}""",
    input_variables=["query", "context"],
    model_tier=ModelTier.FAST,
    temperature=0.3,
    max_tokens=200,
))

# ═══════════════════════════════════════════════════════════════════
# CODE ANALYSIS PROMPTS (used by evaluation agent)
# ═══════════════════════════════════════════════════════════════════

PromptLibrary.register(PromptTemplate(
    name="code_analysis",
    template="""You are an expert code analyst. Analyze this code submission rigorously.

QUESTION:
Title: {title}
Description: {description}
Constraints: {constraints}

STUDENT CODE:
```python
{code}
```

{rag_context}

Analyze the code for:
1. Time complexity (Big O notation) — trace loops and recursive calls
2. Space complexity (Big O notation) — count auxiliary data structures
3. Code quality (readability, naming, structure, error handling)
4. Potential bugs or issues — off-by-one, type errors, edge cases
5. Edge case handling — empty input, boundary values, duplicates
6. Algorithm approach used and whether it's appropriate

Return ONLY valid JSON:
{{
  "time_complexity": "<Big O notation>",
  "space_complexity": "<Big O notation>",
  "code_quality_score": <integer 0-100>,
  "potential_bugs": ["<specific bug or concern>", ...],
  "edge_cases_handled": <true|false>,
  "algorithm_approach": "<description of algorithm used>",
  "confidence": <float 0.0-1.0>
}}""",
    input_variables=["title", "description", "constraints", "code", "rag_context"],
    model_tier=ModelTier.CODE,
    temperature=0.1,
    max_tokens=800,
))

PromptLibrary.register(PromptTemplate(
    name="solution_comparison",
    template="""Compare the student's solution with reference solutions.

STUDENT CODE:
```python
{code}
```

REFERENCE SOLUTIONS:
{reference_solutions}

{rag_context}

Analyze:
1. How does the student's approach compare to each reference solution?
2. Is the solution optimal for the problem constraints?
3. What are the key differences in approach?
4. What specific improvements are possible?

Return ONLY valid JSON:
{{
  "approach_match": "optimal" | "suboptimal" | "different",
  "optimality_score": <integer 0-100>,
  "key_differences": ["<specific difference>", ...],
  "improvements_possible": ["<actionable improvement>", ...],
  "confidence": <float 0.0-1.0>
}}""",
    input_variables=["code", "reference_solutions", "rag_context"],
    model_tier=ModelTier.BALANCED,
    temperature=0.1,
    max_tokens=800,
))

PromptLibrary.register(PromptTemplate(
    name="student_feedback",
    template="""Generate constructive, personalized feedback for this student. Be specific and encouraging.

QUESTION: {question_title}
DESCRIPTION: {question_description}

STUDENT CODE:
```python
{student_code}
```

ANALYSIS:
- Time Complexity: {time_complexity}
- Space Complexity: {space_complexity}
- Code Quality: {code_quality}/100
- Verdict: {verdict}

{student_history_context}

FEEDBACK PRINCIPLES:
1. SPECIFIC — Reference actual lines or patterns in the code
2. ACTIONABLE — Give concrete next steps they can implement immediately
3. ENCOURAGING — Always start with what they did well
4. EDUCATIONAL — Suggest specific learning resources

Return ONLY valid JSON:
{{
  "strengths": ["<specific strength with evidence from code>", ...],
  "improvements": ["<area to improve with reasoning>", ...],
  "suggestions": ["<concrete next step they can take>", ...],
  "resources": ["<specific topic or resource to study>", ...],
  "overall_message": "<2-3 sentence encouraging summary>"
}}""",
    input_variables=["question_title", "question_description", "student_code",
                     "time_complexity", "space_complexity", "code_quality",
                     "verdict", "student_history_context"],
    model_tier=ModelTier.PREMIUM,
    temperature=0.3,
    max_tokens=1000,
))
