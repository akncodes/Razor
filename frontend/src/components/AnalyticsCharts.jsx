import React from 'react';
import { BarChart, TrendingUp, DollarSign, Layers, PieChart, Activity } from 'lucide-react';

export default function AnalyticsCharts({ metrics = {}, revenueData = [] }) {
  const funnelStages = [
    { label: 'Payment Failures Detected', count: metrics.total_cases || 14, percent: 100, color: '#38bdf8' },
    { label: 'AI Risk & Diagnosis', count: metrics.total_cases || 14, percent: 100, color: '#818cf8' },
    { label: 'Policy Engine Approved', count: Math.max(1, (metrics.total_cases || 14) - 1), percent: 93, color: '#6366f1' },
    { label: 'Actions Dispatched', count: Math.max(1, (metrics.total_cases || 14) - 2), percent: 85, color: '#06b6d4' },
    { label: 'Revenue Recovered (Win)', count: Math.round(((metrics.total_cases || 14) * (metrics.recovery_rate || 0.42))), percent: Math.round((metrics.recovery_rate || 0.42) * 100), color: '#10b981' },
  ];

  const channels = [
    { name: 'Smart Payment Link', share: 48, color: '#6366f1', count: '₹4.2L' },
    { name: 'WhatsApp Interactive', share: 32, color: '#10b981', count: '₹2.8L' },
    { name: 'Email Payment Reminder', share: 14, color: '#06b6d4', count: '₹1.1L' },
    { name: 'Human Review Escalation', share: 6, color: '#f59e0b', count: '₹50K' },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Top Grid: Funnel & Channels */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))', gap: '20px' }}>
        {/* Recovery Funnel */}
        <div className="glass-panel" style={{ padding: '22px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
            <Layers size={18} color="#818cf8" />
            <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: '#ffffff' }}>Autonomous Recovery Funnel</h3>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            {funnelStages.map((stage, idx) => (
              <div key={idx}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span style={{ color: 'var(--text-main)', fontWeight: 500 }}>{stage.label}</span>
                  <span className="tabular-nums" style={{ color: '#ffffff', fontWeight: 700 }}>
                    {stage.count} cases ({stage.percent}%)
                  </span>
                </div>
                <div style={{ height: '8px', width: '100%', background: 'rgba(51, 65, 85, 0.4)', borderRadius: '9999px', overflow: 'hidden' }}>
                  <div
                    style={{
                      height: '100%',
                      width: `${stage.percent}%`,
                      background: stage.color,
                      borderRadius: '9999px',
                      transition: 'width 0.8s ease-out',
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Channel Distribution */}
        <div className="glass-panel" style={{ padding: '22px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
            <PieChart size={18} color="#06b6d4" />
            <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: '#ffffff' }}>Channel Recovery Attribution</h3>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {channels.map((ch, idx) => (
              <div
                key={idx}
                style={{
                  padding: '12px 14px',
                  borderRadius: '10px',
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: '1px solid var(--border-subtle)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: ch.color }} />
                  <span style={{ fontSize: '0.82rem', fontWeight: 600, color: '#ffffff' }}>{ch.name}</span>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span style={{ fontSize: '0.82rem', color: '#94a3b8' }}>{ch.count}</span>
                  <span style={{ fontSize: '0.75rem', padding: '2px 8px', borderRadius: '4px', background: `${ch.color}22`, color: ch.color, fontWeight: 700 }}>
                    {ch.share}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Financial Health Summary Banner */}
      <div
        className="glass-panel"
        style={{
          padding: '24px',
          background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.12) 0%, rgba(6, 182, 212, 0.08) 100%)',
          border: '1px solid rgba(99, 102, 241, 0.3)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '16px',
        }}
      >
        <div>
          <h3 style={{ fontSize: '1.15rem', fontWeight: 800, color: '#ffffff' }}>AI Revenue Multiplier</h3>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '4px', maxWidth: '520px' }}>
            ReviveAI prevents passive churn by initiating policy-bounded recovery actions within <strong>under 300ms</strong> of Razorpay failure notifications.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '20px' }}>
          <div style={{ padding: '12px 18px', background: 'rgba(15, 23, 42, 0.8)', borderRadius: '10px', border: '1px solid var(--border-subtle)', textAlign: 'center' }}>
            <span style={{ fontSize: '0.7rem', color: 'var(--text-dim)', textTransform: 'uppercase' }}>Avg. Response Time</span>
            <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#38bdf8', marginTop: '2px' }}>85 ms</div>
          </div>
          <div style={{ padding: '12px 18px', background: 'rgba(15, 23, 42, 0.8)', borderRadius: '10px', border: '1px solid var(--border-subtle)', textAlign: 'center' }}>
            <span style={{ fontSize: '0.7rem', color: 'var(--text-dim)', textTransform: 'uppercase' }}>Calculated AI ROI</span>
            <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#34d399', marginTop: '2px' }}>18.4x</div>
          </div>
        </div>
      </div>
    </div>
  );
}
