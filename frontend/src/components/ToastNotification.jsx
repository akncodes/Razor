import React from 'react';
import { CheckCircle2, AlertTriangle, Info, X } from 'lucide-react';
import { useWebSocket } from '../context/WebSocketContext';

export default function ToastNotification() {
  const { toasts, removeToast } = useWebSocket();

  if (!toasts || toasts.length === 0) return null;

  return (
    <div
      style={{
        position: 'fixed',
        bottom: '24px',
        right: '24px',
        zIndex: 100,
        display: 'flex',
        flexDirection: 'column',
        gap: '10px',
        maxWidth: '380px',
      }}
    >
      {toasts.map((toast) => {
        const isSuccess = toast.type === 'success';
        const isWarning = toast.type === 'warning';
        const borderColor = isSuccess ? 'rgba(16, 185, 129, 0.4)' : isWarning ? 'rgba(245, 158, 11, 0.4)' : 'rgba(99, 102, 241, 0.4)';
        const bgColor = isSuccess ? 'rgba(16, 185, 129, 0.12)' : isWarning ? 'rgba(245, 158, 11, 0.12)' : 'rgba(99, 102, 241, 0.12)';
        const Icon = isSuccess ? CheckCircle2 : isWarning ? AlertTriangle : Info;
        const iconColor = isSuccess ? '#34d399' : isWarning ? '#fbbf24' : '#818cf8';

        return (
          <div
            key={toast.id}
            className="glass-panel"
            style={{
              padding: '12px 16px',
              background: 'rgba(15, 23, 42, 0.95)',
              border: `1px solid ${borderColor}`,
              boxShadow: '0 8px 30px rgba(0, 0, 0, 0.7)',
              display: 'flex',
              alignItems: 'flex-start',
              gap: '12px',
              animation: 'slideIn 0.3s ease-out',
            }}
          >
            <div style={{ padding: '4px', borderRadius: '6px', background: bgColor, flexShrink: 0 }}>
              <Icon size={18} color={iconColor} />
            </div>

            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontSize: '0.85rem', fontWeight: 700, color: '#ffffff' }}>
                {toast.title}
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                {toast.message}
              </div>
            </div>

            <button
              onClick={() => removeToast(toast.id)}
              style={{
                background: 'transparent',
                border: 'none',
                color: 'var(--text-dim)',
                cursor: 'pointer',
                padding: '2px',
              }}
            >
              <X size={14} />
            </button>
          </div>
        );
      })}
    </div>
  );
}
