import React, { useState, useEffect, useCallback } from 'react';
import {
  DollarSign,
  AlertOctagon,
  Percent,
  CheckCircle,
  TrendingUp,
  Inbox,
  Shield,
  Zap,
} from 'lucide-react';
import { WebSocketProvider, useWebSocket } from './context/WebSocketContext';
import Sidebar from './components/Sidebar';
import TopBar from './components/TopBar';
import MetricCard from './components/MetricCard';
import LiveEventFeed from './components/LiveEventFeed';
import CasesTable from './components/CasesTable';
import CaseDetailModal from './components/CaseDetailModal';
import AnalyticsCharts from './components/AnalyticsCharts';
import SimulationConsole from './components/SimulationConsole';
import ToastNotification from './components/ToastNotification';
import { fetchDashboardMetrics, fetchRecoveryCases, fetchRevenueAnalytics } from './services/api';

function DashboardContent() {
  const [currentTab, setCurrentTab] = useState('dashboard');
  const [metrics, setMetrics] = useState({
    revenue_at_risk: 0,
    revenue_recovered: 0,
    active_cases: 0,
    total_cases: 0,
    recovery_rate: 0,
    ai_roi: 18.4,
  });
  const [casesData, setCasesData] = useState({ items: [], total: 0, page: 1, page_size: 20 });
  const [selectedCaseId, setSelectedCaseId] = useState(null);
  const [isSimulatorOpen, setIsSimulatorOpen] = useState(false);
  const [filterStatus, setFilterStatus] = useState('ALL');
  const [filterRisk, setFilterRisk] = useState('ALL');
  const [isRefreshing, setIsRefreshing] = useState(false);

  const { lastEvent } = useWebSocket();

  // Fetch metrics & cases
  const loadData = useCallback(async () => {
    setIsRefreshing(true);
    try {
      const [m, c] = await Promise.all([
        fetchDashboardMetrics().catch(() => null),
        fetchRecoveryCases({ status: filterStatus, risk_level: filterRisk }).catch(() => ({ items: [], total: 0 })),
      ]);
      if (m) setMetrics(m);
      if (c) setCasesData(c);
    } catch (err) {
      console.error('Error loading data:', err);
    } finally {
      setIsRefreshing(false);
    }
  }, [filterStatus, filterRisk]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Re-fetch automatically when an event is received via WebSocket
  useEffect(() => {
    if (lastEvent) {
      loadData();
    }
  }, [lastEvent, loadData]);

  const handleFilterChange = ({ status, risk_level }) => {
    if (status !== undefined) setFilterStatus(status);
    if (risk_level !== undefined) setFilterRisk(risk_level);
  };

  const getTabTitle = () => {
    switch (currentTab) {
      case 'cases':
        return 'Recovery Cases Manager';
      case 'analytics':
        return 'Autonomous Revenue Analytics';
      case 'simulation':
        return 'Payment Event Sandbox';
      case 'dashboard':
      default:
        return 'Executive Revenue OS Dashboard';
    }
  };

  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: 'var(--bg-main)' }}>
      {/* Sidebar */}
      <Sidebar currentTab={currentTab} onSelectTab={setCurrentTab} />

      {/* Main Content Area */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        <TopBar
          title={getTabTitle()}
          onOpenSimulator={() => setIsSimulatorOpen(true)}
          onRefresh={loadData}
          isRefreshing={isRefreshing}
        />

        <main style={{ padding: '28px', flex: 1, overflowY: 'auto' }}>
          {/* TAB 1: EXECUTIVE DASHBOARD */}
          {currentTab === 'dashboard' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '26px' }}>
              {/* Metric Cards Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '18px' }}>
                <MetricCard
                  title="Revenue At Risk"
                  value={`₹${((metrics.revenue_at_risk || 0) / 100).toLocaleString('en-IN')}`}
                  subtext="Unrecovered payment failures"
                  icon={AlertOctagon}
                  trend="+12.4% vs last week"
                  trendPositive={false}
                  colorScheme="warning"
                />

                <MetricCard
                  title="Recovered Revenue"
                  value={`₹${((metrics.revenue_recovered || 0) / 100).toLocaleString('en-IN')}`}
                  subtext="Money saved by ReviveAI"
                  icon={DollarSign}
                  trend="+24.8% recovered"
                  trendPositive={true}
                  colorScheme="success"
                />

                <MetricCard
                  title="Recovery Success Rate"
                  value={`${((metrics.recovery_rate || 0) * 100).toFixed(1)}%`}
                  subtext="Avg. recovery probability"
                  icon={Percent}
                  trend="Target 65%"
                  trendPositive={true}
                  colorScheme="primary"
                />

                <MetricCard
                  title="Active Cases"
                  value={metrics.active_cases || 0}
                  subtext={`Out of ${metrics.total_cases || 0} total cases`}
                  icon={Inbox}
                  colorScheme="cyan"
                  onClick={() => setCurrentTab('cases')}
                />
              </div>

              {/* Feed & Charts Row */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.3fr', gap: '22px' }}>
                <LiveEventFeed onSelectCase={(id) => setSelectedCaseId(id)} />
                <AnalyticsCharts metrics={metrics} />
              </div>

              {/* Recent Cases Section */}
              <div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Shield size={18} color="#818cf8" />
                    <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#ffffff' }}>
                      Recent Recovery Operations
                    </h3>
                  </div>
                  <button
                    onClick={() => setCurrentTab('cases')}
                    className="btn-secondary"
                    style={{ padding: '5px 12px', fontSize: '0.75rem' }}
                  >
                    View All {casesData.total} Cases →
                  </button>
                </div>

                <CasesTable
                  cases={casesData.items.slice(0, 5)}
                  total={casesData.total}
                  currentStatus={filterStatus}
                  currentRisk={filterRisk}
                  onFilterChange={handleFilterChange}
                  onSelectCase={(id) => setSelectedCaseId(id)}
                  onRefresh={loadData}
                />
              </div>
            </div>
          )}

          {/* TAB 2: RECOVERY CASES */}
          {currentTab === 'cases' && (
            <CasesTable
              cases={casesData.items}
              total={casesData.total}
              currentStatus={filterStatus}
              currentRisk={filterRisk}
              onFilterChange={handleFilterChange}
              onSelectCase={(id) => setSelectedCaseId(id)}
              onRefresh={loadData}
            />
          )}

          {/* TAB 3: ANALYTICS */}
          {currentTab === 'analytics' && (
            <AnalyticsCharts metrics={metrics} />
          )}

          {/* TAB 4: SIMULATION SANDBOX */}
          {currentTab === 'simulation' && (
            <div style={{ maxWidth: '680px', margin: '0 auto' }}>
              <SimulationConsole
                isOpen={true}
                onClose={() => setCurrentTab('dashboard')}
                onEventSimulated={loadData}
              />
            </div>
          )}
        </main>
      </div>

      {/* Case Details Modal */}
      {selectedCaseId && (
        <CaseDetailModal
          caseId={selectedCaseId}
          onClose={() => setSelectedCaseId(null)}
          onRefresh={loadData}
        />
      )}

      {/* Simulation Console Modal (when opened from topbar) */}
      {isSimulatorOpen && currentTab !== 'simulation' && (
        <SimulationConsole
          isOpen={isSimulatorOpen}
          onClose={() => setIsSimulatorOpen(false)}
          onEventSimulated={loadData}
        />
      )}

      {/* Real-Time Toast Alerts */}
      <ToastNotification />
    </div>
  );
}

export default function App() {
  return (
    <WebSocketProvider>
      <DashboardContent />
    </WebSocketProvider>
  );
}
