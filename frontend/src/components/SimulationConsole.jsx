import React, { useState } from 'react';
import { X, Play, Zap, ShieldAlert, Sparkles, CheckCircle2 } from 'lucide-react';
import { simulateEvent } from '../services/api';

export default function SimulationConsole({ isOpen, onClose, onEventSimulated }) {
  const [amountRupees, setAmountRupees] = useState('2500');
  const [customerName, setCustomerName] = useState('Demo Enterprise User');
  const [customerEmail, setCustomerEmail] = useState('customer@reviveai.in');
  const [customerPhone, setCustomerPhone] = useState('+919876543210');
  const [errorCode, setErrorCode] = useState('BAD_REQUEST_ERROR');
  const [eventType, setEventType] = useState('payment.failed');
  const [loading, setLoading] = useState(false);
  const [successMsg, setSuccessMsg] = useState('');

  if (!isOpen) return null;

  const presets = [
    {
      label: '⚡ Low-Value Auto Recovery (₹1,500)',
      desc: 'Autonomous recovery triggered without human approval',
      amount: '1500',
      name: 'Rohan Sharma',
      email: 'rohan.sharma@example.com',
      error: 'BAD_REQUEST_ERROR',
      type: 'payment.failed',
    },
    {
      label: '🛡️ High-Value Human Gate (₹2,50,000)',
      desc: 'Triggers AWAITING_APPROVAL policy guard',
      amount: '250000',
      name: 'Enterprise Client Ltd',
      email: 'finance@enterprise.com',
      error: 'GATEWAY_TIMEOUT',
      type: 'payment.failed',
    },
    {
      label: '🔄 Subscription Mandate Failure (₹8,999)',
      desc: 'Diagnosed as recurring subscription leakage',
      amount: '8999',
      name: 'Ananya Verma',
      email: 'ananya@growthco.in',
      error: 'PAYMENT_CANCELLED_BY_USER',
      type: 'subscription.halted',
    },
  ];

  const applyPreset = (p) => {
    setAmountRupees(p.amount);
    setCustomerName(p.name);
    setCustomerEmail(p.email);
    setErrorCode(p.error);
    setEventType(p.type);
  };

  const handleSimulate = async (e) => {
    e.preventDefault();
    setLoading(true);
    setSuccessMsg('');

    try {
      const amountPaise = parseInt(amountRupees, 10) * 100;
      await simulateEvent({
        eventType,
        amount: amountPaise,
        customerEmail,
        customerPhone,
        customerName,
        errorCode,
      });

      setSuccessMsg(`Simulated event queued! Look for it in the live WebSocket stream.`);
      if (onEventSimulated) onEventSimulated();

      setTimeout(() => {
        setSuccessMsg('');
      }, 4000);
    } catch (err) {
      alert(`Simulation failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        backgroundColor: 'rgba(0, 0, 0, 0.75)',
        backdropFilter: 'blur(8px)',
        zIndex: 50,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px',
      }}
      onClick={onClose}
    >
      <div
        className="glass-panel"
        style={{
          width: '100%',
          maxWidth: '620px',
          padding: '28px',
          background: 'rgba(15, 23, 42, 0.96)',
          border: '1px solid rgba(99, 102, 241, 0.4)',
          position: 'relative',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Close */}
        <button
          onClick={onClose}
          style={{
            position: 'absolute',
            top: '20px',
            right: '20px',
            background: 'rgba(255, 255, 255, 0.05)',
            border: 'none',
            color: 'var(--text-muted)',
            width: '32px',
            height: '32px',
            borderRadius: '50%',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
          }}
        >
          <X size={18} />
        </button>

        {/* Title */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '18px' }}>
          <div style={{ width: '36px', height: '36px', borderRadius: '8px', background: 'rgba(99, 102, 241, 0.2)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Sparkles size={20} color="#818cf8" />
          </div>
          <div>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: '#ffffff' }}>Payment Event Sandbox</h3>
            <p style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>
              Simulate Razorpay payment failures to test autonomous recovery workflows
            </p>
          </div>
        </div>

        {/* Quick Presets */}
        <div style={{ marginBottom: '20px' }}>
          <span style={{ fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-dim)' }}>
            Quick Demo Presets
          </span>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '8px' }}>
            {presets.map((p, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => applyPreset(p)}
                style={{
                  padding: '10px 14px',
                  borderRadius: '8px',
                  background: 'rgba(30, 41, 59, 0.6)',
                  border: '1px solid var(--border-subtle)',
                  color: '#ffffff',
                  textAlign: 'left',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.background = 'rgba(99, 102, 241, 0.15)';
                  e.currentTarget.style.borderColor = 'rgba(99, 102, 241, 0.4)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.background = 'rgba(30, 41, 59, 0.6)';
                  e.currentTarget.style.borderColor = 'var(--border-subtle)';
                }}
              >
                <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{p.label}</div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: '2px' }}>{p.desc}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Custom Form */}
        <form onSubmit={handleSimulate} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            <div>
              <label style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>Amount (₹ INR)</label>
              <input
                type="number"
                value={amountRupees}
                onChange={(e) => setAmountRupees(e.target.value)}
                required
                style={{
                  width: '100%',
                  marginTop: '4px',
                  padding: '8px 12px',
                  borderRadius: '6px',
                  background: 'rgba(15, 23, 42, 0.9)',
                  border: '1px solid var(--border-subtle)',
                  color: '#ffffff',
                  fontSize: '0.85rem',
                }}
              />
            </div>
            <div>
              <label style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>Customer Name</label>
              <input
                type="text"
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                required
                style={{
                  width: '100%',
                  marginTop: '4px',
                  padding: '8px 12px',
                  borderRadius: '6px',
                  background: 'rgba(15, 23, 42, 0.9)',
                  border: '1px solid var(--border-subtle)',
                  color: '#ffffff',
                  fontSize: '0.85rem',
                }}
              />
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            <div>
              <label style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>Customer Email</label>
              <input
                type="email"
                value={customerEmail}
                onChange={(e) => setCustomerEmail(e.target.value)}
                required
                style={{
                  width: '100%',
                  marginTop: '4px',
                  padding: '8px 12px',
                  borderRadius: '6px',
                  background: 'rgba(15, 23, 42, 0.9)',
                  border: '1px solid var(--border-subtle)',
                  color: '#ffffff',
                  fontSize: '0.85rem',
                }}
              />
            </div>
            <div>
              <label style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>Error Reason</label>
              <select
                value={errorCode}
                onChange={(e) => setErrorCode(e.target.value)}
                style={{
                  width: '100%',
                  marginTop: '4px',
                  padding: '8px 12px',
                  borderRadius: '6px',
                  background: 'rgba(15, 23, 42, 0.9)',
                  border: '1px solid var(--border-subtle)',
                  color: '#ffffff',
                  fontSize: '0.85rem',
                }}
              >
                <option value="BAD_REQUEST_ERROR">BAD_REQUEST_ERROR</option>
                <option value="GATEWAY_TIMEOUT">GATEWAY_TIMEOUT</option>
                <option value="PAYMENT_CANCELLED_BY_USER">PAYMENT_CANCELLED_BY_USER</option>
                <option value="CARD_INSUFFICIENT_FUNDS">CARD_INSUFFICIENT_FUNDS</option>
              </select>
            </div>
          </div>

          {successMsg && (
            <div style={{ padding: '10px 14px', borderRadius: '8px', background: 'rgba(16, 185, 129, 0.15)', border: '1px solid rgba(16, 185, 129, 0.3)', color: '#34d399', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <CheckCircle2 size={16} />
              <span>{successMsg}</span>
            </div>
          )}

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
            <button type="button" onClick={onClose} className="btn-secondary">
              Close
            </button>
            <button type="submit" disabled={loading} className="btn-primary">
              <Play size={15} />
              <span>{loading ? 'Injecting Event...' : 'Trigger Simulation'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
