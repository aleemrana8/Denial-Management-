'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Ban, AlertCircle, CheckCircle, Clock, DollarSign, TrendingUp, Search, Filter } from 'lucide-react';
import { FadeIn, GlassCard } from '@/components/Animated';
import KPICard from '@/components/KPICard';

const demoSummary = {
  total_denials: 1247,
  open: 342,
  in_appeal: 189,
  resolved: 716,
  total_denied_amount: 4235000,
  total_recovered: 2890000,
  recovery_rate: 68.24,
};

const demoDenials = [
  { id: 1, claim_id: 'CLM-2024-001', denial_code: 'CO16', denial_category: 'documentation', denied_amount: 4500, status: 'open', assigned_to: 'Dr. Smith', created_at: '2024-01-15' },
  { id: 2, claim_id: 'CLM-2024-002', denial_code: 'N290', denial_category: 'authorization', denied_amount: 12800, status: 'in_appeal', assigned_to: 'J. Williams', created_at: '2024-01-14' },
  { id: 3, claim_id: 'CLM-2024-003', denial_code: 'MA04', denial_category: 'modifier', denied_amount: 2300, status: 'resolved', assigned_to: 'A. Johnson', created_at: '2024-01-13' },
  { id: 4, claim_id: 'CLM-2024-004', denial_code: 'CO50', denial_category: 'eligibility', denied_amount: 8900, status: 'open', assigned_to: null, created_at: '2024-01-12' },
  { id: 5, claim_id: 'CLM-2024-005', denial_code: 'N823', denial_category: 'medical_necessity', denied_amount: 15200, status: 'in_appeal', assigned_to: 'Dr. Lee', created_at: '2024-01-11' },
  { id: 6, claim_id: 'CLM-2024-006', denial_code: 'N259', denial_category: 'timely_filing', denied_amount: 3400, status: 'open', assigned_to: null, created_at: '2024-01-10' },
  { id: 7, claim_id: 'CLM-2024-007', denial_code: 'N432', denial_category: 'payer_issue', denied_amount: 6700, status: 'resolved', assigned_to: 'M. Brown', created_at: '2024-01-09' },
  { id: 8, claim_id: 'CLM-2024-008', denial_code: 'N657', denial_category: 'provider_issue', denied_amount: 9100, status: 'open', assigned_to: 'K. Davis', created_at: '2024-01-08' },
];

const statusColors: Record<string, string> = {
  open: 'badge-danger',
  in_appeal: 'badge-warning',
  resolved: 'badge-success',
};

const categoryColors: Record<string, string> = {
  authorization: 'text-red-400',
  modifier: 'text-orange-400',
  eligibility: 'text-yellow-400',
  documentation: 'text-blue-400',
  medical_necessity: 'text-purple-400',
  timely_filing: 'text-pink-400',
  payer_issue: 'text-cyan-400',
  provider_issue: 'text-green-400',
};

export default function DenialsPage() {
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');

  const filtered = demoDenials.filter(d => {
    if (filter !== 'all' && d.status !== filter) return false;
    if (search && !d.claim_id.toLowerCase().includes(search.toLowerCase()) && !d.denial_code.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      <FadeIn>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">Denial Management</h1>
            <p className="text-dark-400 mt-1">Track, appeal, and resolve claim denials</p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-sm text-dark-400">Recovery Rate</span>
            <span className="text-2xl font-bold text-success-400">{demoSummary.recovery_rate}%</span>
          </div>
        </div>
      </FadeIn>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard title="Open Denials" value={demoSummary.open} icon={AlertCircle} color="danger" trend={{ value: 5, positive: false }} />
        <KPICard title="In Appeal" value={demoSummary.in_appeal} icon={Clock} color="warning" trend={{ value: 12, positive: true }} />
        <KPICard title="Resolved" value={demoSummary.resolved} icon={CheckCircle} color="success" trend={{ value: 8, positive: true }} />
        <KPICard title="Recovered" value={`$${(demoSummary.total_recovered / 1000000).toFixed(1)}M`} icon={DollarSign} color="primary" trend={{ value: 15, positive: true }} />
      </div>

      <GlassCard>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-4">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" />
              <input type="text" placeholder="Search denials..." value={search} onChange={e => setSearch(e.target.value)} className="input-field pl-10 w-64" />
            </div>
            <div className="flex gap-2">
              {['all', 'open', 'in_appeal', 'resolved'].map(s => (
                <button key={s} onClick={() => setFilter(s)} className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${filter === s ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30' : 'text-dark-400 hover:text-white'}`}>
                  {s === 'all' ? 'All' : s === 'in_appeal' ? 'In Appeal' : s.charAt(0).toUpperCase() + s.slice(1)}
                </button>
              ))}
            </div>
          </div>
          <span className="text-sm text-dark-400">{filtered.length} denials</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-dark-700/50">
                <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Claim ID</th>
                <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Code</th>
                <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Category</th>
                <th className="text-right py-3 px-4 text-xs font-medium text-dark-400 uppercase">Amount</th>
                <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Status</th>
                <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Assigned</th>
                <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Date</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((d, i) => (
                <motion.tr key={d.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }} className="border-b border-dark-800/50 hover:bg-dark-800/30 transition-colors">
                  <td className="py-3 px-4 text-sm font-mono text-white">{d.claim_id}</td>
                  <td className="py-3 px-4 text-sm font-mono text-accent-400">{d.denial_code}</td>
                  <td className="py-3 px-4 text-sm"><span className={categoryColors[d.denial_category] || 'text-dark-300'}>{d.denial_category.replace('_', ' ')}</span></td>
                  <td className="py-3 px-4 text-sm text-right font-medium text-white">${d.denied_amount.toLocaleString()}</td>
                  <td className="py-3 px-4"><span className={`${statusColors[d.status]} text-xs`}>{d.status === 'in_appeal' ? 'In Appeal' : d.status}</span></td>
                  <td className="py-3 px-4 text-sm text-dark-300">{d.assigned_to || '—'}</td>
                  <td className="py-3 px-4 text-sm text-dark-400">{d.created_at}</td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
