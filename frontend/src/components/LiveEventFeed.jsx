import React from 'react';
import { Activity, AlertCircle, CheckCircle2, ShieldAlert, Zap, Clock } from 'lucide-react';
import { useWebSocket } from '../context/WebSocketContext';

export default function LiveEventFeed({ onSelectCase }) {
  const { eventsFeed } = useWebSocket();

  const getEventMeta = (type) => {
    switch (type) {
      case 'RECOVERY_COMPLETED':
        return {
          icon: CheckCircle2,
          color: '#10b981',
          bg: 'rgba(16, 185, 129, 0.15)',
          label: 'Payment Recovered',
          border: 'rgba(16, 185, 129, 0.3)',
        };
      case 'AWAITING_APPROVAL':
        return {
          icon: ShieldAlert,
          color: '#f59e0b',
          bg: 'rgba(245, 158, 11, 0.15)',
          label: 'Requires Approval',
          border: 'rgba(245, 158, 11, 0.3)',
        };
      case 'AI_DECISION':
        return {
          icon: Zap,
          color: '#6366f1',
          bg: 'rgba(99, 102, 241, 0.15)',
          label: 'AI Strategy Selected',
          border: 'rgba(99, 102, 241, 0.3)',
        };
      case 'RECOVERY_CREATED':
      default:
        return {
          icon: AlertCircle,
          color: '#06b6d4',
          bg: 'rgba(6, 182, 212, 0.15)',
          label: 'Failure Ingested',
          border: 'rgba(6, 182, 212, 0.3)',
        };
    }
  };

  return (
    <div className="glass-panel" style={{ padding: '20px', display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px', paddingBottom: '10px', borderBottom: '1px solid var(--border-subtle)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Activity size={18} color="#06b6d4" />
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: '#ffffff' }}>Real-Time Recovery Feed</h3>
        </div>
        <span style={{ fontSize: '0.7rem', padding: '2px 8px', borderRadius: '9999px', background: 'rgba(6, 182, 212, 0.15)', color: '#22d3ee', fontWeight: 600 }}>
          {eventsFeed.length} Events Logged
        </span>
      </div>

      {/* Feed List */}
      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '10px', paddingRight: '4px', maxHeight: '420px' }}>
        {eventsFeed.length === 0 ? (
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '200px', color: 'var(--text-dim)', textAlign: 'center' }}>
            <Clock size={28} style={{ opacity: 0.4, marginBottom: '8px' }} />
            <p style={{ fontSize: '0.85rem' }}>Listening for live Razorpay & AI events...</p>
            <p style={{ fontSize: '0.72rem', marginTop: '4px' }}>Simulate a transaction or trigger a webhook to view live updates</p>
          </div>
        ) : (
          eventsFeed.map((item, index) => {
            const meta = getEventMeta(item.type);
            const Icon = meta.icon;
            const timeStr = item.timestamp ? new Date(item.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : 'Now';

            return (
              <div
                key={item.id || index}
                className={index === 0 ? 'animate-flash' : ''}
                onClick={() => item.case_id && onSelectCase && onSelectCase(item.case_id)}
                style={{
                  padding: '10px 12px',
                  borderRadius: '10px',
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: `1px solid ${meta.border}`,
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '12px',
                  cursor: item.case_id ? 'pointer' : 'default',
                  transition: 'all 0.18s ease',
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.background = 'rgba(30, 41, 59, 0.8)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.background = 'rgba(15, 23, 42, 0.6)';
                }}
              >
                <div style={{ width: '28px', height: '28px', borderRadius: '7px', background: meta.bg, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                  <Icon size={15} color={meta.color} />
                </div>

                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <span style={{ fontSize: '0.75rem', fontWeight: 700, color: meta.color, textTransform: 'uppercase' }}>
                      {meta.label}
                    </span>
                    <span style={{ fontSize: '0.68rem', color: 'var(--text-dim)' }}>{timeStr}</span>
                  </div>

                  <p style={{ fontSize: '0.82rem', color: 'var(--text-main)', marginTop: '2px', wordBreak: 'break-word' }}>
                    {item.message || (item.case_number ? `Case ${item.case_number}` : 'Event processed')}
                  </p>

                  {item.amount && (
                    <div style={{ marginTop: '4px', fontSize: '0.72rem', color: '#94a3b8' }}>
                      Amount: <strong style={{ color: '#ffffff' }}>₹{(item.amount / 100).toLocaleString('en-IN')}</strong>
                      {item.strategy && <span style={{ marginLeft: '8px' }}>• Strategy: <span style={{ color: '#818cf8' }}>{item.strategy}</span></span>}
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
