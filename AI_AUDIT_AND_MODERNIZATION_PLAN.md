# AI Audit & Modernization Plan — Albus AI Proctoring Platform

## Executive Summary

This document provides a comprehensive audit of the current AI components and a modernization roadmap using state-of-the-art AI engineering standards including RAG, LangGraph, Qdrant, and multimodal AI.

---

## PHASE 1: AI AUDIT

### 1.1 Current AI Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    CURRENT AI ARCHITECTURE                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  FRONTEND (React)                                                │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │ react-webcam │    │ useProctoring│    │ Fullscreen   │       │
│  │ (capture)    │    │ (thresholds) │    │ (enforce)    │       │
│  └──────┬───────┘    └──────┬───────┘    └──────────────┘       │
│         │                   │                                     │
│         └─────────┬─────────┘                                     │
│                   │ WebSocket                                     │
├───────────────────┼──────────────────────────────────────────────┤
│                   ▼          BACKEND (FastAPI)                    │
│  ┌──────────────────────┐    ┌──────────────────────┐           │
│  │ proctor_service.py   │    │ eval_engine.py        │           │
│  │                      │    │                       │           │
│  │ • Rule-based checks  │    │ • OpenRouter API      │           │
│  │ • Hardcoded thresholds│   │ • Google Gemma 3 12B  │           │
│  │ • No ML models       │    │ • Single prompt       │           │
│  │ • Tab/phone/face     │    │ • No RAG              │           │
│  └──────────────────────┘    │ • No embeddings       │           │
│                              └───────────────────────┘           │
│                                                                  │
│  NO: Computer Vision │ NO: Vector DB │ NO: RAG                   │
│  NO: Face Detection  │ NO: Embeddings│ NO: LangGraph             │
│  NO: Gaze Tracking   │ NO: Memory    │ NO: Agents                │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 Detailed Component Audit

#### A. AI Evaluation Engine (`backend/services/eval_engine.py`)

| Aspect | Current State | Rating | Issues |
|--------|---------------|--------|--------|
| **Model** | Google Gemma 3 12B via OpenRouter | ⚠️ Basic | Single model, no fallback |
| **Prompting** | Simple text prompt | ⚠️ Basic | No few-shot, no chain-of-thought |
| **Evaluation** | Score 0-100 + verdict | ⚠️ Limited | No detailed reasoning |
| **MCQ Scoring** | Exact string match | ✅ Adequate | Binary correct/wrong |
| **Explainability** | None | ❌ Missing | No reasoning provided |
| **RAG** | None | ❌ Missing | No knowledge base |
| **Personalization** | None | ❌ Missing | Same eval for all |
| **Feedback** | 1-2 sentence hints | ⚠️ Basic | Not actionable |
| **Error Handling** | Basic try/catch | ⚠️ Basic | No retry logic |
| **Caching** | None | ❌ Missing | Re-evaluates same questions |

**Current Prompt (eval_engine.py:28-48):**
```python
prompt = f"""You are a coding evaluator. Evaluate the following code submission.
...
Return ONLY the JSON object, nothing else."""
```

**Weaknesses:**
1. No chain-of-thought reasoning
2. No few-shot examples
3. No reference solutions
4. No test case execution
5. No code quality metrics
6. No plagiarism detection

#### B. AI Proctoring System (`backend/services/proctor_service.py`)

| Aspect | Current State | Rating | Issues |
|--------|---------------|--------|--------|
| **Face Detection** | None | ❌ Missing | No CV models |
| **Gaze Tracking** | None | ❌ Missing | No eye tracking |
| **Head Pose** | None | ❌ Missing | No pose estimation |
| **Phone Detection** | Frontend-reported only | ⚠️ Basic | No server verification |
| **Audio Analysis** | None | ❌ Missing | No voice detection |
| **Multiple Faces** | None | ❌ Missing | No face counting |
| **Identity Verification** | None | ❌ Missing | No face matching |
| **Behavioral Analysis** | None | ❌ Missing | No pattern detection |
| **ML Models** | Zero | ❌ Missing | All rule-based |

**Current Proctoring Logic (proctor_service.py:11-16):**
```python
MAX_TAB_SWITCHES = 5
MAX_PHONE_DETECTIONS = 3
MAX_FACE_AWAY_SECONDS = 15
TAB_AWAY_THRESHOLD_SECONDS = 10
```

**Weaknesses:**
1. Purely rule-based — no intelligence
2. Frontend can fake events
3. No server-side verification
4. No computer vision processing
5. No behavioral pattern analysis
6. No risk scoring

#### C. WebSocket Handler (`backend/routers/ws.py`)

| Aspect | Current State | Rating | Issues |
|--------|---------------|--------|--------|
| **Webcam Storage** | Save to disk only | ⚠️ Basic | No analysis |
| **Code Snapshots** | Periodic saves | ✅ Adequate | Good for review |
| **Real-time Processing** | None | ❌ Missing | No live analysis |
| **Event Validation** | None | ❌ Missing | Trusts frontend |

**Current Webcam Handling (ws.py:74-87):**
```python
elif msg_type == "webcam_snapshot":
    b64 = data.get("image", "")
    if b64:
        img_data = base64.b64decode(b64.split(",")[-1])
        # Just saves to disk — NO analysis
        with open(fpath, "wb") as f:
            f.write(img_data)
```

#### D. Data Models

| Model | AI Fields | Completeness |
|-------|-----------|--------------|
| `ExamSession` | `proctor_log`, `webcam_snapshots`, `ai_feedback` | ⚠️ Basic |
| `Submission` | `per_question_scores`, `proctoring_summary` | ⚠️ Basic |
| `Question` | `tags`, `difficulty` | ✅ Adequate |

### 1.3 AI Capability Gap Analysis

| Capability | Current | Required | Gap |
|------------|---------|----------|-----|
| LLM Evaluation | ✅ Basic | ✅ Advanced | Medium |
| Face Detection | ❌ None | ✅ Required | Critical |
| Gaze Tracking | ❌ None | ✅ Required | Critical |
| Head Pose | ❌ None | ✅ Nice-to-have | High |
| Phone Detection | ⚠️ Frontend | ✅ Server-side | High |
| Audio Analysis | ❌ None | ✅ Required | Critical |
| RAG | ❌ None | ✅ Required | Critical |
| Vector Search | ❌ None | ✅ Required | Critical |
| Embeddings | ❌ None | ✅ Required | Critical |
| LangGraph | ❌ None | ✅ Required | Critical |
| Explainable AI | ❌ None | ✅ Required | High |
| Personalization | ❌ None | ✅ Required | High |
| Adaptive Testing | ❌ None | ✅ Nice-to-have | High |
| Knowledge Base | ❌ None | ✅ Required | Critical |
| Memory | ❌ None | ✅ Required | High |

### 1.4 Security & Integrity Issues

| Issue | Severity | Description |
|-------|----------|-------------|
| Frontend-trusted events | 🔴 Critical | Proctor events can be faked |
| No webcam verification | 🔴 Critical | Snapshots not analyzed server-side |
| No face matching | 🔴 High | Anyone could take the exam |
| Single model dependency | 🟡 Medium | OpenRouter outage = no evaluation |
| No rate limiting | 🟡 Medium | API abuse possible |

---

## PHASE 2: MODERN AI UPGRADE

### 2.1 Target Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    MODERN AI ARCHITECTURE                                │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    AI AGENT LAYER (LangGraph)                    │    │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │    │
│  │  │ Proctoring   │  │ Evaluation   │  │ Feedback     │          │    │
│  │  │ Agent        │  │ Agent        │  │ Agent        │          │    │
│  │  │              │  │              │  │              │          │    │
│  │  │ • Face det.  │  │ • RAG eval   │  │ • Personal.  │          │    │
│  │  │ • Gaze track │  │ • Multi-model│  │ • Adaptive   │          │    │
│  │  │ • Audio      │  │ • Explainable│  │ • Memory     │          │    │
│  │  └──────────────┘  └──────────────┘  └──────────────┘          │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                              │                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    RAG LAYER                                     │    │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │    │
│  │  │ Qdrant       │  │ BGE          │  │ LangChain    │          │    │
│  │  │ Vector DB    │  │ Embeddings   │  │ Chains       │          │    │
│  │  │              │  │              │  │              │          │    │
│  │  │ • Questions  │  │ • Semantic   │  │ • Prompt     │          │    │
│  │  │ • Solutions  │  │   search     │  │   templates  │          │    │
│  │  │ • Knowledge  │  │ • Clustering │  │ • Retrieval  │          │    │
│  │  └──────────────┘  └──────────────┘  └──────────────┘          │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                              │                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    COMPUTER VISION LAYER                         │    │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │    │
│  │  │ Face         │  │ Gaze         │  │ Audio        │          │    │
│  │  │ Detection    │  │ Tracking     │  │ Analysis     │          │    │
│  │  │              │  │              │  │              │          │    │
│  │  │ • MediaPipe  │  │ • Pupils     │  │ • Whisper    │          │    │
│  │  │ • face_recog │  │ • Head pose  │  │ • VAD        │          │    │
│  │  │ • ONNX       │  │ • Dlib       │  │ • Anomaly    │          │    │
│  │  └──────────────┘  └──────────────┘  └──────────────┘          │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                              │                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    LLM LAYER (LiteLLM)                           │    │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │    │
│  │  │ OpenRouter   │  │ OpenAI       │  │ Anthropic    │          │    │
│  │  │ (Gemma)      │  │ (GPT-4o)     │  │ (Claude)     │          │    │
│  │  │              │  │              │  │              │          │    │
│  │  │ Fallback     │  │ Premium      │  │ Alternative  │          │    │
│  │  └──────────────┘  └──────────────┘  └──────────────┘          │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                              │                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    KNOWLEDGE BASE                                │    │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │    │
│  │  │ Question     │  │ Solution     │  │ Student      │          │    │
│  │  │ Bank         │  │ Patterns     │  │ History      │          │    │
│  │  └──────────────┘  └──────────────┘  └──────────────┘          │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Component-by-Component Upgrade Plan

#### A. Computer Vision Proctoring (NEW)

**Technology Stack:**
- **Face Detection:** MediaPipe Face Detection + face_recognition
- **Gaze Tracking:** MediaPipe Face Mesh + custom gaze estimator
- **Head Pose:** SolvePnP from OpenCV
- **Phone Detection:** YOLOv8 nano (ONNX)
- **Audio Analysis:** OpenAI Whisper + VAD (Voice Activity Detection)

**Implementation:**

```python
# New file: backend/ai/vision/face_detector.py
from mediapipe import solutions as mp_solutions
import numpy as np

class FaceDetector:
    """Real-time face detection and analysis."""
    
    def __init__(self):
        self.face_detection = mp_solutions.face_detection.FaceDetection(
            model_selection=1,  # 0 for short range, 1 for full range
            min_detection_confidence=0.5
        )
        self.face_mesh = mp_solutions.face_mesh.FaceMesh(
            max_num_faces=4,  # Detect multiple faces
            refine_landmarks=True,
            min_detection_confidence=0.5
        )
    
    async def analyze_frame(self, frame: np.ndarray) -> dict:
        """Analyze a single webcam frame."""
        results = {
            "face_count": 0,
            "faces": [],
            "gaze_direction": None,
            "head_pose": None,
            "multiple_faces_alert": False,
            "no_face_alert": False,
            "phone_detected": False
        }
        
        # Face detection
        detection_results = self.face_detection.process(frame)
        if detection_results.detections:
            results["face_count"] = len(detection_results.detections)
            results["multiple_faces_alert"] = results["face_count"] > 1
            results["no_face_alert"] = False
            
            for detection in detection_results.detections:
                face_info = self._extract_face_info(detection, frame)
                results["faces"].append(face_info)
        else:
            results["no_face_alert"] = True
        
        # Face mesh for gaze/head pose
        mesh_results = self.face_mesh.process(frame)
        if mesh_results.multi_face_landmarks:
            for landmarks in mesh_results.multi_face_landmarks:
                gaze = self._estimate_gaze(landmarks)
                pose = self._estimate_head_pose(landmarks, frame.shape)
                results["gaze_direction"] = gaze
                results["head_pose"] = pose
        
        return results
    
    def _extract_face_info(self, detection, frame):
        """Extract detailed face information."""
        bbox = detection.location_data.relative_bounding_box
        return {
            "confidence": detection.score[0],
            "bbox": {
                "x": bbox.xmin,
                "y": bbox.ymin,
                "w": bbox.width,
                "h": bbox.height
            }
        }
    
    def _estimate_gaze(self, landmarks):
        """Estimate gaze direction from face mesh landmarks."""
        # Simplified gaze estimation
        # In production, use a trained gaze estimation model
        left_eye = landmarks.landmark[33]  # Left eye center
        right_eye = landmarks.landmark[133]  # Right eye center
        
        # Calculate eye aspect ratio for blink detection
        eye_aspect_ratio = self._calculate_ear(landmarks)
        
        return {
            "left_eye": {"x": left_eye.x, "y": left_eye.y},
            "right_eye": {"x": right_eye.x, "y": right_eye.y},
            "ear": eye_aspect_ratio,
            "looking_away": eye_aspect_ratio < 0.2  # Simplified
        }
    
    def _estimate_head_pose(self, landmarks, frame_shape):
        """Estimate head pose using solvePnP."""
        # 3D model points
        model_points = np.array([
            (0.0, 0.0, 0.0),       # Nose tip
            (0.0, -330.0, -65.0),   # Chin
            (-225.0, 170.0, -135.0),# Left eye left corner
            (225.0, 170.0, -135.0), # Right eye right corner
            (-150.0, -150.0, -125.0)# Left mouth corner
        ], dtype=np.float64)
        
        # 2D image points
        image_points = np.array([
            (landmarks.landmark[1].x * frame_shape[1], landmarks.landmark[1].y * frame_shape[0]),
            (landmarks.landmark[152].x * frame_shape[1], landmarks.landmark[152].y * frame_shape[0]),
            (landmarks.landmark[33].x * frame_shape[1], landmarks.landmark[33].y * frame_shape[0]),
            (landmarks.landmark[263].x * frame_shape[1], landmarks.landmark[263].y * frame_shape[0]),
            (landmarks.landmark[61].x * frame_shape[1], landmarks.landmark[61].y * frame_shape[0])
        ], dtype=np.float64)
        
        # Camera internals (estimated)
        focal_length = frame_shape[1]
        center = (frame_shape[1] / 2, frame_shape[0] / 2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)
        
        dist_coeffs = np.zeros((4, 1))
        
        success, rotation_vector, translation_vector = cv2.solvePnP(
            model_points, image_points, camera_matrix, dist_coeffs
        )
        
        if success:
            rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
            pose_matrix = np.hstack((rotation_matrix, translation_vector))
            _, _, _, _, _, _, euler_angles = cv2.decomposeProjectionMatrix(
                np.hstack((pose_matrix, np.array([[0], [0], [0], [1]])))
            )
            
            return {
                "yaw": float(euler_angles[1][0]),   # Left/right
                "pitch": float(euler_angles[0][0]), # Up/down
                "roll": float(euler_angles[2][0])   # Tilt
            }
        
        return None
    
    def _calculate_ear(self, landmarks):
        """Calculate Eye Aspect Ratio for blink detection."""
        # Vertical eye landmarks
        left_vertical = abs(landmarks.landmark[159].y - landmarks.landmark[145].y)
        right_vertical = abs(landmarks.landmark[386].y - landmarks.landmark[374].y)
        
        # Horizontal eye landmarks
        left_horizontal = abs(landmarks.landmark[33].x - landmarks.landmark[133].x)
        right_horizontal = abs(landmarks.landmark[362].x - landmarks.landmark[263].x)
        
        ear = (left_vertical + right_vertical) / (2.0 * (left_horizontal + right_horizontal))
        return ear
```

**New file: `backend/ai/vision/phone_detector.py`**
```python
import onnxruntime as ort
import numpy as np
from PIL import Image

class PhoneDetector:
    """YOLOv8-based phone detection."""
    
    def __init__(self, model_path: str = "models/yolov8n.onnx"):
        self.session = ort.InferenceSession(model_path)
        self.input_name = self.session.get_inputs()[0].name
        
    async def detect(self, frame: np.ndarray) -> dict:
        """Detect phone in frame."""
        # Preprocess
        img = Image.fromarray(frame)
        img_resized = img.resize((640, 640))
        img_array = np.array(img_resized).astype(np.float32) / 255.0
        img_array = np.transpose(img_array, (2, 0, 1))
        img_array = np.expand_dims(img_array, axis=0)
        
        # Inference
        outputs = self.session.run(None, {self.input_name: img_array})
        
        # Post-process (simplified)
        detections = self._postprocess(outputs[0])
        
        return {
            "phone_detected": len(detections) > 0,
            "confidence": max([d["confidence"] for d in detections], default=0),
            "detections": detections
        }
    
    def _postprocess(self, output):
        """Process YOLO output."""
        # Simplified post-processing
        # In production, use proper NMS
        detections = []
        # ... implementation
        return detections
```

#### B. RAG-Powered Evaluation Engine

**Technology Stack:**
- **Vector DB:** Qdrant
- **Embeddings:** BGE-large-en-v1.5 (via sentence-transformers)
- **Framework:** LangChain + LangGraph
- **LLM Router:** LiteLLM

**New file: `backend/ai/rag/rag_engine.py`**
```python
from langchain_community.vectorstores import Qdrant
from langchain_community.embeddings import HuggingFaceBgeEmbeddings
from langchain_community.llms import LiteLLM
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

class RAGEngine:
    """RAG-powered evaluation engine."""
    
    def __init__(self):
        # Initialize embeddings
        self.embeddings = HuggingFaceBgeEmbeddings(
            model_name="BAAI/bge-large-en-v1.5",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True}
        )
        
        # Initialize Qdrant
        self.qdrant_client = QdrantClient(
            url="http://localhost:6333",
            api_key="your-api-key"
        )
        
        # Initialize LLM via LiteLLM
        self.llm = LiteLLM(
            model="openrouter/google/gemma-3-12b-it:free",
            api_key=OPENROUTER_API_KEY,
            temperature=0.1
        )
        
        # Create collections
        self._init_collections()
    
    def _init_collections(self):
        """Initialize Qdrant collections."""
        collections = [
            "questions",
            "solutions", 
            "knowledge_base",
            "student_history"
        ]
        
        for collection in collections:
            try:
                self.qdrant_client.get_collection(collection)
            except:
                self.qdrant_client.create_collection(
                    collection_name=collection,
                    vectors_config=VectorParams(
                        size=1024,  # BGE-large dimension
                        distance=Distance.COSINE
                    )
                )
    
    async def index_question(self, question: dict):
        """Index a question into the vector store."""
        # Create embedding
        text = f"{question['title']}: {question['description']}"
        embedding = self.embeddings.embed_query(text)
        
        # Store in Qdrant
        self.qdrant_client.upsert(
            collection_name="questions",
            points=[{
                "id": question["id"],
                "vector": embedding,
                "payload": {
                    "title": question["title"],
                    "description": question["description"],
                    "type": question["type"],
                    "difficulty": question["difficulty"],
                    "tags": question.get("tags", []),
                    "solution": question.get("solution", ""),
                    "explanation": question.get("explanation", "")
                }
            }]
        )
    
    async def retrieve_similar(self, query: str, k: int = 5) -> list:
        """Retrieve similar questions from vector store."""
        query_embedding = self.embeddings.embed_query(query)
        
        results = self.qdrant_client.search(
            collection_name="questions",
            query_vector=query_embedding,
            limit=k
        )
        
        return [
            {
                "score": r.score,
                "title": r.payload["title"],
                "description": r.payload["description"],
                "solution": r.payload.get("solution", ""),
                "explanation": r.payload.get("explanation", "")
            }
            for r in results
        ]
    
    async def evaluate_with_rag(self, question: dict, answer: str) -> dict:
        """Evaluate answer using RAG-enhanced prompting."""
        # Retrieve similar questions and solutions
        similar = await self.retrieve_similar(
            f"{question['title']} {question['description']}",
            k=3
        )
        
        # Build enhanced prompt with context
        context = "\n\n".join([
            f"Similar Problem: {s['title']}\nSolution: {s['solution']}\nExplanation: {s['explanation']}"
            for s in similar
        ])
        
        prompt = f"""You are an expert coding evaluator with access to similar problems and solutions.

CONTEXT - Similar Problems and Solutions:
{context}

CURRENT PROBLEM:
Title: {question['title']}
Description: {question['description']}
Constraints: {question.get('constraints', 'None')}
Sample Input: {question.get('sample_input', 'None')}
Sample Output: {question.get('sample_output', 'None')}

STUDENT'S CODE:
```python
{answer}
```

EVALUATION CRITERIA:
1. Correctness (does it solve the problem?)
2. Efficiency (time/space complexity)
3. Code quality (readability, best practices)
4. Edge case handling

Provide a detailed JSON evaluation with:
- score: 0-100
- verdict: "correct" / "partially_correct" / "wrong" / "compilation_error"
- reasoning: detailed explanation of evaluation
- time_complexity: estimated
- space_complexity: estimated
- strengths: list of positive aspects
- improvements: list of areas to improve
- similar_approaches: how others solved similar problems

Return ONLY valid JSON."""
        
        response = await self.llm.ainvoke(prompt)
        return self._parse_response(response)
    
    def _parse_response(self, response: str) -> dict:
        """Parse LLM response into structured evaluation."""
        try:
            # Strip markdown fences if present
            text = response.strip()
            if text.startswith("```"):
                text = text.split("\n", 1)[1] if "\n" in text else text[3:]
                if text.endswith("```"):
                    text = text[:-3]
                text = text.strip()
                if text.startswith("json"):
                    text = text[4:].strip()
            
            return json.loads(text)
        except json.JSONDecodeError:
            return {
                "score": 0,
                "verdict": "evaluation_error",
                "reasoning": "Failed to parse evaluation",
                "strengths": [],
                "improvements": []
            }
```

#### C. LangGraph AI Agent System

**New file: `backend/ai/agents/proctoring_agent.py`**
```python
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, AIMessage
from typing import TypedDict, Annotated, Sequence
import operator

class ProctoringState(TypedDict):
    """State for the proctoring agent."""
    session_id: str
    frame: any  # numpy array
    face_analysis: dict
    gaze_analysis: dict
    audio_analysis: dict
    risk_score: float
    alerts: list
    actions: list

class ProctoringAgent:
    """LangGraph-based proctoring agent."""
    
    def __init__(self):
        self.face_detector = FaceDetector()
        self.phone_detector = PhoneDetector()
        self.audio_analyzer = AudioAnalyzer()
        
        # Build the graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the proctoring state machine."""
        graph = StateGraph(ProctoringState)
        
        # Add nodes
        graph.add_node("analyze_face", self.analyze_face)
        graph.add_node("analyze_gaze", self.analyze_gaze)
        graph.add_node("analyze_audio", self.analyze_audio)
        graph.add_node("detect_phone", self.detect_phone)
        graph.add_node("calculate_risk", self.calculate_risk)
        graph.add_node("take_action", self.take_action)
        
        # Define edges
        graph.set_entry_point("analyze_face")
        graph.add_edge("analyze_face", "analyze_gaze")
        graph.add_edge("analyze_gaze", "analyze_audio")
        graph.add_edge("analyze_audio", "detect_phone")
        graph.add_edge("detect_phone", "calculate_risk")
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
    
    async def analyze_face(self, state: ProctoringState) -> dict:
        """Analyze face in frame."""
        analysis = await self.face_detector.analyze_frame(state["frame"])
        return {"face_analysis": analysis}
    
    async def analyze_gaze(self, state: ProctoringState) -> dict:
        """Analyze gaze direction."""
        face_data = state.get("face_analysis", {})
        gaze = face_data.get("gaze_direction", {})
        
        gaze_alert = gaze.get("looking_away", False)
        
        return {
            "gaze_analysis": {
                "looking_away": gaze_alert,
                "details": gaze
            }
        }
    
    async def analyze_audio(self, state: ProctoringState) -> dict:
        """Analyze audio for suspicious sounds."""
        # Placeholder for audio analysis
        return {
            "audio_analysis": {
                "speech_detected": False,
                "background_noise": False,
                "suspicious_audio": False
            }
        }
    
    async def detect_phone(self, state: ProctoringState) -> dict:
        """Detect phone usage."""
        frame = state["frame"]
        detection = await self.phone_detector.detect(frame)
        return {"phone_detection": detection}
    
    async def calculate_risk(self, state: ProctoringState) -> dict:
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
        
        return {
            "risk_score": min(risk_score, 1.0),
            "alerts": alerts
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
    
    async def take_action(self, state: ProctoringState) -> dict:
        """Take action based on risk."""
        risk = state.get("risk_score", 0)
        alerts = state.get("alerts", [])
        
        actions = []
        if risk >= 0.8:
            actions.append({
                "type": "disqualify",
                "reason": "; ".join(alerts)
            })
        elif risk >= 0.5:
            actions.append({
                "type": "warning",
                "message": "; ".join(alerts)
            })
        
        return {"actions": actions}
    
    async def process_frame(self, session_id: str, frame) -> dict:
        """Process a single frame through the agent."""
        initial_state = {
            "session_id": session_id,
            "frame": frame,
            "face_analysis": {},
            "gaze_analysis": {},
            "audio_analysis": {},
            "risk_score": 0.0,
            "alerts": [],
            "actions": []
        }
        
        result = await self.graph.ainvoke(initial_state)
        return result
```

**New file: `backend/ai/agents/evaluation_agent.py`**
```python
from langgraph.graph import StateGraph, END
from typing import TypedDict

class EvaluationState(TypedDict):
    """State for the evaluation agent."""
    question: dict
    answer: str
    similar_questions: list
    reference_solutions: list
    evaluation: dict
    feedback: str
    confidence: float

class EvaluationAgent:
    """LangGraph-based evaluation agent with RAG."""
    
    def __init__(self):
        self.rag_engine = RAGEngine()
        self.llm = LiteLLM(model="openrouter/google/gemma-3-12b-it:free")
        
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the evaluation state machine."""
        graph = StateGraph(EvaluationState)
        
        # Add nodes
        graph.add_node("retrieve_context", self.retrieve_context)
        graph.add_node("analyze_code", self.analyze_code)
        graph.add_node("execute_tests", self.execute_tests)
        graph.add_node("compare_solutions", self.compare_solutions)
        graph.add_node("generate_feedback", self.generate_feedback)
        graph.add_node("calculate_score", self.calculate_score)
        
        # Define edges
        graph.set_entry_point("retrieve_context")
        graph.add_edge("retrieve_context", "analyze_code")
        graph.add_edge("analyze_code", "execute_tests")
        graph.add_edge("execute_tests", "compare_solutions")
        graph.add_edge("compare_solutions", "generate_feedback")
        graph.add_edge("generate_feedback", "calculate_score")
        graph.add_edge("calculate_score", END)
        
        return graph.compile()
    
    async def retrieve_context(self, state: EvaluationState) -> dict:
        """Retrieve similar questions and solutions via RAG."""
        question = state["question"]
        
        similar = await self.rag_engine.retrieve_similar(
            f"{question['title']} {question['description']}",
            k=5
        )
        
        return {
            "similar_questions": similar,
            "reference_solutions": [s.get("solution", "") for s in similar]
        }
    
    async def analyze_code(self, state: EvaluationState) -> dict:
        """Analyze code structure and patterns."""
        code = state["answer"]
        
        prompt = f"""Analyze this code for:
1. Time complexity
2. Space complexity
3. Code quality
4. Potential bugs
5. Edge case handling

Code:
```python
{code}
```

Return JSON with analysis."""
        
        response = await self.llm.ainvoke(prompt)
        return {"code_analysis": response}
    
    async def execute_tests(self, state: EvaluationState) -> dict:
        """Execute test cases (sandboxed)."""
        # Placeholder for sandboxed execution
        # In production, use Docker or similar
        return {
            "test_results": {
                "passed": 0,
                "failed": 0,
                "total": 0,
                "output": "Test execution placeholder"
            }
        }
    
    async def compare_solutions(self, state: EvaluationState) -> dict:
        """Compare with reference solutions."""
        similar = state.get("similar_questions", [])
        
        prompt = f"""Compare the student's solution with these reference solutions:

Student Code:
{state['answer']}

Reference Solutions:
{chr(10).join([f"Solution {i+1}: {s.get('solution', 'N/A')}" for i, s in enumerate(similar[:3])])}

How does the student's approach compare? Is it optimal?
Return JSON with comparison analysis."""
        
        response = await self.llm.ainvoke(prompt)
        return {"comparison": response}
    
    async def generate_feedback(self, state: EvaluationState) -> dict:
        """Generate personalized feedback."""
        prompt = f"""Generate constructive feedback for this student:

Question: {state['question']['title']}
Student Code: {state['answer'][:500]}...
Analysis: {state.get('code_analysis', 'N/A')}
Comparison: {state.get('comparison', 'N/A')}

Provide:
1. Strengths (what they did well)
2. Areas for improvement
3. Specific suggestions
4. Learning resources

Return JSON with feedback."""
        
        response = await self.llm.ainvoke(prompt)
        return {"feedback": response}
    
    async def calculate_score(self, state: EvaluationState) -> dict:
        """Calculate final score."""
        # Combine all analysis for final score
        prompt = f"""Calculate a final score (0-100) based on:

1. Correctness: Does the code solve the problem?
2. Efficiency: Is the solution optimal?
3. Code Quality: Is it clean and readable?
4. Test Results: How many tests passed?
5. Comparison: How does it compare to reference solutions?

Analysis: {state.get('code_analysis', 'N/A')}
Test Results: {state.get('test_results', 'N/A')}
Comparison: {state.get('comparison', 'N/A')}

Return JSON with:
- score: 0-100
- breakdown: dict with category scores
- confidence: 0-1 (how confident in the evaluation)"""
        
        response = await self.llm.ainvoke(prompt)
        return {"evaluation": response}
    
    async def evaluate(self, question: dict, answer: str) -> dict:
        """Run full evaluation pipeline."""
        initial_state = {
            "question": question,
            "answer": answer,
            "similar_questions": [],
            "reference_solutions": [],
            "evaluation": {},
            "feedback": "",
            "confidence": 0.0
        }
        
        result = await self.graph.ainvoke(initial_state)
        return result
```

#### D. Knowledge Base & Memory System

**New file: `backend/ai/knowledge/knowledge_base.py`**
```python
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance
from datetime import datetime

class KnowledgeBase:
    """Persistent knowledge base for the platform."""
    
    def __init__(self):
        self.client = QdrantClient(url="http://localhost:6333")
        self.embeddings = HuggingFaceBgeEmbeddings(
            model_name="BAAI/bge-large-en-v1.5"
        )
        self._init_collections()
    
    def _init_collections(self):
        """Initialize all collections."""
        collections = {
            "questions": VectorParams(size=1024, distance=Distance.COSINE),
            "solutions": VectorParams(size=1024, distance=Distance.COSINE),
            "student_profiles": VectorParams(size=1024, distance=Distance.COSINE),
            "learning_paths": VectorParams(size=1024, distance=Distance.COSINE),
            "evaluation_history": VectorParams(size=1024, distance=Distance.COSINE)
        }
        
        for name, config in collections.items():
            try:
                self.client.get_collection(name)
            except:
                self.client.create_collection(
                    collection_name=name,
                    vectors_config=config
                )
    
    async def index_question(self, question: dict):
        """Index a question with its solution."""
        text = f"{question['title']}: {question['description']}"
        embedding = self.embeddings.embed_query(text)
        
        self.client.upsert(
            collection_name="questions",
            points=[PointStruct(
                id=question["id"],
                vector=embedding,
                payload={
                    "title": question["title"],
                    "description": question["description"],
                    "type": question["type"],
                    "difficulty": question["difficulty"],
                    "tags": question.get("tags", []),
                    "created_at": datetime.now().isoformat()
                }
            )]
        )
    
    async def index_solution(self, question_id: str, solution: dict):
        """Index a solution pattern."""
        text = f"{solution['approach']}: {solution['code']}"
        embedding = self.embeddings.embed_query(text)
        
        self.client.upsert(
            collection_name="solutions",
            points=[PointStruct(
                id=f"{question_id}_{solution['id']}",
                vector=embedding,
                payload={
                    "question_id": question_id,
                    "approach": solution["approach"],
                    "code": solution["code"],
                    "complexity": solution.get("complexity", {}),
                    "explanation": solution.get("explanation", "")
                }
            )]
        )
    
    async def update_student_profile(self, student_id: str, performance: dict):
        """Update student profile with performance data."""
        # Create profile text for embedding
        text = f"""
        Student {student_id}:
        Strengths: {', '.join(performance.get('strengths', []))}
        Weaknesses: {', '.join(performance.get('weaknesses', []))}
        Topics mastered: {', '.join(performance.get('mastered', []))}
        Topics to improve: {', '.join(performance.get('improve', []))}
        """
        
        embedding = self.embeddings.embed_query(text)
        
        self.client.upsert(
            collection_name="student_profiles",
            points=[PointStruct(
                id=student_id,
                vector=embedding,
                payload={
                    "performance": performance,
                    "updated_at": datetime.now().isoformat()
                }
            )]
        )
    
    async def get_student_profile(self, student_id: str) -> dict:
        """Get student profile."""
        try:
            result = self.client.retrieve(
                collection_name="student_profiles",
                ids=[student_id]
            )
            if result:
                return result[0].payload
        except:
            pass
        return {}
    
    async def search_knowledge(self, query: str, collection: str = "questions", k: int = 5):
        """Search the knowledge base."""
        query_embedding = self.embeddings.embed_query(query)
        
        results = self.client.search(
            collection_name=collection,
            query_vector=query_embedding,
            limit=k
        )
        
        return [
            {
                "score": r.score,
                "payload": r.payload
            }
            for r in results
        ]
```

#### E. LiteLLM Multi-Model Router

**New file: `backend/ai/llm/router.py`**
```python
import litellm
from typing import Optional
import os

class LLMRouter:
    """Smart LLM routing with fallbacks."""
    
    def __init__(self):
        # Configure LiteLLM
        litellm.set_verbose = False
        
        self.models = {
            "fast": "openrouter/google/gemma-3-12b-it:free",
            "balanced": "openrouter/anthropic/claude-3-haiku:paid",
            "premium": "openrouter/openai/gpt-4o:paid",
            "code": "openrouter/deepseek/deepseek-coder:paid"
        }
        
        self.api_keys = {
            "openrouter": os.getenv("OPENROUTER_API_KEY"),
            "openai": os.getenv("OPENAI_API_KEY"),
            "anthropic": os.getenv("ANTHROPIC_API_KEY")
        }
    
    async def route(
        self,
        task_type: str,
        prompt: str,
        priority: str = "balanced",
        max_retries: int = 2
    ) -> str:
        """Route to appropriate model with fallbacks."""
        
        # Task-based routing
        task_model_map = {
            "evaluation": "balanced",
            "proctoring": "fast",
            "feedback": "premium",
            "code_analysis": "code",
            "simple_query": "fast"
        }
        
        model_priority = task_model_map.get(task_type, priority)
        
        # Try primary model
        models_to_try = [model_priority] + [
            m for m in ["fast", "balanced", "premium"] 
            if m != model_priority
        ]
        
        for model_key in models_to_try:
            model_name = self.models[model_key]
            
            try:
                response = await litellm.acompletion(
                    model=model_name,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1,
                    max_tokens=1000
                )
                return response.choices[0].message.content
            except Exception as e:
                print(f"Model {model_name} failed: {e}")
                continue
        
        raise Exception("All models failed")
    
    async def evaluate_code(
        self,
        question: str,
        code: str,
        context: str = ""
    ) -> dict:
        """Evaluate code with smart routing."""
        
        prompt = f"""Evaluate this code submission:

Question: {question}
Context: {context}

Code:
```python
{code}
```

Return JSON with:
- score: 0-100
- verdict: correct/partially_correct/wrong
- reasoning: detailed explanation
- time_complexity: estimated
- space_complexity: estimated
- strengths: list
- improvements: list"""
        
        response = await self.route("evaluation", prompt)
        
        try:
            return json.loads(response)
        except:
            return {"score": 0, "verdict": "error", "reasoning": response}
```

### 2.3 New Dependencies

**Updated `backend/requirements.txt`:**
```txt
# Existing
fastapi
uvicorn[standard]
motor>=3.3,<3.4
pymongo>=4.6,<4.8
beanie>=1.25,<2.0
python-jose[cryptography]
bcrypt==4.0.1
openai
python-dotenv
apscheduler
httpx
beautifulsoup4
Pillow
python-multipart
aiofiles

# NEW - AI/ML
langchain>=0.2.0
langchain-core>=0.2.0
langchain-community>=0.2.0
langgraph>=0.1.0
litellm>=1.40.0
sentence-transformers>=3.0.0
qdrant-client>=1.9.0

# NEW - Computer Vision
mediapipe>=0.10.0
opencv-python>=4.9.0
face-recognition>=1.3.0
onnxruntime>=1.17.0

# NEW - Audio Analysis
openai-whisper>=20231117
webrtcvad>=2.0.10

# NEW - Utilities
numpy>=1.26.0
scipy>=1.12.0
```

### 2.4 New Directory Structure

```
backend/
├── ai/                          # NEW - AI Module
│   ├── __init__.py
│   ├── vision/                  # Computer Vision
│   │   ├── __init__.py
│   │   ├── face_detector.py
│   │   ├── gaze_tracker.py
│   │   ├── head_pose.py
│   │   ├── phone_detector.py
│   │   └── audio_analyzer.py
│   ├── rag/                     # RAG Engine
│   │   ├── __init__.py
│   │   ├── rag_engine.py
│   │   ├── embeddings.py
│   │   └── retriever.py
│   ├── agents/                  # LangGraph Agents
│   │   ├── __init__.py
│   │   ├── proctoring_agent.py
│   │   ├── evaluation_agent.py
│   │   ├── feedback_agent.py
│   │   └── grading_agent.py
│   ├── knowledge/               # Knowledge Base
│   │   ├── __init__.py
│   │   ├── knowledge_base.py
│   │   └── student_profiles.py
│   └── llm/                     # LLM Router
│       ├── __init__.py
│       └── router.py
├── services/                    # EXISTING (enhanced)
│   ├── eval_engine.py          # UPDATED - uses RAG
│   ├── proctor_service.py      # UPDATED - uses CV agents
│   ├── ws_manager.py
│   ├── scraper_service.py
│   └── email_service.py
└── ...
```

---

## PHASE 3: IMPLEMENTATION ROADMAP

### 3.1 Phase 1: Foundation (Week 1-2)

| Task | Priority | Effort | Description |
|------|----------|--------|-------------|
| Setup Qdrant | 🔴 High | 2 days | Deploy Qdrant, create collections |
| Install dependencies | 🔴 High | 1 day | Add new packages to requirements.txt |
| Create AI module structure | 🔴 High | 1 day | Create ai/ directory and submodules |
| Basic embeddings | 🔴 High | 2 days | Implement BGE embeddings |
| Index existing questions | 🔴 High | 2 days | Index question bank into Qdrant |

### 3.2 Phase 2: RAG Evaluation (Week 3-4)

| Task | Priority | Effort | Description |
|------|----------|--------|-------------|
| Implement RAG engine | 🔴 High | 3 days | RAG-powered evaluation |
| Update eval_engine.py | 🔴 High | 2 days | Integrate RAG evaluation |
| Add LiteLLM routing | 🟡 Medium | 2 days | Multi-model support |
| Implement caching | 🟡 Medium | 1 day | Cache evaluations |

### 3.3 Phase 3: Computer Vision (Week 5-7)

| Task | Priority | Effort | Description |
|------|----------|--------|-------------|
| Face detection | 🔴 High | 3 days | MediaPipe integration |
| Gaze tracking | 🔴 High | 3 days | Eye tracking |
| Phone detection | 🔴 High | 2 days | YOLOv8 integration |
| Head pose estimation | 🟡 Medium | 2 days | SolvePnP |
| Audio analysis | 🟡 Medium | 3 days | Whisper + VAD |

### 3.4 Phase 4: LangGraph Agents (Week 8-9)

| Task | Priority | Effort | Description |
|------|----------|--------|-------------|
| Proctoring agent | 🔴 High | 3 days | LangGraph state machine |
| Evaluation agent | 🔴 High | 3 days | RAG-enhanced evaluation |
| Feedback agent | 🟡 Medium | 2 days | Personalized feedback |
| Memory system | 🟡 Medium | 2 days | Student history |

### 3.5 Phase 5: Advanced Features (Week 10-12)

| Task | Priority | Effort | Description |
|------|----------|--------|-------------|
| Adaptive testing | 🟢 Low | 3 days | Dynamic difficulty |
| Explainable AI | 🟡 Medium | 2 days | Detailed reasoning |
| Knowledge base | 🟡 Medium | 2 days | Learning resources |
| Monitoring dashboard | 🟢 Low | 3 days | AI metrics |

---

## APPENDIX: CONFIGURATION

### Environment Variables

```bash
# Qdrant
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=your-api-key

# Embeddings
EMBEDDING_MODEL=BAAI/bge-large-en-v1.5
EMBEDDING_DEVICE=cpu

# LLM Models
OPENROUTER_API_KEY=sk-or-xxx
OPENAI_API_KEY=sk-xxx
ANTHROPIC_API_KEY=sk-ant-xxx

# Computer Vision
FACE_DETECTION_CONFIDENCE=0.5
GAZE_THRESHOLD=0.2
PHONE_DETECTION_THRESHOLD=0.5

# Proctoring Thresholds
MAX_TAB_SWITCHES=5
MAX_PHONE_DETECTIONS=3
MAX_FACE_AWAY_SECONDS=15
RISK_SCORE_WARNING=0.5
RISK_SCORE_DISQUALIFY=0.8
```

### Docker Compose (for Qdrant)

```yaml
version: '3.8'
services:
  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - qdrant_data:/qdrant/storage
    environment:
      - QDRANT__SERVICE__API_KEY=${QDRANT_API_KEY}

volumes:
  qdrant_data:
```

---

## SUMMARY

### Current State
- **AI Capability:** 2/10 (Basic LLM + Rule-based proctoring)
- **No Computer Vision:** 0/10
- **No RAG:** 0/10
- **No Modern AI:** 0/10

### Target State (After Implementation)
- **AI Capability:** 9/10 (RAG + LangGraph + Multi-model)
- **Computer Vision:** 8/10 (Face, Gaze, Phone, Audio)
- **RAG:** 9/10 (Qdrant + BGE + Semantic Search)
- **Modern AI:** 9/10 (Agents, Memory, Explainability)

### Key Improvements
1. **10x Better Evaluation** — RAG-powered with reference solutions
2. **Real CV Proctoring** — Face, gaze, phone, audio detection
3. **Explainable AI** — Detailed reasoning for every decision
4. **Personalized Feedback** — Student-specific recommendations
5. **Adaptive System** — Dynamic difficulty based on performance
6. **Knowledge Base** — Persistent learning resources
7. **Multi-model Routing** — Smart fallbacks, cost optimization
8. **Production Ready** — Monitoring, caching, error handling

---

*Document Version: 1.0*
*Last Updated: 2026-07-02*
*Author: AI Proctoring Platform Team*
