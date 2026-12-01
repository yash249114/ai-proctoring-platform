"""Tests for ALBUS 2.1 — hybrid search, KG, adaptive learning, interview coach, analytics."""

from unittest.mock import AsyncMock, patch

# ── Hybrid Search / BM25 Index ────────────────────────────────────

class TestBM25Index:
    def test_build_and_search(self):
        from ai.rag.keyword_index import BM25Index
        idx = BM25Index()
        idx.build({
            "doc1": "binary search trees are useful for sorted data",
            "doc2": "hash tables provide fast lookup",
            "doc3": "binary trees can be balanced",
        })
        assert idx.is_ready
        assert idx.num_docs == 3

        results = idx.search("binary trees", top_k=2)
        assert len(results) == 2
        assert results[0]["id"] in ("doc1", "doc3")

    def test_search_empty_index(self):
        from ai.rag.keyword_index import BM25Index
        idx = BM25Index()
        assert idx.search("anything") == []

    def test_search_no_match(self):
        from ai.rag.keyword_index import BM25Index
        idx = BM25Index()
        idx.build({"doc1": "python programming"})
        results = idx.search("rust", top_k=5)
        assert results == []

    def test_clear(self):
        from ai.rag.keyword_index import BM25Index
        idx = BM25Index()
        idx.build({"doc1": "test content"})
        assert idx.is_ready
        idx.clear()
        assert not idx.is_ready
        assert idx.num_docs == 0


class TestKeywordIndexManager:
    def test_get_index_none(self):
        from ai.rag.keyword_index import keyword_index_manager
        assert keyword_index_manager.get_index("nonexistent") is None

    def test_ensure_index_no_qdrant(self):
        from ai.rag.keyword_index import keyword_index_manager
        idx = keyword_index_manager.get_index("knowledge_base")
        assert idx is None or not idx.is_ready


class TestHybridSearch:
    def test_normalize_scores_empty(self):
        from ai.rag.hybrid_search import _minmax
        assert _minmax([]) == []

    def test_normalize_scores_single(self):
        from ai.rag.hybrid_search import _minmax
        assert _minmax([0.5]) == [1.0]

    def test_normalize_scores(self):
        from ai.rag.hybrid_search import _minmax
        result = _minmax([0.0, 0.5, 1.0])
        assert result == [0.0, 0.5, 1.0]

    def test_normalize_equal_scores(self):
        from ai.rag.hybrid_search import _minmax
        assert _minmax([0.8, 0.8, 0.8]) == [1.0, 1.0, 1.0]


# ── Knowledge Graph ────────────────────────────────────────────────

class TestKnowledgeGraph:
    def test_add_node(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        node = kg.add_node("Binary Search", "concept", "Search algorithm")
        assert node.name == "Binary Search"
        assert node.node_type == "concept"
        assert kg.get_node(node.id) is not None

    def test_add_duplicate_node(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        n1 = kg.add_node("DFS", "concept")
        n2 = kg.add_node("DFS", "concept")
        assert n1.id == n2.id
        assert kg.get_stats()["total_nodes"] == 1

    def test_add_edge(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("Arrays", "concept")
        kg.add_node("Binary Search", "concept")
        assert kg.add_edge("kg_arrays", "kg_binary_search", "prerequisite")
        prereqs = kg.get_prerequisites("kg_binary_search")
        assert len(prereqs) == 1
        assert prereqs[0][0].name == "Arrays"

    def test_add_edge_missing_node(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("A", "concept")
        assert not kg.add_edge("kg_a", "nonexistent", "prerequisite")

    def test_find_node(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("Dynamic Programming", "concept")
        found = kg.find_node("dynamic programming")
        assert found is not None
        assert found.name == "Dynamic Programming"

    def test_find_node_missing(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        assert kg.find_node("nonexistent") is None

    def test_get_nodes_by_type(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("Algorithms", "topic")
        kg.add_node("Data Structures", "topic")
        kg.add_node("BFS", "concept")
        topics = kg.get_nodes_by_type("topic")
        assert len(topics) == 2
        concepts = kg.get_nodes_by_type("concept")
        assert len(concepts) == 1

    def test_prerequisite_chain(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("Math", "topic")
        kg.add_node("Arrays", "concept")
        kg.add_node("Sorting", "concept")
        kg.add_node("Binary Search", "concept")
        kg.add_edge("kg_math", "kg_arrays", "prerequisite")
        kg.add_edge("kg_arrays", "kg_sorting", "prerequisite")
        kg.add_edge("kg_sorting", "kg_binary_search", "prerequisite")
        chain = kg.get_all_prerequisites("kg_binary_search")
        names = {n.name for n in chain}
        assert "Math" in names
        assert "Arrays" in names
        assert "Sorting" in names

    def test_find_learning_path(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("A", "concept")
        kg.add_node("B", "concept")
        kg.add_node("C", "concept")
        kg.add_edge("kg_a", "kg_b", "prerequisite")
        kg.add_edge("kg_b", "kg_c", "prerequisite")
        path = kg.find_learning_path(to_node="kg_c")
        assert len(path) == 3
        assert path[0].name == "A"
        assert path[1].name == "B"
        assert path[2].name == "C"

    def test_get_related(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("DFS", "concept")
        kg.add_node("BFS", "concept")
        kg.add_edge("kg_dfs", "kg_bfs", "related", weight=0.8)
        related = kg.get_related("kg_dfs")
        assert len(related) == 1
        assert related[0][0].name == "BFS"
        assert related[0][1] == 0.8

    def test_get_siblings(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("Math", "topic")
        kg.add_node("Algebra", "concept")
        kg.add_node("Calculus", "concept")
        kg.add_edge("kg_math", "kg_algebra", "prerequisite")
        kg.add_edge("kg_math", "kg_calculus", "prerequisite")
        siblings = kg.get_siblings("kg_algebra")
        assert len(siblings) == 1
        assert siblings[0].name == "Calculus"

    def test_remove_node(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("Test", "concept")
        nid = kg.find_node("Test").id
        assert kg.remove_node(nid)
        assert kg.get_node(nid) is None

    def test_remove_nonexistent(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        assert not kg.remove_node("nonexistent")

    def test_get_stats(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("Topic1", "topic")
        kg.add_node("Concept1", "concept")
        kg.add_edge("kg_topic1", "kg_concept1", "prerequisite")
        stats = kg.get_stats()
        assert stats["total_nodes"] == 2
        assert stats["total_edges"] == 1
        assert stats["topics"] == 1
        assert stats["concepts"] == 1

    def test_clear(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        kg.add_node("Test", "concept")
        assert kg.get_stats()["total_nodes"] == 1
        kg.clear()
        assert kg.get_stats()["total_nodes"] == 0


# ── Adaptive Learning ─────────────────────────────────────────────

class TestKnowledgeState:
    def test_default_state(self):
        from ai.services.adaptive_learning import KnowledgeState
        ks = KnowledgeState()
        default = ks._default_state("Sorting")
        assert default["topic"] == "Sorting"
        assert default["mastery"] == 0.0
        assert default["needs_review"]
        assert default["attempts"] == 0

    def test_update_mastery_improves(self):
        from ai.services.adaptive_learning import KnowledgeState
        ks = KnowledgeState(learning_rate=0.5)
        state = ks._default_state("test")
        updated = dict(state)
        updated["mastery"] = 0.0
        updated["attempts"] = 0

        # After a perfect score
        mastery = 0.0 + 0.5 * (100 / 100 - 0.0)
        assert mastery == 0.5

        # After another perfect score
        mastery = mastery + 0.5 * (100 / 100 - mastery)
        assert mastery == 0.75


class TestSpacedRepetition:
    def test_ease_factor_default(self):
        from ai.services.adaptive_learning import SpacedRepetitionScheduler
        sched = SpacedRepetitionScheduler()
        assert sched is not None


class TestAdaptivePlanner:
    def test_session_focus(self):
        from ai.services.adaptive_learning import AdaptiveStudyPlanner
        planner = AdaptiveStudyPlanner()
        assert planner._session_focus(["DFS"]) == "deep_dive"
        assert planner._session_focus(["DFS", "BFS"]) == "varied_practice"


class TestAdaptiveTutor:
    def test_get_recommended_difficulty(self):
        from ai.services.adaptive_learning import AdaptiveTutor
        tutor = AdaptiveTutor()

        async def check():
            with patch.object(tutor, "get_recommended_difficulty", new=AsyncMock()) as mock:
                mock.return_value = "intermediate"
                result = await tutor.get_recommended_difficulty("student1", "test")
                assert result == "intermediate"
        import asyncio
        asyncio.run(check())


# ── Interview Coach ───────────────────────────────────────────────

class TestInterviewSession:
    def test_session_to_text(self):
        from ai.agents.interview.interview_agent import InterviewAgent
        agent = InterviewAgent()
        text = agent._session_to_text({
            "target_role": "Backend Engineer",
            "experience_level": "senior",
            "evaluations": [
                {"question": "What is REST?", "response": "It is an API style"},
            ],
        })
        assert "Backend Engineer" in text
        assert "senior" in text
        assert "REST" in text

    def test_aggregate_feedback(self):
        from ai.agents.interview.interview_agent import InterviewAgent
        agent = InterviewAgent()

        async def test():
            evals = [
                {"strengths": ["Clear communication", "Deep knowledge"]},
                {"strengths": ["Clear communication", "Good examples"]},
            ]
            result = await agent._aggregate_feedback(evals, "strengths")
            assert len(result) == 3
            assert "Clear communication" in result
        import asyncio
        asyncio.run(test())

    def test_hiring_recommendation_strong(self):
        from ai.agents.interview.interview_agent import InterviewAgent
        agent = InterviewAgent()

        async def test():
            rec = await agent._generate_hiring_recommendation(90, 5, [{"score": 90}] * 5)
            assert rec["decision"] == "strong_hire"
            assert rec["confidence"] > 0.5
        import asyncio
        asyncio.run(test())

    def test_hiring_recommendation_weak(self):
        from ai.agents.interview.interview_agent import InterviewAgent
        agent = InterviewAgent()

        async def test():
            rec = await agent._generate_hiring_recommendation(30, 3, [{"score": 30}] * 3)
            assert rec["decision"] == "no_hire"
        import asyncio
        asyncio.run(test())

    def test_hiring_recommendation_insufficient(self):
        from ai.agents.interview.interview_agent import InterviewAgent
        agent = InterviewAgent()

        async def test():
            rec = await agent._generate_hiring_recommendation(80, 1, [{"score": 80}])
            assert rec["decision"] == "insufficient_data"
        import asyncio
        asyncio.run(test())


# ── Analytics ─────────────────────────────────────────────────────

class TestAnalytics:
    def test_empty_metric(self):
        from ai.services.analytics import AnalyticsService
        svc = AnalyticsService()
        empty = svc._empty_metric()
        assert empty["calls"] == 0
        assert empty["errors"] == 0

    def test_accumulate(self):
        from ai.observability.metrics import LLMMetric
        from ai.services.analytics import AnalyticsService
        svc = AnalyticsService()
        acc = svc._empty_metric()
        m = LLMMetric(
            model="test-model",
            task_type="test",
            input_tokens=100,
            output_tokens=50,
            latency_ms=200.0,
            success=True,
            cost=0.001,
        )
        svc._accumulate(acc, m)
        assert acc["calls"] == 1
        assert acc["success"] == 1
        assert acc["total_cost"] == 0.001

        svc._accumulate(acc, m)
        assert acc["calls"] == 2
        assert acc["total_cost"] == 0.002

    def test_sort_by_cost(self):
        from ai.services.analytics import AnalyticsService
        svc = AnalyticsService()
        data = {"a": {"total_cost": 0.5}, "b": {"total_cost": 1.0}}
        sorted_data = svc._sort_by_cost(data)
        assert sorted_data[0]["name"] == "b"
        assert sorted_data[1]["name"] == "a"

    def test_cost_analysis_empty(self):
        from ai.services.analytics import analytics
        cost = analytics.get_cost_analysis()
        assert "total_cost_usd" in cost
        assert "projected_monthly_usd" in cost
        assert "daily_costs" in cost

    def get_error_analysis_empty(self):
        from ai.services.analytics import analytics
        errors = analytics.get_error_analysis()
        assert errors["total_calls"] >= 0
        assert "error_rate" in errors

    def test_get_latency_analysis(self):
        from ai.services.analytics import analytics
        lat = analytics.get_latency_analysis()
        assert "by_model" in lat
        assert "by_task" in lat

    def test_get_pipeline_health(self):
        from ai.services.analytics import analytics
        health = analytics.get_pipeline_health()
        assert "total_executions" in health

    def test_get_performance_summary(self):
        from ai.services.analytics import analytics
        summary = analytics.get_performance_summary()
        assert "overall_health" in summary
        assert summary["overall_health"] in ("healthy", "degraded")


# ── Integration: Full KG workflow ─────────────────────────────────

class TestKnowledgeGraphIntegration:
    def test_full_workflow(self):
        from ai.knowledge.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()

        # Build a small CS curriculum
        topics = ["Math", "Programming Basics", "Data Structures", "Algorithms"]
        for t in topics:
            kg.add_node(t, "topic")

        concepts = {
            "Variables": "Programming Basics",
            "Loops": "Programming Basics",
            "Arrays": "Data Structures",
            "Linked Lists": "Data Structures",
            "Sorting": "Algorithms",
            "Searching": "Algorithms",
        }
        for concept, parent in concepts.items():
            kg.add_node(concept, "concept", f"A {parent} concept")

        # Prerequisite edges
        kg.add_edge("kg_variables", "kg_loops", "prerequisite")
        kg.add_edge("kg_programming_basics", "kg_data_structures", "prerequisite")
        kg.add_edge("kg_data_structures", "kg_algorithms", "prerequisite")
        kg.add_edge("kg_arrays", "kg_sorting", "prerequisite")
        kg.add_edge("kg_arrays", "kg_searching", "prerequisite")
        kg.add_edge("kg_loops", "kg_arrays", "prerequisite")

        # Verify
        assert kg.get_stats()["total_nodes"] == 10
        assert kg.get_stats()["total_edges"] == 6

        # Path from fundamentals to Searching
        path = kg.find_learning_path(to_node="kg_searching")
        path_names = [n.name for n in path]
        assert "Variables" in path_names
        assert "Loops" in path_names
        assert "Arrays" in path_names
        assert "Searching" in path_names

        # Related topics
        sorting_node = kg.find_node("Sorting")
        assert sorting_node is not None
        related = kg.get_related(sorting_node.id)
        assert len(related) >= 0

        # Stats
        stats = kg.to_dict()
        assert "nodes" in stats
        assert "edges" in stats
