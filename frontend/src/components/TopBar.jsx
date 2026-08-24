import React from 'react';
import { Radio, RefreshCw, PlusCircle, Shield, Bell } from 'lucide-react';
import { useWebSocket } from '../context/WebSocketContext';

export default function TopBar({ title, onOpenSimulator, onRefresh, isRefreshing }) {
  const { connectionStatus } = useWebSocket();

  return (
    <header
      style={{
        height: '64px',
        padding: '0 28px',
        borderBottom: '1px solid var(--border-subtle)',
        background: 'rgba(15, 23, 42, 0.75)',
        backdropFilter: 'blur(16px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        position: 'sticky',
        top: 0,
        zIndex: 20,
      }}
    >
      {/* Title */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        <h1 style={{ fontSize: '1.25rem', fontWeight: 700, letterSpacing: '-0.02em', color: '#ffffff' }}>
          {title}
        </h1>
        <div style={{ height: '18px', width: '1px', background: 'var(--border-subtle)' }} />
        <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
          Merchant: <strong style={{ color: '#e2e8f0' }}>Razorpay Enterprise Demo</strong>
        </span>
      </div>

      {/* Action Area */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        {/* Real-time connection pill */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '6px 12px',
            borderRadius: '9999px',
            background: connectionStatus === 'connected' ? 'rgba(16, 185, 129, 0.12)' : 'rgba(245, 158, 11, 0.12)',
            border: connectionStatus === 'connected' ? '1px solid rgba(16, 185, 129, 0.3)' : '1px solid rgba(245, 158, 11, 0.3)',
            fontSize: '0.75rem',
            fontWeight: 600,
            color: connectionStatus === 'connected' ? '#34d399' : '#fbbf24',
          }}
        >
          <div className={connectionStatus === 'connected' ? 'pulse-dot' : ''} style={{ width: '8px', height: '8px', borderRadius: '50%', background: connectionStatus === 'connected' ? '#10b981' : '#f59e0b' }} />
          <span>{connectionStatus === 'connected' ? 'WebSocket Live' : 'Reconnecting...'}</span>
        </div>

        {/* Refresh Button */}
        <button
          onClick={onRefresh}
          className="btn-secondary"
          style={{ padding: '7px 12px', fontSize: '0.8rem' }}
          title="Refresh Data"
        >
          <RefreshCw size={14} className={isRefreshing ? 'animate-spin' : ''} />
          <span>Refresh</span>
        </button>

        {/* Quick Simulator CTA */}
        <button
          onClick={onOpenSimulator}
          className="btn-primary"
          style={{ padding: '7px 14px', fontSize: '0.8rem' }}
        >
          <PlusCircle size={15} />
          <span>Simulate Payment Event</span>
        </button>
      </div>
    </header>
  );
}
