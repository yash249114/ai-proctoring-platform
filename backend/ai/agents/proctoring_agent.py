"""LangGraph Proctoring Agent for real-time monitoring."""

import logging
from typing import TypedDict, Annotated, Sequence, Dict, List, Any, TYPE_CHECKING
from datetime import datetime, timezone

if TYPE_CHECKING:
    from langgraph.graph import StateGraph

try:
    from langgraph.graph import StateGraph, END
    from langgraph.graph.message import add_messages
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False

try:
    from ai.vision.face_detector import FaceDetector
    from ai.vision.gaze_tracker import GazeTracker
    from ai.vision.phone_detector import PhoneDetector
    from ai.vision.audio_analyzer import AudioAnalyzer
    VISION_AVAILABLE = True
except ImportError:
    VISION_AVAILABLE = False

logger = logging.getLogger(__name__)


class ProctoringState(TypedDict):
    """State for the proctoring agent."""
    session_id: str
    frame: Any
    audio_data: Any
    face_analysis: Dict
    gaze_analysis: Dict
    phone_detection: Dict
    audio_analysis: Dict
    risk_score: float
    alerts: List[str]
    actions: List[Dict]
    timestamp: str


class ProctoringAgent:
    """LangGraph-based proctoring agent for real-time monitoring."""
    
    def __init__(self):
        if VISION_AVAILABLE:
            self.face_detector = FaceDetector()
            self.gaze_tracker = GazeTracker()
            self.phone_detector = PhoneDetector()
            self.audio_analyzer = AudioAnalyzer()
        else:
            logger.warning("Vision modules not available")
            self.face_detector = None
            self.gaze_tracker = None
            self.phone_detector = None
            self.audio_analyzer = None
        
        # Build the graph
        if LANGGRAPH_AVAILABLE:
            self.graph = self._build_graph()
        else:
            self.graph = None
            logger.warning("LangGraph not available, using fallback proctoring")
    
    def _build_graph(self):
        """Build the proctoring state machine."""
        graph = StateGraph(ProctoringState)
        
        # Add nodes
        graph.add_node("analyze_face", self.analyze_face)
        graph.add_node("analyze_gaze", self.analyze_gaze)
        graph.add_node("detect_phone", self.detect_phone)
        graph.add_node("analyze_audio", self.analyze_audio)
        graph.add_node("calculate_risk", self.calculate_risk)
        graph.add_node("take_action", self.take_action)
        
        # Define edges
        graph.set_entry_point("analyze_face")
        graph.add_edge("analyze_face", "analyze_gaze")
        graph.add_edge("analyze_gaze", "detect_phone")
        graph.add_edge("detect_phone", "analyze_audio")
        graph.add_edge("analyze_audio", "calculate_risk")
        
        # Conditional edges based on risk
        graph.add_conditional_edges(
            "calculate_risk",
            self.decide_action,
            {
                "warning": "take_action",
                "disqualify": "take_action",
                "continue": END
            }
        )
        
        graph.add_edge("take_action", END)
        
        return graph.compile()
    
    async def analyze_face(self, state: ProctoringState) -> Dict:
        """Analyze face in frame."""
        frame = state.get("frame")
        
        if frame is None:
            return {
                "face_analysis": {
                    "error": "No frame provided",
                    "no_face_alert": False,
                    "multiple_faces_alert": False
                }
            }
        
        analysis = await self.face_detector.analyze_frame(frame)
        
        return {"face_analysis": analysis}
    
    async def analyze_gaze(self, state: ProctoringState) -> Dict:
        """Analyze gaze direction."""
        frame = state.get("frame")
        
        if frame is None:
            return {
                "gaze_analysis": {
                    "error": "No frame provided",
                    "looking_away": False
                }
            }
        
        analysis = await self.gaze_tracker.track_gaze(frame)
        
        return {"gaze_analysis": analysis}
    
    async def detect_phone(self, state: ProctoringState) -> Dict:
        """Detect phone usage."""
        frame = state.get("frame")
        
        if frame is None:
            return {
                "phone_detection": {
                    "error": "No frame provided",
                    "phone_detected": False
                }
            }
        
        detection = await self.phone_detector.detect(frame)
        
        return {"phone_detection": detection}
    
    async def analyze_audio(self, state: ProctoringState) -> Dict:
        """Analyze audio for suspicious sounds."""
        audio_data = state.get("audio_data")
        
        if audio_data is None:
            return {
                "audio_analysis": {
                    "error": "No audio data",
                    "suspicious_content": False
                }
            }
        
        analysis = await self.audio_analyzer.analyze_audio(audio_data)
        
        return {"audio_analysis": analysis}
    
    async def calculate_risk(self, state: ProctoringState) -> Dict:
        """Calculate overall risk score."""
        risk_score = 0.0
        alerts = []
        
        # Face analysis
        face = state.get("face_analysis", {})
        if face.get("no_face_alert"):
            risk_score += 0.3
            alerts.append("No face detected")
        if face.get("multiple_faces_alert"):
            risk_score += 0.5
            alerts.append("Multiple faces detected")
        
        # Gaze analysis
        gaze = state.get("gaze_analysis", {})
        if gaze.get("looking_away"):
            risk_score += 0.2
            alerts.append("Looking away from screen")
        
        # Phone detection
        phone = state.get("phone_detection", {})
        if phone.get("phone_detected"):
            risk_score += 0.4
            alerts.append("Phone detected")
        
        # Audio analysis
        audio = state.get("audio_analysis", {})
        if audio.get("suspicious_content"):
            risk_score += 0.3
            alerts.append("Suspicious audio detected")
        
        # Cap risk score at 1.0
        risk_score = min(risk_score, 1.0)
        
        return {
            "risk_score": risk_score,
            "alerts": alerts,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    def decide_action(self, state: ProctoringState) -> str:
        """Decide action based on risk score."""
        risk = state.get("risk_score", 0)
        
        if risk >= 0.8:
            return "disqualify"
        elif risk >= 0.5:
            return "warning"
        else:
            return "continue"
    
    async def take_action(self, state: ProctoringState) -> Dict:
        """Take action based on risk."""
        risk = state.get("risk_score", 0)
        alerts = state.get("alerts", [])
        session_id = state.get("session_id", "")
        
        actions = []
        
        if risk >= 0.8:
            actions.append({
                "type": "disqualify",
                "reason": "; ".join(alerts),
                "risk_score": risk,
                "session_id": session_id,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        elif risk >= 0.5:
            actions.append({
                "type": "warning",
                "message": "; ".join(alerts),
                "risk_score": risk,
                "session_id": session_id,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        
        return {"actions": actions}
    
    async def process_frame(self, session_id: str, frame, audio_data=None) -> Dict:
        """Process a single frame through the agent.
        
        Args:
            session_id: Session identifier
            frame: Video frame (numpy array)
            audio_data: Optional audio data
            
        Returns:
            Processing results
        """
        initial_state = ProctoringState(
            session_id=session_id,
            frame=frame,
            audio_data=audio_data,
            face_analysis={},
            gaze_analysis={},
            phone_detection={},
            audio_analysis={},
            risk_score=0.0,
            alerts=[],
            actions=[],
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        
        if self.graph is not None:
            # Use LangGraph
            result = await self.graph.ainvoke(initial_state)
        else:
            # Fallback: run analysis sequentially
            result = await self._fallback_process(initial_state)
        
        return result
    
    async def _fallback_process(self, state: ProctoringState) -> Dict:
        """Fallback processing when LangGraph is not available."""
        # Run analyses sequentially
        face_result = await self.analyze_face(state)
        state.update(face_result)
        
        gaze_result = await self.analyze_gaze(state)
        state.update(gaze_result)
        
        phone_result = await self.detect_phone(state)
        state.update(phone_result)
        
        audio_result = await self.analyze_audio(state)
        state.update(audio_result)
        
        risk_result = await self.calculate_risk(state)
        state.update(risk_result)
        
        # Decide and take action
        action_type = self.decide_action(state)
        state["actions"] = [{"type": action_type, "risk_score": state["risk_score"]}]
        
        return state


# Singleton instance
proctoring_agent = ProctoringAgent()
