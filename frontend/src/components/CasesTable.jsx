import React, { useState } from 'react';
import {
  Search,
  Filter,
  CheckCircle,
  XCircle,
  Clock,
  AlertTriangle,
  ArrowUpRight,
  Eye,
  ShieldCheck,
  Zap,
} from 'lucide-react';
import { approveCase, rejectCase } from '../services/api';

export default function CasesTable({
  cases = [],
  total = 0,
  page = 1,
  pageSize = 20,
  currentStatus = 'ALL',
  currentRisk = 'ALL',
  onFilterChange,
  onSelectCase,
  onRefresh,
}) {
  const [searchTerm, setSearchTerm] = useState('');
  const [actionLoading, setActionLoading] = useState({});

  const statusList = ['ALL', 'AWAITING_APPROVAL', 'DETECTED', 'EXECUTING', 'RECOVERED', 'FAILURE'];

  const filteredCases = cases.filter((c) => {
    if (!searchTerm) return true;
    const term = searchTerm.toLowerCase();
    return (
      (c.case_number && c.case_number.toLowerCase().includes(term)) ||
      (c.customer_name && c.customer_name.toLowerCase().includes(term)) ||
      (c.ai_strategy && c.ai_strategy.toLowerCase().includes(term))
    );
  });

  const handleApprove = async (e, caseId) => {
    e.stopPropagation();
    setActionLoading((prev) => ({ ...prev, [caseId]: 'approving' }));
    try {
      await approveCase(caseId, 'Approved by Dashboard Revenue Lead');
      if (onRefresh) onRefresh();
    } catch (err) {
      alert(`Approval error: ${err.message}`);
    } finally {
      setActionLoading((prev) => ({ ...prev, [caseId]: null }));
    }
  };

  const handleReject = async (e, caseId) => {
    e.stopPropagation();
    setActionLoading((prev) => ({ ...prev, [caseId]: 'rejecting' }));
    try {
      await rejectCase(caseId, 'Rejected by Dashboard Revenue Lead');
      if (onRefresh) onRefresh();
    } catch (err) {
      alert(`Rejection error: ${err.message}`);
    } finally {
      setActionLoading((prev) => ({ ...prev, [caseId]: null }));
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'RECOVERED':
        return <span className="badge badge-success">Recovered</span>;
      case 'AWAITING_APPROVAL':
        return <span className="badge badge-warning">Awaiting Approval</span>;
      case 'EXECUTING':
        return <span className="badge badge-primary">Executing</span>;
      case 'DETECTED':
        return <span className="badge badge-cyan">Detected</span>;
      case 'FAILURE':
      case 'RECOVERY_EXHAUSTED':
        return <span className="badge badge-danger">Exhausted</span>;
      default:
        return <span className="badge badge-neutral">{status}</span>;
    }
  };

  const getRiskBadge = (level, score) => {
    const risk = (level || 'LOW').toUpperCase();
    if (risk === 'HIGH' || (score && score > 60)) {
      return <span style={{ color: '#fb7185', fontWeight: 600, fontSize: '0.78rem' }}>● High ({score || 75}%)</span>;
    }
    if (risk === 'MEDIUM' || (score && score > 30)) {
      return <span style={{ color: '#fbbf24', fontWeight: 600, fontSize: '0.78rem' }}>● Med ({score || 45}%)</span>;
    }
    return <span style={{ color: '#34d399', fontWeight: 600, fontSize: '0.78rem' }}>● Low ({score || 15}%)</span>;
  };

  return (
    <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '18px' }}>
      {/* Top Filter Bar */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '14px' }}>
        {/* Search */}
        <div style={{ position: 'relative', width: '320px' }}>
          <Search size={16} color="var(--text-dim)" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
          <input
            type="text"
            placeholder="Search by case #, customer, strategy..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            style={{
              width: '100%',
              padding: '9px 12px 9px 36px',
              borderRadius: '8px',
              background: 'rgba(15, 23, 42, 0.9)',
              border: '1px solid var(--border-subtle)',
              color: '#ffffff',
              fontSize: '0.85rem',
              outline: 'none',
            }}
          />
        </div>

        {/* Status Filter Pills */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', overflowX: 'auto' }}>
          {statusList.map((st) => (
            <button
              key={st}
              onClick={() => onFilterChange({ status: st })}
              style={{
                padding: '6px 12px',
                borderRadius: '6px',
                border: currentStatus === st ? '1px solid #6366f1' : '1px solid var(--border-subtle)',
                background: currentStatus === st ? 'rgba(99, 102, 241, 0.2)' : 'rgba(15, 23, 42, 0.6)',
                color: currentStatus === st ? '#ffffff' : 'var(--text-muted)',
                fontSize: '0.75rem',
                fontWeight: currentStatus === st ? 600 : 500,
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
            >
              {st.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      <div style={{ overflowX: 'auto', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
          <thead>
            <tr style={{ background: 'rgba(15, 23, 42, 0.95)', borderBottom: '1px solid var(--border-subtle)', color: 'var(--text-dim)', fontSize: '0.72rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              <th style={{ padding: '12px 16px' }}>Case Number</th>
              <th style={{ padding: '12px 16px' }}>Customer</th>
              <th style={{ padding: '12px 16px' }}>Amount at Risk</th>
              <th style={{ padding: '12px 16px' }}>Risk Score</th>
              <th style={{ padding: '12px 16px' }}>AI Recommended Strategy</th>
              <th style={{ padding: '12px 16px' }}>Status</th>
              <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredCases.length === 0 ? (
              <tr>
                <td colSpan={7} style={{ padding: '36px', textAlign: 'center', color: 'var(--text-dim)' }}>
                  No recovery cases matching your filter criteria.
                </td>
              </tr>
            ) : (
              filteredCases.map((c) => {
                const isLoading = actionLoading[c.id];
                return (
                  <tr
                    key={c.id}
                    onClick={() => onSelectCase(c.id)}
                    style={{
                      borderBottom: '1px solid rgba(51, 65, 85, 0.4)',
                      background: 'rgba(15, 23, 42, 0.4)',
                      cursor: 'pointer',
                      transition: 'background 0.15s ease',
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.background = 'rgba(30, 41, 59, 0.6)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.background = 'rgba(15, 23, 42, 0.4)';
                    }}
                  >
                    {/* Case Number */}
                    <td style={{ padding: '14px 16px', fontWeight: 600, color: '#ffffff' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Zap size={14} color="#818cf8" />
                        <span>{c.case_number}</span>
                      </div>
                      <span style={{ fontSize: '0.68rem', color: 'var(--text-dim)', marginLeft: '22px' }}>
                        {new Date(c.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </td>

                    {/* Customer */}
                    <td style={{ padding: '14px 16px', color: 'var(--text-main)' }}>
                      <div style={{ fontWeight: 500 }}>{c.customer_name || 'Enterprise Account'}</div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-dim)' }}>{c.event_type}</div>
                    </td>

                    {/* Amount */}
                    <td style={{ padding: '14px 16px', fontWeight: 700, color: '#ffffff' }} className="tabular-nums">
                      ₹{((c.amount || 0) / 100).toLocaleString('en-IN')}
                    </td>

                    {/* Risk */}
                    <td style={{ padding: '14px 16px' }}>
                      {getRiskBadge(c.risk_level, c.risk_score)}
                    </td>

                    {/* AI Strategy */}
                    <td style={{ padding: '14px 16px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <span style={{ fontWeight: 600, color: '#c7d2fe' }}>
                          {c.ai_strategy || 'SMART_PAYMENT_LINK'}
                        </span>
                        {c.ai_confidence && (
                          <span style={{ fontSize: '0.68rem', color: '#38bdf8' }}>
                            ({Math.round(c.ai_confidence * 100)}%)
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-dim)' }}>
                        Prob: {c.recovery_probability ? Math.round(c.recovery_probability * 100) : 75}%
                      </div>
                    </td>

                    {/* Status */}
                    <td style={{ padding: '14px 16px' }}>
                      {getStatusBadge(c.status)}
                    </td>

                    {/* Actions */}
                    <td style={{ padding: '14px 16px', textAlign: 'right' }}>
                      {c.status === 'AWAITING_APPROVAL' ? (
                        <div style={{ display: 'inline-flex', gap: '8px' }}>
                          <button
                            onClick={(e) => handleApprove(e, c.id)}
                            disabled={isLoading}
                            className="btn-success"
                          >
                            {isLoading === 'approving' ? '...' : 'Approve'}
                          </button>
                          <button
                            onClick={(e) => handleReject(e, c.id)}
                            disabled={isLoading}
                            className="btn-danger"
                          >
                            {isLoading === 'rejecting' ? '...' : 'Reject'}
                          </button>
                        </div>
                      ) : (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onSelectCase(c.id);
                          }}
                          className="btn-secondary"
                          style={{ padding: '5px 10px', fontSize: '0.75rem' }}
                        >
                          <Eye size={13} />
                          <span>Inspect</span>
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
