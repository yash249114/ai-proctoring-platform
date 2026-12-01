"""Audio Analysis for proctoring."""

import numpy as np
from typing import Dict, Optional
from datetime import datetime, timezone

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False


class AudioAnalyzer:
    """Audio analysis for detecting suspicious sounds."""
    
    def __init__(self, model_size: str = "tiny"):
        self.model_size = model_size
        self.model = None
        
        if WHISPER_AVAILABLE:
            try:
                self.model = whisper.load_model(model_size)
            except Exception as e:
                print(f"Failed to load Whisper model: {e}")
    
    async def analyze_audio(self, audio_data: np.ndarray, sample_rate: int = 16000) -> Dict:
        """Analyze audio for suspicious sounds.
        
        Args:
            audio_data: numpy array of audio samples
            sample_rate: audio sample rate
            
        Returns:
            Dictionary with analysis results
        """
        if self.model is None:
            return self._get_fallback_result()
        
        try:
            # Ensure audio is in correct format
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)
            
            # Normalize audio
            if np.max(np.abs(audio_data)) > 0:
                audio_data = audio_data / np.max(np.abs(audio_data))
            
            # Transcribe audio
            result = self.model.transcribe(
                audio_data,
                language="en",
                fp16=False
            )
            
            text = result["text"].strip()
            
            # Analyze for suspicious content
            analysis = self._analyze_content(text)
            
            return {
                "speech_detected": len(text) > 0,
                "transcription": text,
                "language": result.get("language", "unknown"),
                "suspicious_content": analysis["suspicious"],
                "suspicious_keywords": analysis["keywords"],
                "volume_level": self._calculate_volume(audio_data),
                "background_noise": self._detect_background_noise(audio_data),
                "confidence": result.get("segments", [{}])[0].get("avg_logprob", -1) if result.get("segments") else 0
            }
        
        except Exception as e:
            print(f"Audio analysis error: {e}")
            return self._get_fallback_result()
    
    def _analyze_content(self, text: str) -> Dict:
        """Analyze transcribed text for suspicious content."""
        suspicious_keywords = [
            "help", "answer", "cheat", "copy",
            "someone", "phone", "look",
            "google", "search", "find"
        ]
        
        text_lower = text.lower()
        found_keywords = [kw for kw in suspicious_keywords if kw in text_lower]
        
        return {
            "suspicious": len(found_keywords) > 0,
            "keywords": found_keywords,
            "risk_level": "high" if len(found_keywords) > 2 else "medium" if found_keywords else "low"
        }
    
    def _calculate_volume(self, audio_data: np.ndarray) -> float:
        """Calculate audio volume level."""
        if len(audio_data) == 0:
            return 0.0
        
        rms = np.sqrt(np.mean(audio_data**2))
        return float(rms)
    
    def _detect_background_noise(self, audio_data: np.ndarray) -> bool:
        """Detect if there's significant background noise."""
        if len(audio_data) == 0:
            return False
        
        # Simple noise detection based on signal variance
        variance = np.var(audio_data)
        return variance > 0.01
    
    async def detect_voice_activity(self, audio_data: np.ndarray) -> Dict:
        """Detect voice activity in audio."""
        if len(audio_data) == 0:
            return {"voice_detected": False, "confidence": 0.0}
        
        # Simple energy-based VAD
        energy = np.sum(audio_data**2) / len(audio_data)
        threshold = 0.01
        
        return {
            "voice_detected": energy > threshold,
            "energy_level": float(energy),
            "confidence": min(1.0, energy / threshold)
        }
    
    def _get_fallback_result(self) -> Dict:
        """Return fallback result."""
        return {
            "speech_detected": False,
            "transcription": "",
            "language": "unknown",
            "suspicious_content": False,
            "suspicious_keywords": [],
            "volume_level": 0.0,
            "background_noise": False,
            "confidence": 0.0,
            "error": "Audio analysis not available"
        }
