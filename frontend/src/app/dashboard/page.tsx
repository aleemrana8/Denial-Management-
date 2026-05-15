'use client';

import { useQuery } from '@tanstack/react-query';
import { dashboardAPI } from '@/lib/api';
import KPICard from '@/components/KPICard';
import { TrendLineChart, CategoryPieChart, AmountBarChart } from '@/components/Charts';
import { GlassCard, FadeIn, StaggerContainer, StaggerItem } from '@/components/Animated';
import LoadingSpinner from '@/components/LoadingSpinner';
import {
  FileText, XCircle, DollarSign, TrendingUp,
  AlertTriangle, Brain, Clock, CheckCircle,
} from 'lucide-react';

// Demo data for when API is unavailable
const demoKPI = {
  total_claims: 12847, denied_claims: 1927, denial_rate: 15.0, total_billed: 45200000,
  total_collected: 38420000, collection_rate: 85.0, avg_processing_days: 12.3,
  pending_claims: 342, high_risk_claims: 89, ai_accuracy: 96.2,
};

const demoTrends = [
  { month: 'Jul', total: 1850, denied: 296 }, { month: 'Aug', total: 1920, denied: 269 },
  { month: 'Sep', total: 2010, denied: 281 }, { month: 'Oct', total: 2100, denied: 252 },
  { month: 'Nov', total: 2180, denied: 240 }, { month: 'Dec', total: 2250, denied: 225 },
  { month: 'Jan', total: 2380, denied: 214 }, { month: 'Feb', total: 2420, denied: 194 },
  { month: 'Mar', total: 2500, denied: 200 }, { month: 'Apr', total: 2580, denied: 181 },
  { month: 'May', total: 2700, denied: 162 }, { month: 'Jun', total: 2800, denied: 154 },
];

const demoCategories = [
  { category: 'Authorization', count: 520, percentage: 27, amount: 2340000 },
  { category: 'Modifier', count: 380, percentage: 20, amount: 1710000 },
  { category: 'Eligibility', count: 340, percentage: 18, amount: 1530000 },
  { category: 'Medical Necessity', count: 280, percentage: 15, amount: 1260000 },
  { category: 'Coding', count: 220, percentage: 11, amount: 990000 },
  { category: 'Timely Filing', count: 187, percentage: 9, amount: 841500 },
];

const demoARAging = [
  { bucket: '0-30 days', count: 4200, amount: 12600000, percentage: 42 },
  { bucket: '31-60 days', count: 2800, amount: 8400000, percentage: 28 },
  { bucket: '61-90 days', count: 1500, amount: 4500000, percentage: 15 },
  { bucket: '91-120 days', count: 800, amount: 2400000, percentage: 8 },
  { bucket: '120+ days', count: 700, amount: 2100000, percentage: 7 },
];

export default function DashboardPage() {
  const { data: kpi, isLoading: kpiLoading } = useQuery({
    queryKey: ['kpi'], queryFn: () => dashboardAPI.kpi().then(r => r.data),
    placeholderData: demoKPI,
  });
  const { data: trends } = useQuery({
    queryKey: ['trends'], queryFn: () => dashboardAPI.denialTrends().then(r => r.data),
    placeholderData: demoTrends,
  });
  const { data: categories } = useQuery({
    queryKey: ['categories'], queryFn: () => dashboardAPI.denialCategories().then(r => r.data),
    placeholderData: demoCategories,
  });
  const { data: arAging } = useQuery({
    queryKey: ['arAging'], queryFn: () => dashboardAPI.arAging().then(r => r.data),
    placeholderData: demoARAging,
  });

  const k = kpi || demoKPI;

  if (kpiLoading && !kpi) return <LoadingSpinner text="Loading dashboard..." />;

  return (
    <div className="space-y-8">
      {/* Header */}
      <FadeIn>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="section-title text-3xl">Executive Dashboard</h1>
            <p className="section-subtitle">Real-time AI-powered denial management analytics</p>
          </div>
          <div className="badge-info flex items-center gap-1.5">
            <div className="w-2 h-2 rounded-full bg-success-400 animate-pulse" />
            Live
          </div>
        </div>
      </FadeIn>

      {/* KPI Cards */}
      <StaggerContainer className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StaggerItem>
          <KPICard title="Total Claims" value={k.total_claims.toLocaleString()} icon={FileText} color="primary" trend={{ value: 8.2, positive: true }} subtitle="Last 12 months" />
        </StaggerItem>
        <StaggerItem>
          <KPICard title="Denial Rate" value={`${k.denial_rate.toFixed(1)}%`} icon={XCircle} color="danger" trend={{ value: 3.5, positive: false }} subtitle={`${k.denied_claims.toLocaleString()} denied`} />
        </StaggerItem>
        <StaggerItem>
          <KPICard title="Revenue Collected" value={`$${(k.total_collected / 1e6).toFixed(1)}M`} icon={DollarSign} color="success" trend={{ value: 12.1, positive: true }} subtitle={`${k.collection_rate.toFixed(1)}% collection rate`} />
        </StaggerItem>
        <StaggerItem>
          <KPICard title="AI Accuracy" value={`${k.ai_accuracy.toFixed(1)}%`} icon={Brain} color="accent" trend={{ value: 1.8, positive: true }} subtitle="Model performance" />
        </StaggerItem>
      </StaggerContainer>

      {/* Secondary KPIs */}
      <StaggerContainer className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StaggerItem>
          <KPICard title="Avg Processing" value={`${k.avg_processing_days.toFixed(1)}d`} icon={Clock} color="warning" />
        </StaggerItem>
        <StaggerItem>
          <KPICard title="Pending Claims" value={k.pending_claims.toLocaleString()} icon={FileText} color="primary" />
        </StaggerItem>
        <StaggerItem>
          <KPICard title="High Risk" value={k.high_risk_claims.toLocaleString()} icon={AlertTriangle} color="danger" />
        </StaggerItem>
        <StaggerItem>
          <KPICard title="Total Billed" value={`$${(k.total_billed / 1e6).toFixed(1)}M`} icon={TrendingUp} color="success" />
        </StaggerItem>
      </StaggerContainer>

      {/* Charts Row */}
      <div className="grid lg:grid-cols-3 gap-6">
        <FadeIn delay={0.2} className="lg:col-span-2">
          <GlassCard className="p-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h3 className="text-lg font-semibold text-white">Denial Trends</h3>
                <p className="text-xs text-dark-400">Monthly claim volume vs denials</p>
              </div>
              <CheckCircle className="w-5 h-5 text-success-400" />
            </div>
            <TrendLineChart data={trends || demoTrends} lines={[]} height={320} />
          </GlassCard>
        </FadeIn>

        <FadeIn delay={0.3}>
          <GlassCard className="p-6">
            <div className="mb-6">
              <h3 className="text-lg font-semibold text-white">Denial Categories</h3>
              <p className="text-xs text-dark-400">Distribution by type</p>
            </div>
            <CategoryPieChart data={categories || demoCategories} height={320} />
          </GlassCard>
        </FadeIn>
      </div>

      {/* AR Aging */}
      <FadeIn delay={0.4}>
        <GlassCard className="p-6">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="text-lg font-semibold text-white">Accounts Receivable Aging</h3>
              <p className="text-xs text-dark-400">Outstanding amounts by age bucket</p>
            </div>
          </div>
          <AmountBarChart data={arAging || demoARAging} height={280} />
        </GlassCard>
      </FadeIn>

      {/* Quick stats table */}
      <FadeIn delay={0.5}>
        <GlassCard className="p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Denial Category Breakdown</h3>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-dark-700/50">
                  <th className="text-left text-xs text-dark-400 uppercase tracking-wider py-3 px-4">Category</th>
                  <th className="text-right text-xs text-dark-400 uppercase tracking-wider py-3 px-4">Count</th>
                  <th className="text-right text-xs text-dark-400 uppercase tracking-wider py-3 px-4">%</th>
                  <th className="text-right text-xs text-dark-400 uppercase tracking-wider py-3 px-4">Amount</th>
                  <th className="text-left text-xs text-dark-400 uppercase tracking-wider py-3 px-4">Distribution</th>
                </tr>
              </thead>
              <tbody>
                {(categories || demoCategories).map((cat: any, i: number) => (
                  <tr key={i} className="table-row">
                    <td className="py-3 px-4 text-sm text-white font-medium">{cat.category}</td>
                    <td className="py-3 px-4 text-sm text-dark-300 text-right">{cat.count.toLocaleString()}</td>
                    <td className="py-3 px-4 text-sm text-dark-300 text-right">{cat.percentage}%</td>
                    <td className="py-3 px-4 text-sm text-white text-right font-medium">${(cat.amount / 1e6).toFixed(2)}M</td>
                    <td className="py-3 px-4">
                      <div className="w-full bg-dark-700/50 rounded-full h-2">
                        <div className="h-2 rounded-full bg-gradient-to-r from-primary-500 to-accent-500 transition-all" style={{ width: `${cat.percentage}%` }} />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </GlassCard>
      </FadeIn>
    </div>
  );
}
