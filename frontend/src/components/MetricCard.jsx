import React from 'react';
import { TrendingUp, TrendingDown, ArrowRight } from 'lucide-react';

export default function MetricCard({
  title,
  value,
  subtext,
  icon: Icon,
  trend,
  trendPositive = true,
  colorScheme = 'primary',
  onClick,
}) {
  const schemeStyles = {
    primary: {
      border: 'rgba(99, 102, 241, 0.3)',
      iconBg: 'rgba(99, 102, 241, 0.15)',
      iconColor: '#818cf8',
      glow: 'rgba(99, 102, 241, 0.15)',
    },
    cyan: {
      border: 'rgba(6, 182, 212, 0.3)',
      iconBg: 'rgba(6, 182, 212, 0.15)',
      iconColor: '#22d3ee',
      glow: 'rgba(6, 182, 212, 0.15)',
    },
    success: {
      border: 'rgba(16, 185, 129, 0.3)',
      iconBg: 'rgba(16, 185, 129, 0.15)',
      iconColor: '#34d399',
      glow: 'rgba(16, 185, 129, 0.15)',
    },
    warning: {
      border: 'rgba(245, 158, 11, 0.3)',
      iconBg: 'rgba(245, 158, 11, 0.15)',
      iconColor: '#fbbf24',
      glow: 'rgba(245, 158, 11, 0.15)',
    },
  };

  const current = schemeStyles[colorScheme] || schemeStyles.primary;

  return (
    <div
      className="glass-panel"
      onClick={onClick}
      style={{
        padding: '20px 22px',
        position: 'relative',
        overflow: 'hidden',
        cursor: onClick ? 'pointer' : 'default',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        minHeight: '140px',
      }}
    >
      {/* Subtle Background Glow */}
      <div
        style={{
          position: 'absolute',
          top: '-20px',
          right: '-20px',
          width: '90px',
          height: '90px',
          borderRadius: '50%',
          background: current.glow,
          filter: 'blur(30px)',
          pointerEvents: 'none',
        }}
      />

      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
          {title}
        </span>
        <div
          style={{
            width: '36px',
            height: '36px',
            borderRadius: '9px',
            background: current.iconBg,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {Icon && <Icon size={18} color={current.iconColor} />}
        </div>
      </div>

      {/* Main Metric Value */}
      <div style={{ marginTop: '12px' }}>
        <div
          className="tabular-nums font-display"
          style={{
            fontSize: '1.85rem',
            fontWeight: 800,
            letterSpacing: '-0.03em',
            color: '#ffffff',
          }}
        >
          {value}
        </div>
      </div>

      {/* Footer Info */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '10px', fontSize: '0.75rem' }}>
        <span style={{ color: 'var(--text-dim)' }}>{subtext}</span>
        {trend && (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              fontWeight: 600,
              color: trendPositive ? '#34d399' : '#fb7185',
            }}
          >
            {trendPositive ? <TrendingUp size={13} /> : <TrendingDown size={13} />}
            <span>{trend}</span>
          </div>
        )}
      </div>
    </div>
  );
}
