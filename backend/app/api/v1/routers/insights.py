"""Company insights — dashboard aggregates and per-assessment results."""

from __future__ import annotations

from bson import ObjectId
from fastapi import APIRouter

from app.core.dependencies import CompanyAccess
from app.core.exceptions import NotFoundError
from app.models.assessment import Assessment
from app.models.company import Company
from app.models.question import Question
from app.models.session import ExamSession
from app.models.student import Student
from app.models.submission import Submission

router = APIRouter(tags=["Company Insights"])


def _iso(dt):
    return dt.isoformat() if dt else None


@router.get("/company/dashboard")
async def dashboard(payload: CompanyAccess):
    cid = payload.get("company_id")
    company = await Company.get(ObjectId(cid))
    assessments = await Assessment.find(Assessment.company_id == cid).sort(-Assessment.created_at).to_list()
    questions = await Question.find(Question.company_id == cid).sort(-Question.created_at).to_list()
    submissions = await Submission.find(Submission.company_id == cid).sort(-Submission.submitted_at).to_list()
    students = await Student.find({"$or": [{"company_id": cid}, {"linked_companies": cid}]}).to_list()
    active_sessions = await ExamSession.find(ExamSession.company_id == cid, ExamSession.status == "active").count()
    names = {str(s.id): s.name for s in students}
    titles = {str(a.id): a.title for a in assessments}

    by_assessment: dict[str, list[float]] = {}
    for s in submissions:
        by_assessment.setdefault(s.assessment_id, []).append(s.total_score)

    scores = [s.total_score for s in submissions]
    buckets = [0] * 5
    for sc in scores:
        buckets[min(4, int(sc // 20))] += 1

    type_counts: dict[str, int] = {}
    for q in questions:
        type_counts[q.type] = type_counts.get(q.type, 0) + 1

    return {
        "company_name": company.company_name if company else "",
        "stats": {
            "assessments": len(assessments),
            "active_assessments": sum(1 for a in assessments if a.status == "active"),
            "questions": len(questions),
            "candidates": len(students),
            "submissions": len(submissions),
            "active_sessions": active_sessions,
            "avg_score": round(sum(scores) / len(scores), 1) if scores else 0,
            "pass_rate": round(100 * sum(1 for x in scores if x >= 60) / len(scores), 1) if scores else 0,
            "flagged": sum(1 for s in submissions if (s.proctoring_summary or {}).get("total_violations", 0) > 0),
        },
        "score_distribution": [
            {"range": f"{i * 20}-{i * 20 + 20}", "count": c} for i, c in enumerate(buckets)
        ],
        "question_types": [{"type": k, "count": v} for k, v in sorted(type_counts.items())],
        "assessments": [
            {
                "id": str(a.id), "title": a.title, "description": a.description,
                "status": a.status, "duration_minutes": a.duration_minutes,
                "question_count": len(a.question_ids), "question_types": a.question_types,
                "submissions": len(by_assessment.get(str(a.id), [])),
                "avg_score": round(sum(v) / len(v), 1) if (v := by_assessment.get(str(a.id))) else None,
                "created_at": _iso(a.created_at), "scheduled_at": _iso(a.scheduled_at),
            }
            for a in assessments
        ],
        "questions": [
            {
                "id": str(q.id), "type": q.type, "title": q.title, "difficulty": q.difficulty,
                "tags": q.tags, "points": q.points, "test_case_count": len(q.test_cases or []),
                "created_at": _iso(q.created_at),
            }
            for q in questions
        ],
        "recent_submissions": [
            {
                "session_id": s.session_id, "student_name": names.get(s.student_id, "Unknown"),
                "assessment_id": s.assessment_id, "assessment_title": titles.get(s.assessment_id, ""),
                "total_score": s.total_score, "submitted_at": _iso(s.submitted_at),
                "violations": (s.proctoring_summary or {}).get("total_violations", 0),
            }
            for s in submissions[:8]
        ],
    }


@router.get("/company/results/{assessment_id}")
async def results(assessment_id: str, payload: CompanyAccess):
    cid = payload.get("company_id")
    try:
        assessment = await Assessment.get(ObjectId(assessment_id))
    except Exception:  # noqa: BLE001
        assessment = None
    if not assessment or assessment.company_id != cid:
        raise NotFoundError("Assessment", assessment_id)

    sessions = await ExamSession.find(ExamSession.assessment_id == assessment_id).to_list()
    subs = {s.session_id: s for s in await Submission.find(Submission.assessment_id == assessment_id).to_list()}
    student_ids = {s.student_id for s in sessions}
    students = {}
    for sid in student_ids:
        try:
            st = await Student.get(ObjectId(sid))
        except Exception:  # noqa: BLE001
            st = None
        if st:
            students[sid] = st
    assigned = await Student.find({"$or": [{"company_id": cid}, {"linked_companies": cid}]}).to_list()
    assigned_count = sum(1 for s in assigned if assessment_id in s.assigned_assessments)

    rows = []
    for sess in sessions:
        sub = subs.get(sess.session_id)
        st = students.get(sess.student_id)
        rows.append({
            "session_id": sess.session_id,
            "student_name": st.name if st else "Unknown",
            "student_email": st.email if st else "",
            "college_id": st.college_id if st else "",
            "status": sess.status,
            "disqualified": sess.disqualified,
            "disqualify_reason": sess.disqualify_reason,
            "total_score": sub.total_score if sub else None,
            "time_taken_minutes": sub.time_taken_minutes if sub else None,
            "submitted_at": _iso(sub.submitted_at) if sub else None,
            "started_at": _iso(sess.start_time),
            "violations": sess.violation_count,
            "proctoring_summary": sub.proctoring_summary if sub else {},
            "per_question_scores": sub.per_question_scores if sub else {},
            "proctor_log": sess.proctor_log[-50:],
        })
    rows.sort(key=lambda r: (r["total_score"] is None, -(r["total_score"] or 0)))
    scored = [r["total_score"] for r in rows if r["total_score"] is not None]
    return {
        "assessment": {
            "id": str(assessment.id), "title": assessment.title, "status": assessment.status,
            "duration_minutes": assessment.duration_minutes, "question_count": len(assessment.question_ids),
        },
        "summary": {
            "assigned": assigned_count,
            "started": len(sessions),
            "completed": len(scored),
            "avg_score": round(sum(scored) / len(scored), 1) if scored else 0,
            "top_score": max(scored) if scored else 0,
            "disqualified": sum(1 for r in rows if r["disqualified"]),
        },
        "results": rows,
    }


@router.get("/company/analytics")
async def analytics(payload: CompanyAccess):
    """Aggregates computed from real submissions — no synthetic metrics."""
    from collections import Counter, defaultdict
    from datetime import datetime as dt
    from datetime import timedelta
    from datetime import timezone as tz

    from config import OPENROUTER_API_KEY

    cid = payload.get("company_id")
    subs = await Submission.find(Submission.company_id == cid).to_list()
    sessions = await ExamSession.find(ExamSession.company_id == cid).to_list()
    questions = {str(q.id): q for q in await Question.find(Question.company_id == cid).to_list()}
    assessments = {str(a.id): a for a in await Assessment.find(Assessment.company_id == cid).to_list()}
    students = {str(s.id): s for s in await Student.find({"$or": [{"company_id": cid}, {"linked_companies": cid}]}).to_list()}

    # Submissions per day (last 14 days)
    today = dt.now(tz.utc).date()
    per_day = Counter()
    for s in subs:
        if s.submitted_at:
            per_day[s.submitted_at.date()] += 1
    timeline = []
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        day_scores = [s.total_score for s in subs if s.submitted_at and s.submitted_at.date() == d]
        timeline.append({"date": d.isoformat(), "submissions": per_day[d],
                         "avg_score": round(sum(day_scores) / len(day_scores), 1) if day_scores else None})

    # Per-question & per-type performance, verdicts, languages
    q_scores: dict[str, list[float]] = defaultdict(list)
    type_scores: dict[str, list[float]] = defaultdict(list)
    verdicts = Counter()
    langs = Counter()
    for s in subs:
        for qid, r in (s.per_question_scores or {}).items():
            sc = float(r.get("score", 0) or 0)
            q_scores[qid].append(sc)
            type_scores[r.get("type") or (questions[qid].type if qid in questions else "other")].append(sc)
            if r.get("type") == "coding":
                verdicts[r.get("status") or r.get("verdict") or "unknown"] += 1
                if r.get("language") and r.get("verdict") != "not_attempted":
                    langs[r["language"]] += 1

    per_question = sorted(
        [
            {"id": qid, "title": (questions[qid].title if qid in questions else r_title(subs, qid)),
             "type": questions[qid].type if qid in questions else "", "difficulty": questions[qid].difficulty if qid in questions else "",
             "attempts": len(v), "avg_score": round(sum(v) / len(v), 1)}
            for qid, v in q_scores.items()
        ],
        key=lambda x: x["avg_score"],
    )

    events = Counter()
    for sess in sessions:
        for e in sess.proctor_log:
            events[e.get("event", "unknown")] += 1

    per_assessment = []
    for aid, a in assessments.items():
        sc = [s.total_score for s in subs if s.assessment_id == aid]
        per_assessment.append({
            "id": aid, "title": a.title, "submissions": len(sc),
            "avg_score": round(sum(sc) / len(sc), 1) if sc else 0,
            "pass_rate": round(100 * sum(1 for x in sc if x >= 60) / len(sc), 1) if sc else 0,
        })

    top = sorted(subs, key=lambda s: -s.total_score)[:5]
    flagged = sorted([s for s in sessions if s.violation_count or s.disqualified], key=lambda s: -s.violation_count)[:5]

    return {
        "totals": {
            "submissions": len(subs),
            "sessions": len(sessions),
            "avg_score": round(sum(s.total_score for s in subs) / len(subs), 1) if subs else 0,
            "avg_time_minutes": round(sum(s.time_taken_minutes for s in subs) / len(subs), 1) if subs else 0,
            "disqualified": sum(1 for s in sessions if s.disqualified),
            "completion_rate": round(100 * len(subs) / len(sessions), 1) if sessions else 0,
        },
        "timeline": timeline,
        "by_type": [{"type": t, "avg_score": round(sum(v) / len(v), 1), "attempts": len(v)} for t, v in sorted(type_scores.items())],
        "per_question": per_question,
        "per_assessment": sorted(per_assessment, key=lambda x: -x["submissions"]),
        "verdicts": [{"verdict": k, "count": v} for k, v in verdicts.most_common()],
        "languages": [{"language": k, "count": v} for k, v in langs.most_common()],
        "proctoring_events": [{"event": k, "count": v} for k, v in events.most_common()],
        "top_candidates": [
            {"name": students[s.student_id].name if s.student_id in students else "Unknown",
             "assessment": assessments[s.assessment_id].title if s.assessment_id in assessments else "",
             "assessment_id": s.assessment_id, "score": s.total_score, "time_taken_minutes": s.time_taken_minutes}
            for s in top
        ],
        "flagged_sessions": [
            {"name": students[s.student_id].name if s.student_id in students else "Unknown",
             "assessment": assessments[s.assessment_id].title if s.assessment_id in assessments else "",
             "assessment_id": s.assessment_id, "violations": s.violation_count, "disqualified": s.disqualified,
             "reason": s.disqualify_reason}
            for s in flagged
        ],
        "ai_review_enabled": bool(OPENROUTER_API_KEY),
    }


def r_title(subs, qid):
    for s in subs:
        r = (s.per_question_scores or {}).get(qid)
        if r and r.get("title"):
            return r["title"]
    return "Deleted question"
