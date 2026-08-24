import React, { createContext, useContext, useEffect, useState, useRef, useCallback } from 'react';

const WebSocketContext = createContext(null);

export function WebSocketProvider({ children }) {
  const [connectionStatus, setConnectionStatus] = useState('connecting'); // 'connected' | 'reconnecting' | 'disconnected'
  const [eventsFeed, setEventsFeed] = useState([]);
  const [lastEvent, setLastEvent] = useState(null);
  const [toasts, setToasts] = useState([]);
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);

  const addToast = useCallback((toast) => {
    const id = Date.now() + Math.random().toString(36).substr(2, 4);
    setToasts((prev) => [...prev.slice(-4), { id, ...toast }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 6000);
  }, []);

  const removeToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const connect = useCallback(() => {
    // If an existing socket is connecting or open, don't create a new one
    if (
      wsRef.current &&
      (wsRef.current.readyState === WebSocket.CONNECTING ||
        wsRef.current.readyState === WebSocket.OPEN)
    ) {
      return;
    }

    let wsUrl = '';
    if (import.meta.env.VITE_WS_URL) {
      wsUrl = `${import.meta.env.VITE_WS_URL.replace(/\/$/, '')}/ws/dashboard`;
    } else if (import.meta.env.VITE_API_URL) {
      const apiHost = import.meta.env.VITE_API_URL.replace(/^https?:\/\//, '').replace(/\/$/, '');
      const wsProtocol = import.meta.env.VITE_API_URL.startsWith('https') ? 'wss:' : 'ws:';
      wsUrl = `${wsProtocol}//${apiHost}/ws/dashboard`;
    } else {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      // In dev Vite proxy handles /ws -> ws://localhost:8000/ws
      wsUrl = `${protocol}//${window.location.host}/ws/dashboard`;
    }

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setConnectionStatus('connected');
        console.log('[WebSocket] Connected to ReviveAI feed');
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setLastEvent(data);

          if (data.type === 'CONNECTED') {
            console.log('[WebSocket] Handshake:', data.message);
            return;
          }

          if (data.type === 'pong') return;

          // Add to events feed
          const feedItem = {
            id: Date.now() + Math.random().toString(36).substr(2, 4),
            timestamp: new Date(),
            ...data,
          };
          setEventsFeed((prev) => [feedItem, ...prev.slice(0, 49)]);

          // Trigger toast for notable events
          if (data.type === 'RECOVERY_COMPLETED') {
            addToast({
              type: 'success',
              title: 'Revenue Recovered!',
              message: `Case ${data.case_number || 'Case'} recovered ₹${((data.amount || 0) / 100).toLocaleString('en-IN')}`,
            });
          } else if (data.type === 'AWAITING_APPROVAL') {
            addToast({
              type: 'warning',
              title: 'Approval Required',
              message: `High-value case ${data.case_number || ''} requires manager approval`,
            });
          } else if (data.type === 'RECOVERY_CREATED') {
            addToast({
              type: 'info',
              title: 'Payment Failure Detected',
              message: `Case ${data.case_number || ''} ingested. AI selecting strategy...`,
            });
          }
        } catch (err) {
          console.error('[WebSocket] Message parse error:', err);
        }
      };

      ws.onclose = (event) => {
        // If clean code 1000 was sent on unmount, do not reconnect
        if (event.code === 1000) return;
        setConnectionStatus('reconnecting');
        console.warn('[WebSocket] Closed. Reconnecting in 3s...');
        reconnectTimeoutRef.current = setTimeout(connect, 3000);
      };

      ws.onerror = (err) => {
        console.error('[WebSocket] Error:', err);
        ws.close();
      };
    } catch (err) {
      setConnectionStatus('disconnected');
      reconnectTimeoutRef.current = setTimeout(connect, 4000);
    }
  }, [addToast]);

  useEffect(() => {
    connect();

    // Heartbeat ping every 25 seconds
    const pingInterval = setInterval(() => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send('ping');
      }
    }, 25000);

    return () => {
      clearInterval(pingInterval);
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
      if (wsRef.current) {
        // Remove handlers and close cleanly with code 1000
        wsRef.current.onclose = null;
        wsRef.current.onerror = null;
        wsRef.current.close(1000, 'Component unmounted');
        wsRef.current = null;
      }
    };
  }, [connect]);

  return (
    <WebSocketContext.Provider
      value={{
        connectionStatus,
        lastEvent,
        eventsFeed,
        toasts,
        removeToast,
        addToast,
      }}
    >
      {children}
    </WebSocketContext.Provider>
  );
}

export function useWebSocket() {
  const context = useContext(WebSocketContext);
  if (!context) throw new Error('useWebSocket must be used within WebSocketProvider');
  return context;
}
