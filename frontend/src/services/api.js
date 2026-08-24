/**
 * ReviveAI — Frontend API Client
 */

const RAW_API_URL = import.meta.env.VITE_API_URL || '';
const API_BASE = RAW_API_URL ? `${RAW_API_URL.replace(/\/$/, '')}/api` : '/api';

export async function fetchHealth() {
  const healthEndpoint = RAW_API_URL ? `${RAW_API_URL.replace(/\/$/, '')}/health` : '/health';
  const res = await fetch(healthEndpoint);
  if (!res.ok) throw new Error('Health check failed');
  return res.json();
}

export async function fetchDashboardMetrics() {
  const res = await fetch(`${API_BASE}/analytics/dashboard`);
  if (!res.ok) throw new Error('Failed to fetch dashboard metrics');
  return res.json();
}

export async function fetchRevenueAnalytics() {
  const res = await fetch(`${API_BASE}/analytics/revenue`);
  if (!res.ok) throw new Error('Failed to fetch revenue analytics');
  return res.json();
}

export async function fetchRecoveryCases({ status, risk_level, page = 1, page_size = 20 } = {}) {
  const params = new URLSearchParams({ page, page_size });
  if (status && status !== 'ALL') params.append('status', status);
  if (risk_level && risk_level !== 'ALL') params.append('risk_level', risk_level);

  const res = await fetch(`${API_BASE}/recovery-cases?${params.toString()}`);
  if (!res.ok) throw new Error('Failed to fetch recovery cases');
  return res.json();
}

export async function fetchCaseDetail(caseId) {
  const res = await fetch(`${API_BASE}/recovery-cases/${caseId}`);
  if (!res.ok) throw new Error(`Failed to fetch case ${caseId}`);
  return res.json();
}

export async function approveCase(caseId, note = 'Approved via Dashboard') {
  const res = await fetch(`${API_BASE}/recovery-cases/${caseId}/approve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'approve', note }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to approve case');
  }
  return res.json();
}

export async function rejectCase(caseId, note = 'Rejected via Dashboard') {
  const res = await fetch(`${API_BASE}/recovery-cases/${caseId}/reject`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'reject', note }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to reject case');
  }
  return res.json();
}

export async function fetchCaseCommunications(caseId) {
  const res = await fetch(`${API_BASE}/recovery-cases/${caseId}/communications`);
  if (!res.ok) throw new Error(`Failed to fetch communications for case ${caseId}`);
  return res.json();
}

export async function simulateEvent({
  eventType = 'payment.failed',
  amount = 250000,
  customerEmail = 'customer@reviveai.in',
  customerPhone = '+919876543210',
  customerName = 'Demo Customer',
  errorCode = 'BAD_REQUEST_ERROR',
} = {}) {
  const res = await fetch(`${API_BASE}/simulate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      event_type: eventType,
      amount,
      customer_email: customerEmail,
      customer_phone: customerPhone,
      customer_name: customerName,
      error_code: errorCode,
    }),
  });
  if (!res.ok) throw new Error('Simulation failed');
  return res.json();
}
