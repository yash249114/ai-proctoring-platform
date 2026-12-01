"""Face Detection and Analysis using MediaPipe."""

import numpy as np
from typing import Dict, List, Optional
import cv2

try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False


class FaceDetector:
    """Real-time face detection and analysis for proctoring."""
    
    def __init__(self, min_detection_confidence: float = 0.5):
        self.min_detection_confidence = min_detection_confidence
        
        if MEDIAPIPE_AVAILABLE:
            self.mp_face_detection = mp.solutions.face_detection
            self.mp_face_mesh = mp.solutions.face_mesh
            
            self.face_detection = self.mp_face_detection.FaceDetection(
                model_selection=1,
                min_detection_confidence=min_detection_confidence
            )
            
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                max_num_faces=4,
                refine_landmarks=True,
                min_detection_confidence=min_detection_confidence
            )
        else:
            self.face_detection = None
            self.face_mesh = None
    
    async def analyze_frame(self, frame: np.ndarray) -> Dict:
        """Analyze a single webcam frame for face-related information.
        
        Args:
            frame: numpy array (RGB format) from webcam
            
        Returns:
            Dictionary with face analysis results
        """
        if not MEDIAPIPE_AVAILABLE or self.face_detection is None:
            return self._get_fallback_result()
        
        results = {
            "face_count": 0,
            "faces": [],
            "gaze_direction": None,
            "head_pose": None,
            "multiple_faces_alert": False,
            "no_face_alert": False,
            "blink_detected": False,
            "face_confidence": 0.0
        }
        
        try:
            # Face detection
            detection_results = self.face_detection.process(frame)
            
            if detection_results.detections:
                results["face_count"] = len(detection_results.detections)
                results["multiple_faces_alert"] = results["face_count"] > 1
                results["no_face_alert"] = False
                
                for detection in detection_results.detections:
                    face_info = self._extract_face_info(detection, frame.shape)
                    results["faces"].append(face_info)
                    results["face_confidence"] = max(
                        results["face_confidence"],
                        face_info["confidence"]
                    )
            else:
                results["no_face_alert"] = True
            
            # Face mesh for detailed analysis
            mesh_results = self.face_mesh.process(frame)
            
            if mesh_results.multi_face_landmarks:
                for landmarks in mesh_results.multi_face_landmarks[:1]:  # Primary face only
                    gaze = self._estimate_gaze(landmarks, frame.shape)
                    pose = self._estimate_head_pose(landmarks, frame.shape)
                    blink = self._detect_blink(landmarks)
                    
                    results["gaze_direction"] = gaze
                    results["head_pose"] = pose
                    results["blink_detected"] = blink
        
        except Exception as e:
            print(f"Face analysis error: {e}")
            return self._get_fallback_result()
        
        return results
    
    def _extract_face_info(self, detection, frame_shape: tuple) -> Dict:
        """Extract detailed face information from detection."""
        bbox = detection.location_data.relative_bounding_box
        
        return {
            "confidence": float(detection.score[0]),
            "bbox": {
                "x": float(bbox.xmin),
                "y": float(bbox.ymin),
                "w": float(bbox.width),
                "h": float(bbox.height)
            },
            "center": {
                "x": float(bbox.xmin + bbox.width / 2),
                "y": float(bbox.ymin + bbox.height / 2)
            }
        }
    
    def _estimate_gaze(self, landmarks, frame_shape: tuple) -> Dict:
        """Estimate gaze direction from face mesh landmarks."""
        # Key eye landmarks
        left_eye_center = landmarks.landmark[468]  # Left eye center (refined)
        right_eye_center = landmarks.landmark[473]  # Right eye center (refined)
        
        # Calculate eye aspect ratio for blink detection
        ear = self._calculate_ear(landmarks)
        
        # Simplified gaze estimation based on eye position relative to face
        # In production, use a trained gaze estimation model
        nose_tip = landmarks.landmark[1]
        
        # Relative eye position indicates gaze direction
        left_gaze_x = left_eye_center.x - nose_tip.x
        right_gaze_x = right_eye_center.x - nose_tip.x
        
        avg_gaze_x = (left_gaze_x + right_gaze_x) / 2
        
        # Determine gaze direction
        if abs(avg_gaze_x) < 0.05:
            direction = "center"
        elif avg_gaze_x > 0:
            direction = "right"
        else:
            direction = "left"
        
        return {
            "direction": direction,
            "x_offset": float(avg_gaze_x),
            "ear": float(ear),
            "looking_away": ear < 0.2 or abs(avg_gaze_x) > 0.15,
            "left_eye": {"x": float(left_eye_center.x), "y": float(left_eye_center.y)},
            "right_eye": {"x": float(right_eye_center.x), "y": float(right_eye_center.y)}
        }
    
    def _estimate_head_pose(self, landmarks, frame_shape: tuple) -> Dict:
        """Estimate head pose using solvePnP."""
        # 3D model points (generic face model)
        model_points = np.array([
            (0.0, 0.0, 0.0),       # Nose tip
            (0.0, -330.0, -65.0),   # Chin
            (-225.0, 170.0, -135.0),# Left eye left corner
            (225.0, 170.0, -135.0), # Right eye right corner
            (-150.0, -150.0, -125.0)# Left mouth corner
        ], dtype=np.float64)
        
        # 2D image points from landmarks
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
        
        try:
            success, rotation_vector, translation_vector = cv2.solvePnP(
                model_points, image_points, camera_matrix, dist_coeffs
            )
            
            if success:
                rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
                pose_matrix = np.hstack((rotation_matrix, translation_vector))
                projection_matrix = np.hstack((pose_matrix, np.array([[0], [0], [0], [1]])))
                _, _, _, _, _, _, euler_angles = cv2.decomposeProjectionMatrix(projection_matrix)
                
                yaw = float(euler_angles[1][0])   # Left/right rotation
                pitch = float(euler_angles[0][0])  # Up/down rotation
                roll = float(euler_angles[2][0])   # Tilt
                
                return {
                    "yaw": yaw,
                    "pitch": pitch,
                    "roll": roll,
                    "looking_away": abs(yaw) > 25 or abs(pitch) > 25
                }
        except Exception as e:
            print(f"Head pose estimation error: {e}")
        
        return {"yaw": 0.0, "pitch": 0.0, "roll": 0.0, "looking_away": False}
    
    def _calculate_ear(self, landmarks) -> float:
        """Calculate Eye Aspect Ratio for blink detection."""
        # Vertical eye landmarks (left eye)
        left_vertical_1 = abs(landmarks.landmark[159].y - landmarks.landmark[145].y)
        left_vertical_2 = abs(landmarks.landmark[158].y - landmarks.landmark[153].y)
        
        # Vertical eye landmarks (right eye)
        right_vertical_1 = abs(landmarks.landmark[386].y - landmarks.landmark[374].y)
        right_vertical_2 = abs(landmarks.landmark[385].y - landmarks.landmark[380].y)
        
        # Horizontal eye landmarks
        left_horizontal = abs(landmarks.landmark[33].x - landmarks.landmark[133].x)
        right_horizontal = abs(landmarks.landmark[362].x - landmarks.landmark[263].x)
        
        # Calculate EAR
        left_ear = (left_vertical_1 + left_vertical_2) / (2.0 * left_horizontal) if left_horizontal > 0 else 0
        right_ear = (right_vertical_1 + right_vertical_2) / (2.0 * right_horizontal) if right_horizontal > 0 else 0
        
        return (left_ear + right_ear) / 2.0
    
    def _detect_blink(self, landmarks) -> bool:
        """Detect if a blink occurred."""
        ear = self._calculate_ear(landmarks)
        return ear < 0.2  # Threshold for blink detection
    
    def _get_fallback_result(self) -> Dict:
        """Return fallback result when MediaPipe is not available."""
        return {
            "face_count": 0,
            "faces": [],
            "gaze_direction": None,
            "head_pose": None,
            "multiple_faces_alert": False,
            "no_face_alert": True,
            "blink_detected": False,
            "face_confidence": 0.0,
            "error": "MediaPipe not available"
        }
