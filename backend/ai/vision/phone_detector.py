"""Phone Detection using YOLOv8."""

import numpy as np
from typing import Dict, List

try:
    import onnxruntime as ort
    ONNX_AVAILABLE = True
except ImportError:
    ONNX_AVAILABLE = False


class PhoneDetector:
    """YOLOv8-based phone detection for proctoring."""
    
    def __init__(self, model_path: str = "models/yolov8n.onnx"):
        self.model_path = model_path
        self.session = None
        self.input_name = None
        
        # COCO class IDs (0 = person, 67 = cell phone)
        self.phone_class_id = 67
        
        if ONNX_AVAILABLE:
            try:
                self.session = ort.InferenceSession(model_path)
                self.input_name = self.session.get_inputs()[0].name
            except Exception as e:
                print(f"Failed to load YOLO model: {e}")
                self.session = None
    
    async def detect(self, frame: np.ndarray) -> Dict:
        """Detect phone usage in frame.
        
        Args:
            frame: numpy array (BGR format) from webcam
            
        Returns:
            Dictionary with detection results
        """
        if self.session is None:
            return self._get_fallback_result()
        
        try:
            # Preprocess frame
            img_array = self._preprocess(frame)
            
            # Run inference
            outputs = self.session.run(None, {self.input_name: img_array})
            
            # Post-process results
            detections = self._postprocess(outputs[0], frame.shape)
            
            # Filter for phone detections
            phone_detections = [d for d in detections if d["class_id"] == self.phone_class_id]
            
            return {
                "phone_detected": len(phone_detections) > 0,
                "confidence": max([d["confidence"] for d in phone_detections], default=0),
                "detections": phone_detections,
                "total_detections": len(detections)
            }
        
        except Exception as e:
            print(f"Phone detection error: {e}")
            return self._get_fallback_result()
    
    def _preprocess(self, frame: np.ndarray) -> np.ndarray:
        """Preprocess frame for YOLO inference."""
        from PIL import Image
        
        # Convert BGR to RGB
        img_rgb = frame[:, :, ::-1]
        
        # Resize to model input size
        img = Image.fromarray(img_rgb)
        img_resized = img.resize((640, 640))
        
        # Convert to array and normalize
        img_array = np.array(img_resized).astype(np.float32) / 255.0
        
        # Transpose to CHW format
        img_array = np.transpose(img_array, (2, 0, 1))
        
        # Add batch dimension
        img_array = np.expand_dims(img_array, axis=0)
        
        return img_array
    
    def _postprocess(self, output: np.ndarray, frame_shape: tuple) -> List[Dict]:
        """Post-process YOLO output."""
        detections = []
        
        # YOLO output shape: [1, num_detections, 85]
        # 85 = 4 (bbox) + 1 (confidence) + 80 (classes)
        
        if len(output.shape) == 3:
            output = output[0]
        
        for detection in output:
            confidence = float(detection[4])
            
            if confidence < 0.5:  # Confidence threshold
                continue
            
            # Get class with highest score
            class_scores = detection[5:]
            class_id = int(np.argmax(class_scores))
            class_confidence = float(class_scores[class_id])
            
            # Get bounding box
            x_center, y_center, width, height = detection[:4]
            
            # Convert to corner coordinates
            x1 = float((x_center - width / 2) / 640 * frame_shape[1])
            y1 = float((y_center - height / 2) / 640 * frame_shape[0])
            x2 = float((x_center + width / 2) / 640 * frame_shape[1])
            y2 = float((y_center + height / 2) / 640 * frame_shape[0])
            
            detections.append({
                "class_id": class_id,
                "confidence": confidence * class_confidence,
                "bbox": {
                    "x1": x1,
                    "y1": y1,
                    "x2": x2,
                    "y2": y2,
                    "width": x2 - x1,
                    "height": y2 - y1
                }
            })
        
        return detections
    
    def _get_fallback_result(self) -> Dict:
        """Return fallback result when model is not available."""
        return {
            "phone_detected": False,
            "confidence": 0.0,
            "detections": [],
            "total_detections": 0,
            "error": "Phone detection model not available"
        }
