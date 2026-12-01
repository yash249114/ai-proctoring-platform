"""Knowledge Graph — topic-concept relationships and prerequisite mapping.

Maintains a directed graph of learning topics, concepts, and skills
with typed relationships for adaptive learning path generation.
"""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from ai.core.types import TaskType
from ai.llm.router import llm_router

logger = logging.getLogger(__name__)


@dataclass
class GraphNode:
    """A node in the knowledge graph (topic, concept, or skill)."""
    id: str
    name: str
    node_type: str = "concept"  # topic, concept, skill
    description: str = ""
    difficulty: str = "intermediate"  # beginner, intermediate, advanced
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@dataclass
class GraphEdge:
    """A directed edge between two graph nodes."""
    source: str
    target: str
    edge_type: str = "prerequisite"  # prerequisite, related, is_a, requires_mastery
    weight: float = 1.0
    description: str = ""
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class KnowledgeGraph:
    """Directed knowledge graph for learning relationships.

    Supports prerequisite chains, related topics, and learning path
    generation through BFS/DFS traversal.
    """

    def __init__(self):
        self._nodes: Dict[str, GraphNode] = {}
        self._out_edges: Dict[str, List[GraphEdge]] = {}  # source -> [...]
        self._in_edges: Dict[str, List[GraphEdge]] = {}   # target -> [...]

    # ── Node Management ────────────────────────────────────────────

    def add_node(
        self,
        name: str,
        node_type: str = "concept",
        description: str = "",
        difficulty: str = "intermediate",
        metadata: Optional[Dict[str, Any]] = None,
        node_id: Optional[str] = None,
    ) -> GraphNode:
        nid = node_id or self._make_id(name)
        if nid in self._nodes:
            return self._nodes[nid]

        node = GraphNode(
            id=nid,
            name=name,
            node_type=node_type,
            description=description,
            difficulty=difficulty,
            metadata=metadata or {},
        )
        self._nodes[nid] = node
        self._out_edges.setdefault(nid, [])
        self._in_edges.setdefault(nid, [])
        return node

    def get_node(self, node_id: str) -> Optional[GraphNode]:
        return self._nodes.get(node_id)

    def find_node(self, name: str) -> Optional[GraphNode]:
        for node in self._nodes.values():
            if node.name.lower() == name.lower():
                return node
        return None

    def get_nodes_by_type(self, node_type: str) -> List[GraphNode]:
        return [n for n in self._nodes.values() if n.node_type == node_type]

    def remove_node(self, node_id: str) -> bool:
        if node_id not in self._nodes:
            return False
        del self._nodes[node_id]
        self._out_edges.pop(node_id, None)
        self._in_edges.pop(node_id, None)
        for edges in self._out_edges.values():
            edges[:] = [e for e in edges if e.target != node_id]
        for edges in self._in_edges.values():
            edges[:] = [e for e in edges if e.source != node_id]
        return True

    # ── Edge Management ────────────────────────────────────────────

    def add_edge(
        self,
        source: str,
        target: str,
        edge_type: str = "prerequisite",
        weight: float = 1.0,
        description: str = "",
    ) -> bool:
        if source not in self._nodes or target not in self._nodes:
            logger.warning("Cannot add edge: source=%s or target=%s not found", source, target)
            return False

        edge = GraphEdge(
            source=source,
            target=target,
            edge_type=edge_type,
            weight=weight,
            description=description or f"{edge_type}: {source} -> {target}",
        )
        self._out_edges.setdefault(source, []).append(edge)
        self._in_edges.setdefault(target, []).append(edge)
        return True

    # ── Query Methods ──────────────────────────────────────────────

    def get_prerequisites(self, node_id: str) -> List[Tuple[GraphNode, GraphEdge]]:
        """Get direct prerequisite nodes (incoming prerequisite edges)."""
        results = []
        for edge in self._in_edges.get(node_id, []):
            if edge.edge_type in ("prerequisite", "requires_mastery"):
                src = self._nodes.get(edge.source)
                if src:
                    results.append((src, edge))
        return results

    def get_all_prerequisites(self, node_id: str, depth: int = 5) -> List[GraphNode]:
        """Get full prerequisite chain via BFS."""
        visited: Set[str] = set()
        queue: deque = deque()
        chain: List[GraphNode] = []

        queue.append((node_id, 0))
        visited.add(node_id)

        while queue:
            current, d = queue.popleft()
            if d >= depth:
                continue
            for edge in self._in_edges.get(current, []):
                if edge.edge_type in ("prerequisite", "requires_mastery"):
                    if edge.source not in visited:
                        visited.add(edge.source)
                        node = self._nodes.get(edge.source)
                        if node:
                            chain.append(node)
                            queue.append((edge.source, d + 1))

        return chain

    def get_dependents(self, node_id: str) -> List[Tuple[GraphNode, GraphEdge]]:
        """Get nodes that depend on this node."""
        results = []
        for edge in self._out_edges.get(node_id, []):
            tgt = self._nodes.get(edge.target)
            if tgt:
                results.append((tgt, edge))
        return results

    def get_related(self, node_id: str) -> List[Tuple[GraphNode, float]]:
        """Get related nodes (via 'related' edges)."""
        results = []
        seen: Set[str] = set()

        for edge in self._out_edges.get(node_id, []):
            if edge.edge_type == "related" and edge.target not in seen:
                seen.add(edge.target)
                tgt = self._nodes.get(edge.target)
                if tgt:
                    results.append((tgt, edge.weight))

        for edge in self._in_edges.get(node_id, []):
            if edge.edge_type == "related" and edge.source not in seen:
                seen.add(edge.source)
                src = self._nodes.get(edge.source)
                if src:
                    results.append((src, edge.weight))

        results.sort(key=lambda x: x[1], reverse=True)
        return results

    def find_learning_path(
        self,
        to_node: str,
        from_node: Optional[str] = None,
    ) -> List[GraphNode]:
        """Find learning path from from_node (or fundamentals) to to_node.

        Uses topological traversal through prerequisite chains.
        Returns ordered list of nodes to study.
        """
        if to_node not in self._nodes:
            return []

        prereqs = self.get_all_prerequisites(to_node)

        if from_node:
            pruned = []
            in_path = False
            for node in reversed(prereqs):
                if node.id == from_node:
                    in_path = True
                if in_path:
                    pruned.append(node)
            prereqs = pruned

        target = self._nodes[to_node]
        prereqs.reverse()
        prereqs.append(target)
        return prereqs

    def get_siblings(self, node_id: str) -> List[GraphNode]:
        """Get nodes that share common prerequisites."""
        if node_id not in self._nodes:
            return []

        prereq_ids = {
            edge.source
            for edge in self._in_edges.get(node_id, [])
            if edge.edge_type in ("prerequisite", "requires_mastery")
        }
        siblings: Dict[str, GraphNode] = {}
        for pid in prereq_ids:
            for edge in self._out_edges.get(pid, []):
                if edge.target != node_id and edge.edge_type in ("prerequisite", "requires_mastery"):
                    node = self._nodes.get(edge.target)
                    if node:
                        siblings[edge.target] = node
        return list(siblings.values())

    # ── LLM-Powered Extraction ─────────────────────────────────────

    async def extract_from_knowledge_base(
        self,
        collections: Optional[List[str]] = None,
    ) -> int:
        """Auto-extract nodes and relationships from Qdrant knowledge articles.

        Uses LLM to identify topics, concepts, prerequisites, and related
        relationships from stored knowledge content.

        Args:
            collections: Which collections to scan (default: knowledge_base).

        Returns:
            Number of nodes added.
        """
        from ai.rag.qdrant_store import qdrant_store

        if collections is None:
            collections = ["knowledge_base"]

        added = 0

        for collection in collections:
            offset = None
            while True:
                result = await qdrant_store.scroll(collection, limit=50, offset=offset)
                points = result.get("points", [])

                for point in points:
                    payload = point.get("payload", {})
                    title = payload.get("title", "") or payload.get("name", "")
                    content = payload.get("content", "") or payload.get("description", "")
                    if not title and not content:
                        continue

                    n = await self._extract_from_text(
                        title=title,
                        content=content,
                        source_collection=collection,
                        source_id=point["id"],
                    )
                    added += n

                next_offset = result.get("next_offset")
                if not next_offset:
                    break
                offset = next_offset

        logger.info("Extracted %d nodes from knowledge base", added)
        return added

    async def _extract_from_text(
        self,
        title: str,
        content: str,
        source_collection: str,
        source_id: str,
    ) -> int:
        """Extract concepts and relationships from a single text."""
        if len(content) < 50:
            return 0

        text = f"Title: {title}\nContent: {content[:2000]}"

        try:
            result = await llm_router.complete_json(
                task=TaskType.TUTORING,
                messages=[{
                    "role": "user",
                    "content": f"""Extract learning concepts and relationships from this text.

Return a JSON object with:
- "topic": the main topic (string)
- "concepts": list of concept names found in the text
- "prerequisites": list of prerequisite concepts that should be learned before this
- "related_topics": list of related topics
- "difficulty": "beginner", "intermediate", or "advanced"

Text:
{text}

Return ONLY valid JSON.""",
                }],
                temperature=0.3,
                max_tokens=500,
            )

            if not isinstance(result, dict):
                return 0

            added = 0
            topic_name = result.get("topic", "").strip()
            if topic_name and not self.find_node(topic_name):
                self.add_node(
                    name=topic_name,
                    node_type="topic",
                    description=f"Extracted from: {title}",
                    difficulty=result.get("difficulty", "intermediate"),
                    metadata={"source_collection": source_collection, "source_id": source_id},
                )
                added += 1

            main_node = self.find_node(topic_name) if topic_name else None
            if not main_node:
                return added

            for concept_name in result.get("concepts", []):
                cname = concept_name.strip()
                if cname and not self.find_node(cname):
                    self.add_node(
                        name=cname,
                        node_type="concept",
                        description=f"From topic: {topic_name}",
                        difficulty=result.get("difficulty", "intermediate"),
                        metadata={"source": "extracted", "source_id": source_id},
                    )
                    added += 1

                cn = self.find_node(cname)
                if cn:
                    self.add_edge(
                        source=cn.id, target=main_node.id,
                        edge_type="related", weight=0.7,
                    )

            for prereq_name in result.get("prerequisites", []):
                pname = prereq_name.strip()
                if pname and not self.find_node(pname):
                    self.add_node(name=pname, node_type="concept", difficulty="beginner")
                    added += 1

                pn = self.find_node(pname)
                if pn:
                    self.add_edge(
                        source=pn.id, target=main_node.id,
                        edge_type="prerequisite", weight=0.9,
                        description=f"Required before {topic_name}",
                    )

            for related_name in result.get("related_topics", []):
                rname = related_name.strip()
                rn = self.find_node(rname)
                if not rn:
                    self.add_node(name=rname, node_type="topic")
                    added += 1
                    rn = self.find_node(rname)
                if rn and main_node:
                    self.add_edge(
                        source=main_node.id, target=rn.id,
                        edge_type="related", weight=0.5,
                    )

            return added

        except Exception as e:
            logger.debug("Extraction failed for '%s': %s", title, e)
            return 0

    async def suggest_prerequisites(self, node_name: str) -> List[str]:
        """Use LLM to suggest prerequisites for a concept."""
        node = self.find_node(node_name)
        if not node:
            return []

        existing = {n.name for n, _ in self.get_prerequisites(node.id)}

        try:
            result = await llm_router.complete_json(
                task=TaskType.TUTORING,
                messages=[{
                    "role": "user",
                    "content": f"""What are the prerequisite concepts for learning "{node_name}"?

Return a JSON object with:
- "prerequisites": list of concept names ordered from foundational to advanced
- "difficulty": "beginner", "intermediate", or "advanced"

Return ONLY valid JSON.""",
                }],
                temperature=0.3,
                max_tokens=300,
            )

            prereqs = result.get("prerequisites", []) if isinstance(result, dict) else []
            return [p for p in prereqs if p not in existing]

        except Exception as e:
            logger.debug("Prerequisite suggestion failed: %s", e)
            return []

    # ── Serialization ──────────────────────────────────────────────

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": {
                nid: {
                    "id": n.id,
                    "name": n.name,
                    "type": n.node_type,
                    "difficulty": n.difficulty,
                    "description": n.description,
                    "metadata": n.metadata,
                }
                for nid, n in self._nodes.items()
            },
            "edges": [
                {
                    "source": e.source,
                    "target": e.target,
                    "type": e.edge_type,
                    "weight": e.weight,
                    "description": e.description,
                }
                for edges in self._out_edges.values()
                for e in edges
            ],
        }

    def get_stats(self) -> Dict[str, Any]:
        type_counts: Dict[str, int] = {}
        for node in self._nodes.values():
            type_counts[node.node_type] = type_counts.get(node.node_type, 0) + 1

        edge_type_counts: Dict[str, int] = {}
        for edges in self._out_edges.values():
            for e in edges:
                edge_type_counts[e.edge_type] = edge_type_counts.get(e.edge_type, 0) + 1

        return {
            "total_nodes": len(self._nodes),
            "total_edges": sum(len(e) for e in self._out_edges.values()),
            "nodes_by_type": type_counts,
            "edges_by_type": edge_type_counts,
            "topics": len(self.get_nodes_by_type("topic")),
            "concepts": len(self.get_nodes_by_type("concept")),
            "skills": len(self.get_nodes_by_type("skill")),
        }

    def clear(self):
        self._nodes.clear()
        self._out_edges.clear()
        self._in_edges.clear()

    @staticmethod
    def _make_id(name: str) -> str:
        import re
        base = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        return f"kg_{base}" if base else f"kg_{hash(name) % 10000}"


knowledge_graph = KnowledgeGraph()
