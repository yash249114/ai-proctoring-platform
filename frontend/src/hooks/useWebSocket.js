import { useRef, useEffect, useState, useCallback } from "react";
import { wsUrl } from "../api/axios";
import session from "../lib/session";

export default function useWebSocket(sessionId) {
  const wsRef = useRef(null);
  const [lastMessage, setLastMessage] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState("disconnected");
  const [latency, setLatency] = useState(0);
  const [uptime, setUptime] = useState(0);
  const [reconnectCount, setReconnectCount] = useState(0);

  const reconnectTimer = useRef(null);
  const reconnectAttempts = useRef(0);
  const connectedAt = useRef(null);
  const uptimeTimer = useRef(null);
  const pingTimestamp = useRef(null);
  const heartbeatInterval = useRef(null);

  const calculateQuality = useCallback((ms) => {
    if (ms < 50) return "Excellent";
    if (ms < 150) return "Good";
    if (ms < 300) return "Poor";
    return "Poor";
  }, []);

  const connect = useCallback(() => {
    if (!sessionId) return;
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    setConnectionStatus("connecting");
    const token = session.get("token") || "";
    const url = wsUrl(`/ws/${sessionId}?token=${encodeURIComponent(token)}`);

    let ws;
    try {
      ws = new WebSocket(url);
    } catch {
      setConnectionStatus("disconnected");
      return;
    }

    ws.onopen = () => {
      setConnectionStatus("connected");
      connectedAt.current = Date.now();
      reconnectAttempts.current = 0;

      if (uptimeTimer.current) clearInterval(uptimeTimer.current);
      uptimeTimer.current = setInterval(() => {
        if (connectedAt.current) {
          setUptime(Math.floor((Date.now() - connectedAt.current) / 1000));
        }
      }, 1000);

      if (heartbeatInterval.current) clearInterval(heartbeatInterval.current);
      heartbeatInterval.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          pingTimestamp.current = Date.now();
          ws.send(JSON.stringify({ type: "heartbeat" }));
        }
      }, 10000);
    };

    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);
        if (data.type === "heartbeat_ack" && pingTimestamp.current) {
          const ms = Date.now() - pingTimestamp.current;
          setLatency(ms);
          pingTimestamp.current = null;
        }
        setLastMessage(data);
      } catch {
        // ignore malformed messages
      }
    };

    ws.onclose = (ev) => {
      setConnectionStatus("disconnected");
      if (ev?.code === 4001) return; // auth failure: don't hammer the server
      connectedAt.current = null;
      clearInterval(uptimeTimer.current);
      clearInterval(heartbeatInterval.current);

      const attempt = reconnectAttempts.current;
      reconnectAttempts.current++;
      setReconnectCount((c) => c + 1);

      const delay = Math.min(2000 * Math.pow(1.5, attempt), 30000);
      reconnectTimer.current = setTimeout(connect, delay);
    };

    ws.onerror = () => {
      ws.close();
    };

    wsRef.current = ws;
  }, [sessionId]);

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(reconnectTimer.current);
      clearInterval(heartbeatInterval.current);
      clearInterval(uptimeTimer.current);
      connectedAt.current = null;
      pingTimestamp.current = null;
      if (wsRef.current) {
        wsRef.current.onopen = null;
        wsRef.current.onmessage = null;
        wsRef.current.onclose = null;
        wsRef.current.onerror = null;
        wsRef.current.close();
      }
    };
  }, [connect]);

  const sendMessage = useCallback((type, payload = {}) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type, ...payload }));
    }
  }, []);

  const reconnect = useCallback(() => {
    clearTimeout(reconnectTimer.current);
    clearInterval(heartbeatInterval.current);
    clearInterval(uptimeTimer.current);
    if (wsRef.current) {
      wsRef.current.onopen = null;
      wsRef.current.onmessage = null;
      wsRef.current.onclose = null;
      wsRef.current.onerror = null;
      wsRef.current.close();
    }
    reconnectAttempts.current = 0;
    setLatency(0);
    connect();
  }, [connect]);

  const quality = calculateQuality(latency);

  return {
    sendMessage,
    lastMessage,
    connectionStatus,
    reconnect,
    latency,
    uptime,
    reconnectCount,
    quality,
  };
}
