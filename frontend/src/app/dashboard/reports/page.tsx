'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { BarChart3, DollarSign, TrendingDown, FileDown, Calendar } from 'lucide-react';
import { FadeIn, GlassCard } from '@/components/Animated';
import KPICard from '@/components/KPICard';
import { CategoryPieChart, AmountBarChart } from '@/components/Charts';

const demoExecutive = {
  claims: { total: 15420, denied: 2847, denial_rate: 18.46 },
  financials: { total_billed: 42500000, total_paid: 34800000, denied_amount: 7200000, collection_rate: 81.88 },
};

const demoPayer = [
  { payer_name: 'Blue Cross Blue Shield', denied_count: 542, denied_amount: 1850000 },
  { payer_name: 'United Healthcare', denied_count: 478, denied_amount: 1620000 },
  { payer_name: 'Aetna', denied_count: 356, denied_amount: 1180000 },
  { payer_name: 'Cigna', denied_count: 289, denied_amount: 920000 },
  { payer_name: 'Humana', denied_count: 198, denied_amount: 680000 },
  { payer_name: 'Medicare', denied_count: 156, denied_amount: 540000 },
];

const demoProvider = [
  { provider_npi: '1234567890', total_claims: 450, denied_claims: 112, denial_rate: 24.89, total_billed: 1200000 },
  { provider_npi: '2345678901', total_claims: 380, denied_claims: 78, denial_rate: 20.53, total_billed: 980000 },
  { provider_npi: '3456789012', total_claims: 520, denied_claims: 85, denial_rate: 16.35, total_billed: 1450000 },
  { provider_npi: '4567890123', total_claims: 290, denied_claims: 42, denial_rate: 14.48, total_billed: 780000 },
  { provider_npi: '5678901234', total_claims: 410, denied_claims: 53, denial_rate: 12.93, total_billed: 1100000 },
];

const denialByCategory = [
  { category: 'Authorization', count: 620, percentage: 21.8, amount: 2100000 },
  { category: 'Eligibility', count: 510, percentage: 17.9, amount: 1700000 },
  { category: 'Medical Necessity', count: 445, percentage: 15.6, amount: 1500000 },
  { category: 'Documentation', count: 380, percentage: 13.3, amount: 1200000 },
  { category: 'Modifier', count: 310, percentage: 10.9, amount: 890000 },
  { category: 'Timely Filing', count: 240, percentage: 8.4, amount: 650000 },
  { category: 'Payer Issue', count: 195, percentage: 6.8, amount: 520000 },
  { category: 'Provider Issue', count: 147, percentage: 5.2, amount: 380000 },
];

export default function ReportsPage() {
  const [dateRange, setDateRange] = useState('last_30');

  return (
    <div className="space-y-6">
      <FadeIn>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">Reports & Analytics</h1>
            <p className="text-dark-400 mt-1">Executive summaries, payer analysis, and exports</p>
          </div>
          <div className="flex items-center gap-3">
            <select value={dateRange} onChange={e => setDateRange(e.target.value)} className="input-field text-sm">
              <option value="last_7">Last 7 Days</option>
              <option value="last_30">Last 30 Days</option>
              <option value="last_90">Last 90 Days</option>
              <option value="ytd">Year to Date</option>
            </select>
            <button className="btn-secondary flex items-center gap-2 text-sm">
              <FileDown className="w-4 h-4" /> Export CSV
            </button>
          </div>
        </div>
      </FadeIn>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard title="Total Claims" value={demoExecutive.claims.total.toLocaleString()} icon={BarChart3} color="primary" />
        <KPICard title="Denial Rate" value={`${demoExecutive.claims.denial_rate}%`} icon={TrendingDown} color="danger" trend={{ value: 2.3, positive: false }} />
        <KPICard title="Total Billed" value={`$${(demoExecutive.financials.total_billed / 1000000).toFixed(1)}M`} icon={DollarSign} color="accent" />
        <KPICard title="Collection Rate" value={`${demoExecutive.financials.collection_rate}%`} icon={Calendar} color="success" trend={{ value: 1.5, positive: true }} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <GlassCard>
          <h2 className="text-lg font-semibold text-white mb-4">Denial by Category</h2>
          <CategoryPieChart data={denialByCategory} />
        </GlassCard>

        <GlassCard>
          <h2 className="text-lg font-semibold text-white mb-4">Top Denying Payers</h2>
          <div className="space-y-3">
            {demoPayer.map((p, i) => (
              <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-dark-800/30">
                <div>
                  <p className="text-sm font-medium text-white">{p.payer_name}</p>
                  <p className="text-xs text-dark-400">{p.denied_count} denials</p>
                </div>
                <div className="text-right">
                  <p className="text-sm font-medium text-danger-400">${(p.denied_amount / 1000).toFixed(0)}K</p>
                  <div className="w-24 bg-dark-700 rounded-full h-1.5 mt-1">
                    <div className="bg-danger-500 h-1.5 rounded-full" style={{ width: `${(p.denied_amount / demoPayer[0].denied_amount) * 100}%` }} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      <GlassCard>
        <h2 className="text-lg font-semibold text-white mb-4">Provider Denial Rates</h2>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-dark-700/50">
                <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Provider NPI</th>
                <th className="text-right py-3 px-4 text-xs font-medium text-dark-400 uppercase">Total Claims</th>
                <th className="text-right py-3 px-4 text-xs font-medium text-dark-400 uppercase">Denied</th>
                <th className="text-right py-3 px-4 text-xs font-medium text-dark-400 uppercase">Denial Rate</th>
                <th className="text-right py-3 px-4 text-xs font-medium text-dark-400 uppercase">Total Billed</th>
              </tr>
            </thead>
            <tbody>
              {demoProvider.map((p, i) => (
                <tr key={i} className="border-b border-dark-800/50 hover:bg-dark-800/30">
                  <td className="py-3 px-4 text-sm font-mono text-white">{p.provider_npi}</td>
                  <td className="py-3 px-4 text-sm text-right text-dark-300">{p.total_claims}</td>
                  <td className="py-3 px-4 text-sm text-right text-danger-400">{p.denied_claims}</td>
                  <td className="py-3 px-4 text-sm text-right">
                    <span className={`font-medium ${p.denial_rate > 20 ? 'text-danger-400' : p.denial_rate > 15 ? 'text-warning-400' : 'text-success-400'}`}>{p.denial_rate}%</span>
                  </td>
                  <td className="py-3 px-4 text-sm text-right text-dark-300">${(p.total_billed / 1000).toFixed(0)}K</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
