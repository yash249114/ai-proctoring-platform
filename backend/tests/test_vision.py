"""Tests for vision module components."""

from unittest.mock import MagicMock

import pytest

pytest.importorskip("numpy", reason="vision extras not installed")
pytest.importorskip("cv2", reason="vision extras not installed")


class TestFaceDetector:
    def test_import(self):
        from ai.vision.face_detector import FaceDetector
        assert FaceDetector is not None

    def test_fallback_result(self):
        from ai.vision.face_detector import FaceDetector
        detector = FaceDetector.__new__(FaceDetector)
        result = detector._get_fallback_result()
        assert result["face_count"] == 0
        assert result["no_face_alert"] is True
        assert result["error"] == "MediaPipe not available"

    def test_calculate_ear(self):
        from ai.vision.face_detector import FaceDetector
        detector = FaceDetector.__new__(FaceDetector)
        # Create mock landmarks
        landmarks = MagicMock()
        # Mock landmark access
        mock_landmarks = {}
        for i in range(400):
            lm = MagicMock()
            lm.x = 0.5
            lm.y = 0.5
            mock_landmarks[i] = lm

        landmarks.landmark = mock_landmarks
        ear = detector._calculate_ear(landmarks)
        assert isinstance(ear, float)


class TestGazeTracker:
    def test_import(self):
        from ai.vision.gaze_tracker import GazeTracker
        assert GazeTracker is not None


class TestPhoneDetector:
    def test_import(self):
        from ai.vision.phone_detector import PhoneDetector
        assert PhoneDetector is not None

    def test_fallback_result(self):
        from ai.vision.phone_detector import PhoneDetector
        detector = PhoneDetector.__new__(PhoneDetector)
        result = detector._get_fallback_result()
        assert result["phone_detected"] is False
        assert "error" in result


class TestAudioAnalyzer:
    def test_import(self):
        from ai.vision.audio_analyzer import AudioAnalyzer
        assert AudioAnalyzer is not None

    def test_fallback_result(self):
        from ai.vision.audio_analyzer import AudioAnalyzer
        analyzer = AudioAnalyzer.__new__(AudioAnalyzer)
        result = analyzer._get_fallback_result()
        assert result["speech_detected"] is False
        assert "error" in result
