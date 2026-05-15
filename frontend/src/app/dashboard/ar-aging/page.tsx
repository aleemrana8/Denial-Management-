'use client';

import { useQuery } from '@tanstack/react-query';
import { dashboardAPI } from '@/lib/api';
import { GlassCard, FadeIn, StaggerContainer, StaggerItem } from '@/components/Animated';
import { HorizontalBarChart } from '@/components/Charts';
import KPICard from '@/components/KPICard';
import { DollarSign, Clock, TrendingDown, AlertTriangle } from 'lucide-react';

const demoData = [
  { bucket: '0-30 days', count: 4200, amount: 12600000, percentage: 42 },
  { bucket: '31-60 days', count: 2800, amount: 8400000, percentage: 28 },
  { bucket: '61-90 days', count: 1500, amount: 4500000, percentage: 15 },
  { bucket: '91-120 days', count: 800, amount: 2400000, percentage: 8 },
  { bucket: '120+ days', count: 700, amount: 2100000, percentage: 7 },
];

export default function ARAgingPage() {
  const { data: arAging } = useQuery({
    queryKey: ['arAging'],
    queryFn: () => dashboardAPI.arAging().then(r => r.data),
    placeholderData: demoData,
  });

  const buckets = arAging || demoData;
  const totalAmount = buckets.reduce((s: number, b: any) => s + b.amount, 0);
  const totalCount = buckets.reduce((s: number, b: any) => s + b.count, 0);
  const over90 = buckets.filter((b: any) => b.bucket.includes('91') || b.bucket.includes('120+')).reduce((s: number, b: any) => s + b.amount, 0);

  return (
    <div className="space-y-6">
      <FadeIn>
        <h1 className="section-title text-3xl">Accounts Receivable Aging</h1>
        <p className="section-subtitle">Outstanding revenue breakdown by aging bucket</p>
      </FadeIn>

      <StaggerContainer className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StaggerItem><KPICard title="Total Outstanding" value={`$${(totalAmount / 1e6).toFixed(1)}M`} icon={DollarSign} color="primary" /></StaggerItem>
        <StaggerItem><KPICard title="Total Claims" value={totalCount.toLocaleString()} icon={Clock} color="accent" /></StaggerItem>
        <StaggerItem><KPICard title="Over 90 Days" value={`$${(over90 / 1e6).toFixed(1)}M`} icon={AlertTriangle} color="danger" /></StaggerItem>
        <StaggerItem><KPICard title="Avg Days" value="47.2" icon={TrendingDown} color="warning" /></StaggerItem>
      </StaggerContainer>

      <FadeIn delay={0.2}>
        <GlassCard className="p-6">
          <h3 className="text-lg font-semibold text-white mb-6">Amount by Aging Bucket</h3>
          <HorizontalBarChart data={buckets} height={300} dataKey="amount" nameKey="bucket" />
        </GlassCard>
      </FadeIn>

      <FadeIn delay={0.3}>
        <GlassCard className="overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="border-b border-dark-700/50 bg-dark-800/30">
                {['Bucket', 'Claims', 'Amount', '%', 'Distribution'].map((h) => (
                  <th key={h} className="text-left text-[10px] text-dark-400 uppercase tracking-wider py-3 px-4 font-semibold">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {buckets.map((b: any, i: number) => (
                <tr key={i} className="table-row">
                  <td className="py-3 px-4 text-sm text-white font-medium">{b.bucket}</td>
                  <td className="py-3 px-4 text-sm text-dark-300">{b.count.toLocaleString()}</td>
                  <td className="py-3 px-4 text-sm text-white font-medium">${(b.amount / 1e6).toFixed(2)}M</td>
                  <td className="py-3 px-4 text-sm text-dark-300">{b.percentage}%</td>
                  <td className="py-3 px-4">
                    <div className="w-full bg-dark-700/50 rounded-full h-2.5">
                      <div className={`h-2.5 rounded-full transition-all ${i < 2 ? 'bg-success-500' : i < 3 ? 'bg-warning-500' : 'bg-danger-500'}`} style={{ width: `${b.percentage}%` }} />
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </GlassCard>
      </FadeIn>
    </div>
  );
}
