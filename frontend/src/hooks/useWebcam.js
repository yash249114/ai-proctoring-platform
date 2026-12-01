import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Starts the webcam, exposes getScreenshot(), and — where the browser ships the
 * Shape Detection API — tracks continuous "no face" time and reports it.
 */
export default function useWebcam({ onFaceAway, onDenied } = {}) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [status, setStatus] = useState("idle"); // idle | starting | live | denied | unavailable
  const [facePresent, setFacePresent] = useState(null);
  const awaySince = useRef(null);
  const cb = useRef({ onFaceAway, onDenied });
  cb.current = { onFaceAway, onDenied };

  const start = useCallback(async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      setStatus("unavailable");
      return;
    }
    setStatus("starting");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 320, height: 240, facingMode: "user" }, audio: false });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play().catch(() => {});
      }
      setStatus("live");
    } catch {
      setStatus("denied");
      cb.current.onDenied?.();
    }
  }, []);

  useEffect(() => {
    start();
    return () => streamRef.current?.getTracks().forEach((t) => t.stop());
  }, [start]);

  // Re-attach when the <video> element remounts (e.g. minimise / expand)
  const attach = useCallback((el) => {
    videoRef.current = el;
    if (el && streamRef.current && el.srcObject !== streamRef.current) {
      el.srcObject = streamRef.current;
      el.play().catch(() => {});
    }
  }, []);

  const getScreenshot = useCallback(() => {
    const v = videoRef.current;
    if (!v || !v.videoWidth) return null;
    const c = document.createElement("canvas");
    c.width = 320;
    c.height = Math.round((v.videoHeight / v.videoWidth) * 320);
    c.getContext("2d").drawImage(v, 0, 0, c.width, c.height);
    return c.toDataURL("image/jpeg", 0.6);
  }, []);

  useEffect(() => {
    if (status !== "live" || typeof window.FaceDetector !== "function") return;
    let detector;
    try {
      detector = new window.FaceDetector({ fastMode: true, maxDetectedFaces: 2 });
    } catch {
      return;
    }
    const id = setInterval(async () => {
      const v = videoRef.current;
      if (!v || !v.videoWidth) return;
      try {
        const faces = await detector.detect(v);
        const present = faces.length > 0;
        setFacePresent(present);
        if (present) {
          if (awaySince.current) {
            const secs = Math.round((Date.now() - awaySince.current) / 1000);
            if (secs >= 3) cb.current.onFaceAway?.(secs);
          }
          awaySince.current = null;
        } else if (!awaySince.current) {
          awaySince.current = Date.now();
        } else {
          const secs = Math.round((Date.now() - awaySince.current) / 1000);
          if (secs > 0 && secs % 5 === 0) cb.current.onFaceAway?.(secs);
        }
      } catch {
        /* detector unsupported for this frame */
      }
    }, 1000);
    return () => clearInterval(id);
  }, [status]);

  return { attach, status, facePresent, getScreenshot, retry: start };
}
