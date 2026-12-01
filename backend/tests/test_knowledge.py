"""Tests for knowledge base and student profiles."""



class TestKnowledgeBase:
    def test_singleton(self):
        from ai.knowledge.knowledge_base import knowledge_base as k1
        from ai.knowledge.knowledge_base import knowledge_base as k2
        assert k1 is k2


class TestStudentProfileManager:
    def test_singleton(self):
        from ai.knowledge.student_profiles import student_profile_manager as s1
        from ai.knowledge.student_profiles import student_profile_manager as s2
        assert s1 is s2
