"""Gaze Tracking module for proctoring."""

from typing import Dict, Optional
import numpy as np

try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False


class GazeTracker:
    """Advanced gaze tracking for attention monitoring."""
    
    def __init__(self):
        if MEDIAPIPE_AVAILABLE:
            self.mp_face_mesh = mp.solutions.face_mesh
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5
            )
        else:
            self.face_mesh = None
        
        # Gaze history for smoothing
        self.gaze_history = []
        self.history_size = 10
    
    async def track_gaze(self, frame: np.ndarray) -> Dict:
        """Track gaze direction and attention level.
        
        Args:
            frame: numpy array (RGB format)
            
        Returns:
            Dictionary with gaze tracking results
        """
        if not MEDIAPIPE_AVAILABLE or self.face_mesh is None:
            return self._get_fallback_result()
        
        try:
            results = self.face_mesh.process(frame)
            
            if not results.multi_face_landmarks:
                return {
                    "gaze_direction": "unknown",
                    "attention_level": 0.0,
                    "looking_at_screen": False,
                    "error": "No face detected"
                }
            
            landmarks = results.multi_face_landmarks[0]
            
            # Calculate gaze metrics
            gaze_data = self._analyze_gaze(landmarks, frame.shape)
            
            # Update history for smoothing
            self.gaze_history.append(gaze_data)
            if len(self.gaze_history) > self.history_size:
                self.gaze_history.pop(0)
            
            # Calculate attention level
            attention = self._calculate_attention_level()
            
            return {
                "gaze_direction": gaze_data["direction"],
                "x_offset": gaze_data["x_offset"],
                "y_offset": gaze_data["y_offset"],
                "attention_level": attention,
                "looking_at_screen": gaze_data["looking_at_screen"],
                "blink_rate": self._calculate_blink_rate(),
                "saccade_detected": self._detect_saccade()
            }
        
        except Exception as e:
            print(f"Gaze tracking error: {e}")
            return self._get_fallback_result()
    
    def _analyze_gaze(self, landmarks, frame_shape: tuple) -> Dict:
        """Analyze gaze direction from face landmarks."""
        # Key landmarks for gaze estimation
        left_eye_inner = landmarks.landmark[133]
        left_eye_outer = landmarks.landmark[33]
        left_eye_center = landmarks.landmark[468]  # Refined landmark
        
        right_eye_inner = landmarks.landmark[362]
        right_eye_outer = landmarks.landmark[263]
        right_eye_center = landmarks.landmark[473]  # Refined landmark
        
        nose_tip = landmarks.landmark[1]
        
        # Calculate iris position relative to eye corners
        left_iris_x = (left_eye_center.x - left_eye_inner.x) / (left_eye_outer.x - left_eye_inner.x)
        right_iris_x = (right_eye_center.x - right_eye_inner.x) / (right_eye_outer.x - right_eye_inner.x)
        
        avg_iris_x = (left_iris_x + right_iris_x) / 2
        
        # Calculate vertical gaze
        left_iris_y = (left_eye_center.y - landmarks.landmark[159].y) / (landmarks.landmark[145].y - landmarks.landmark[159].y)
        right_iris_y = (right_eye_center.y - landmarks.landmark[386].y) / (landmarks.landmark[374].y - landmarks.landmark[386].y)
        
        avg_iris_y = (left_iris_y + right_iris_y) / 2
        
        # Determine direction
        if abs(avg_iris_x - 0.5) < 0.1:
            direction = "center"
        elif avg_iris_x < 0.4:
            direction = "left"
        else:
            direction = "right"
        
        # Looking at screen if centered
        looking_at_screen = 0.3 < avg_iris_x < 0.7 and 0.3 < avg_iris_y < 0.7
        
        return {
            "direction": direction,
            "x_offset": float(avg_iris_x - 0.5),
            "y_offset": float(avg_iris_y - 0.5),
            "looking_at_screen": looking_at_screen,
            "raw_x": float(avg_iris_x),
            "raw_y": float(avg_iris_y)
        }
    
    def _calculate_attention_level(self) -> float:
        """Calculate attention level based on gaze history."""
        if not self.gaze_history:
            return 0.5
        
        # Count looking at screen
        looking_count = sum(1 for g in self.gaze_history if g.get("looking_at_screen", False))
        
        return looking_count / len(self.gaze_history)
    
    def _calculate_blink_rate(self) -> float:
        """Calculate blink rate from history."""
        # Simplified blink detection
        return 0.0
    
    def _detect_saccade(self) -> bool:
        """Detect rapid eye movements (saccades)."""
        if len(self.gaze_history) < 2:
            return False
        
        # Check for large position change
        prev = self.gaze_history[-2]
        curr = self.gaze_history[-1]
        
        x_change = abs(curr.get("x_offset", 0) - prev.get("x_offset", 0))
        y_change = abs(curr.get("y_offset", 0) - prev.get("y_offset", 0))
        
        return x_change > 0.2 or y_change > 0.2
    
    def _get_fallback_result(self) -> Dict:
        """Return fallback result."""
        return {
            "gaze_direction": "unknown",
            "attention_level": 0.5,
            "looking_at_screen": True,
            "error": "Gaze tracking not available"
        }
