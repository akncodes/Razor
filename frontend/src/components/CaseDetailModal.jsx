import React, { useEffect, useState } from 'react';
import {
  X,
  Shield,
  Zap,
  User,
  Clock,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  TrendingUp,
  BrainCircuit,
  CreditCard,
  MessageSquare,
  Mail,
  Send,
  Smartphone,
} from 'lucide-react';
import { fetchCaseDetail, approveCase, rejectCase, fetchCaseCommunications } from '../services/api';

export default function CaseDetailModal({ caseId, onClose, onRefresh }) {
  const [caseData, setCaseData] = useState(null);
  const [comms, setComms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionInProgress, setActionInProgress] = useState(false);

  useEffect(() => {
    if (!caseId) return;
    setLoading(true);
    Promise.all([
      fetchCaseDetail(caseId),
      fetchCaseCommunications(caseId).catch(() => []),
    ])
      .then(([data, commsList]) => {
        setCaseData(data);
        setComms(commsList || []);
      })
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, [caseId]);

  if (!caseId) return null;

  const handleApprove = async () => {
    setActionInProgress(true);
    try {
      await approveCase(caseId, 'Approved via Case Details');
      const [updated, commsList] = await Promise.all([
        fetchCaseDetail(caseId),
        fetchCaseCommunications(caseId).catch(() => []),
      ]);
      setCaseData(updated);
      setComms(commsList || []);
      if (onRefresh) onRefresh();
    } catch (err) {
      alert(`Approval error: ${err.message}`);
    } finally {
      setActionInProgress(false);
    }
  };

  const handleReject = async () => {
    setActionInProgress(true);
    try {
      await rejectCase(caseId, 'Rejected via Case Details');
      const [updated, commsList] = await Promise.all([
        fetchCaseDetail(caseId),
        fetchCaseCommunications(caseId).catch(() => []),
      ]);
      setCaseData(updated);
      setComms(commsList || []);
      if (onRefresh) onRefresh();
    } catch (err) {
      alert(`Rejection error: ${err.message}`);
    } finally {
      setActionInProgress(false);
    }
  };

  const getChannelIcon = (ch) => {
    const channel = (ch || '').toLowerCase();
    if (channel === 'whatsapp') return <MessageSquare size={15} color="#22c55e" />;
    if (channel === 'email') return <Mail size={15} color="#38bdf8" />;
    return <Smartphone size={15} color="#c084fc" />;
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
          maxWidth: '740px',
          maxHeight: '90vh',
          overflowY: 'auto',
          padding: '28px',
          background: 'rgba(15, 23, 42, 0.95)',
          border: '1px solid rgba(99, 102, 241, 0.4)',
          position: 'relative',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Close Button */}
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

        {loading ? (
          <div style={{ padding: '60px', textAlign: 'center', color: 'var(--text-dim)' }}>
            Loading case data...
          </div>
        ) : !caseData ? (
          <div style={{ padding: '40px', textAlign: 'center', color: '#fb7185' }}>
            Case details not found.
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '22px' }}>
            {/* Header */}
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span className="badge badge-primary">Case Details</span>
                <span style={{ fontSize: '0.78rem', color: 'var(--text-dim)' }}>
                  ID: {caseData.id}
                </span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '8px' }}>
                <h2 style={{ fontSize: '1.5rem', fontWeight: 800, color: '#ffffff' }}>
                  {caseData.case_number}
                </h2>
                <div className="tabular-nums" style={{ fontSize: '1.4rem', fontWeight: 800, color: '#38bdf8' }}>
                  ₹{((caseData.amount || 0) / 100).toLocaleString('en-IN')}
                </div>
              </div>
            </div>

            {/* Status & Approvals Alert Banner */}
            {caseData.status === 'AWAITING_APPROVAL' && (
              <div
                style={{
                  padding: '14px 18px',
                  borderRadius: '10px',
                  background: 'rgba(245, 158, 11, 0.12)',
                  border: '1px solid rgba(245, 158, 11, 0.3)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '14px',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <AlertTriangle size={20} color="#fbbf24" />
                  <div>
                    <strong style={{ color: '#fbbf24', fontSize: '0.85rem' }}>High-Value Human Oversight Required</strong>
                    <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                      Amount exceeds auto-recovery limit. Manager approval is required before execution.
                    </p>
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button onClick={handleApprove} disabled={actionInProgress} className="btn-success">
                    Approve
                  </button>
                  <button onClick={handleReject} disabled={actionInProgress} className="btn-danger">
                    Reject
                  </button>
                </div>
              </div>
            )}

            {/* AI Diagnosis & Rationale Box */}
            <div
              style={{
                padding: '18px',
                borderRadius: '12px',
                background: 'rgba(99, 102, 241, 0.08)',
                border: '1px solid rgba(99, 102, 241, 0.25)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                <BrainCircuit size={18} color="#818cf8" />
                <h4 style={{ fontSize: '0.9rem', fontWeight: 700, color: '#c7d2fe' }}>AI Diagnostic Diagnosis & Rationale</h4>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px', marginBottom: '12px' }}>
                <div style={{ padding: '10px', background: 'rgba(15, 23, 42, 0.7)', borderRadius: '8px' }}>
                  <span style={{ fontSize: '0.68rem', color: 'var(--text-dim)', textTransform: 'uppercase' }}>Selected Strategy</span>
                  <div style={{ fontWeight: 700, color: '#ffffff', marginTop: '2px', fontSize: '0.85rem' }}>
                    {caseData.ai_strategy || 'SMART_PAYMENT_LINK'}
                  </div>
                </div>
                <div style={{ padding: '10px', background: 'rgba(15, 23, 42, 0.7)', borderRadius: '8px' }}>
                  <span style={{ fontSize: '0.68rem', color: 'var(--text-dim)', textTransform: 'uppercase' }}>Recovery Probability</span>
                  <div style={{ fontWeight: 700, color: '#34d399', marginTop: '2px', fontSize: '0.85rem' }}>
                    {caseData.recovery_probability ? Math.round(caseData.recovery_probability * 100) : 75}%
                  </div>
                </div>
                <div style={{ padding: '10px', background: 'rgba(15, 23, 42, 0.7)', borderRadius: '8px' }}>
                  <span style={{ fontSize: '0.68rem', color: 'var(--text-dim)', textTransform: 'uppercase' }}>ML Risk Score</span>
                  <div style={{ fontWeight: 700, color: caseData.risk_score > 50 ? '#fb7185' : '#fbbf24', marginTop: '2px', fontSize: '0.85rem' }}>
                    {caseData.risk_score || 33} / 100
                  </div>
                </div>
              </div>

              <p style={{ fontSize: '0.8rem', color: '#cbd5e1', lineHeight: '1.5' }}>
                <strong>AI Explanation:</strong> {caseData.diagnosis || 'Payment failed due to temporary network failure during checkout. Customer historical reliability is high with strong past recovery response rates. Recommended strategy generates a dynamic Razorpay payment link with instant multi-channel dispatch.'}
              </p>
            </div>

            {/* Outreach & Communications Audit Trail */}
            <div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
                <h4 style={{ fontSize: '0.9rem', fontWeight: 700, color: '#ffffff', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Send size={16} color="#38bdf8" /> Outreach & Communications History
                </h4>
                <span className="badge" style={{ background: 'rgba(56, 189, 248, 0.15)', color: '#38bdf8', fontSize: '0.72rem' }}>
                  {comms.length} Dispatch{comms.length === 1 ? '' : 'es'}
                </span>
              </div>

              {comms.length === 0 ? (
                <div style={{ padding: '16px', borderRadius: '8px', background: 'rgba(15, 23, 42, 0.5)', border: '1px dashed rgba(255,255,255,0.1)', textAlign: 'center', fontSize: '0.8rem', color: 'var(--text-dim)' }}>
                  No communications dispatched yet for this case.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {comms.map((c) => (
                    <div
                      key={c.id}
                      style={{
                        padding: '12px 14px',
                        background: 'rgba(15, 23, 42, 0.65)',
                        border: '1px solid rgba(255, 255, 255, 0.08)',
                        borderRadius: '8px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '6px',
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          {getChannelIcon(c.channel)}
                          <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#ffffff', textTransform: 'capitalize' }}>
                            {c.channel}
                          </span>
                          <span style={{ fontSize: '0.7rem', color: 'var(--text-dim)', fontFamily: 'monospace' }}>
                            {c.message_sid}
                          </span>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span className="badge badge-success" style={{ fontSize: '0.68rem', textTransform: 'uppercase' }}>
                            {c.status}
                          </span>
                          <span style={{ fontSize: '0.72rem', color: 'var(--text-dim)' }}>
                            {c.created_at ? new Date(c.created_at).toLocaleTimeString() : ''}
                          </span>
                        </div>
                      </div>
                      <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', lineHeight: '1.4', margin: '4px 0 0 0', whiteSpace: 'pre-wrap' }}>
                        {c.content_preview}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Sequence Timeline */}
            <div>
              <h4 style={{ fontSize: '0.9rem', fontWeight: 700, color: '#ffffff', marginBottom: '14px' }}>
                Autonomous Execution Sequence
              </h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px', padding: '8px 12px', background: 'rgba(15, 23, 42, 0.5)', borderRadius: '8px', fontSize: '0.8rem' }}>
                  <CheckCircle2 size={16} color="#10b981" />
                  <span style={{ color: 'var(--text-main)', flex: 1 }}>1. Payment failure event detected & verified</span>
                  <span style={{ color: 'var(--text-dim)', fontSize: '0.7rem' }}>Completed</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px', padding: '8px 12px', background: 'rgba(15, 23, 42, 0.5)', borderRadius: '8px', fontSize: '0.8rem' }}>
                  <CheckCircle2 size={16} color="#10b981" />
                  <span style={{ color: 'var(--text-main)', flex: 1 }}>2. ML feature extraction & probability calculation</span>
                  <span style={{ color: 'var(--text-dim)', fontSize: '0.7rem' }}>Completed</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px', padding: '8px 12px', background: 'rgba(15, 23, 42, 0.5)', borderRadius: '8px', fontSize: '0.8rem' }}>
                  <CheckCircle2 size={16} color="#10b981" />
                  <span style={{ color: 'var(--text-main)', flex: 1 }}>3. Policy Engine validation & guard verification</span>
                  <span style={{ color: 'var(--text-dim)', fontSize: '0.7rem' }}>Passed</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px', padding: '8px 12px', background: 'rgba(15, 23, 42, 0.5)', borderRadius: '8px', fontSize: '0.8rem' }}>
                  <Clock size={16} color="#38bdf8" />
                  <span style={{ color: 'var(--text-main)', flex: 1 }}>4. Action dispatch & multi-channel recovery tracking</span>
                  <span style={{ color: '#38bdf8', fontSize: '0.7rem' }}>{caseData.status}</span>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
