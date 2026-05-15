'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { claimsAPI } from '@/lib/api';
import { GlassCard, FadeIn } from '@/components/Animated';
import LoadingSpinner from '@/components/LoadingSpinner';
import { Search, Filter, FileText, ChevronLeft, ChevronRight, Eye } from 'lucide-react';
import clsx from 'clsx';

const demoClaims = [
  { id: 1, claim_id: 'CLM-2026-0001', patient_name: 'John Smith', payer_name: 'Aetna', cpt_code: '99213', primary_icd10: 'J06.9', billed_amount: 2500, claim_status: 'denied', is_denied: true, denial_code: 'N290', ptl_risk_score: 87, service_date: '2026-04-15' },
  { id: 2, claim_id: 'CLM-2026-0002', patient_name: 'Sarah Johnson', payer_name: 'UnitedHealth', cpt_code: '99214', primary_icd10: 'M54.5', billed_amount: 4200, claim_status: 'submitted', is_denied: false, denial_code: null, ptl_risk_score: 42, service_date: '2026-04-18' },
  { id: 3, claim_id: 'CLM-2026-0003', patient_name: 'Michael Chen', payer_name: 'Cigna', cpt_code: '99215', primary_icd10: 'E11.9', billed_amount: 6800, claim_status: 'paid', is_denied: false, denial_code: null, ptl_risk_score: 12, service_date: '2026-04-20' },
  { id: 4, claim_id: 'CLM-2026-0004', patient_name: 'Emily Davis', payer_name: 'BlueCross', cpt_code: '99203', primary_icd10: 'I10', billed_amount: 3100, claim_status: 'denied', is_denied: true, denial_code: 'MA04', ptl_risk_score: 92, service_date: '2026-04-22' },
  { id: 5, claim_id: 'CLM-2026-0005', patient_name: 'Robert Williams', payer_name: 'Humana', cpt_code: '99204', primary_icd10: 'K21.0', billed_amount: 5400, claim_status: 'pending', is_denied: false, denial_code: null, ptl_risk_score: 65, service_date: '2026-04-25' },
  { id: 6, claim_id: 'CLM-2026-0006', patient_name: 'Lisa Brown', payer_name: 'Aetna', cpt_code: '99213', primary_icd10: 'N39.0', billed_amount: 1800, claim_status: 'paid', is_denied: false, denial_code: null, ptl_risk_score: 8, service_date: '2026-04-28' },
  { id: 7, claim_id: 'CLM-2026-0007', patient_name: 'David Wilson', payer_name: 'Medicare', cpt_code: '99205', primary_icd10: 'G43.909', billed_amount: 7200, claim_status: 'denied', is_denied: true, denial_code: 'M76', ptl_risk_score: 95, service_date: '2026-05-01' },
  { id: 8, claim_id: 'CLM-2026-0008', patient_name: 'Jennifer Martinez', payer_name: 'UnitedHealth', cpt_code: '99214', primary_icd10: 'J45.20', billed_amount: 3900, claim_status: 'submitted', is_denied: false, denial_code: null, ptl_risk_score: 55, service_date: '2026-05-03' },
];

const statusColors: Record<string, string> = {
  submitted: 'badge-info',
  pending: 'badge-warning',
  paid: 'badge-success',
  denied: 'badge-danger',
  appealed: 'badge-accent',
};

export default function ClaimsPage() {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [page, setPage] = useState(1);
  const router = useRouter();

  const { data, isLoading } = useQuery({
    queryKey: ['claims', search, statusFilter, page],
    queryFn: () => claimsAPI.list({ search, status: statusFilter !== 'all' ? statusFilter : undefined, page, per_page: 10 }).then(r => r.data),
    placeholderData: { items: demoClaims, total: 24, page: 1, per_page: 10, pages: 3 },
  });

  const claims = data?.items || demoClaims;

  const getRiskBadge = (score: number | null) => {
    if (!score) return null;
    if (score >= 75) return <span className="badge-danger">{score}</span>;
    if (score >= 50) return <span className="badge-warning">{score}</span>;
    if (score >= 25) return <span className="badge-info">{score}</span>;
    return <span className="badge-success">{score}</span>;
  };

  return (
    <div className="space-y-6">
      <FadeIn>
        <div>
          <h1 className="section-title text-3xl">Claims Management</h1>
          <p className="section-subtitle">View, search, and analyze healthcare claims</p>
        </div>
      </FadeIn>

      {/* Filters */}
      <FadeIn delay={0.1}>
        <GlassCard className="p-4">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => { setSearch(e.target.value); setPage(1); }}
                className="input-field pl-10"
                placeholder="Search by claim ID, patient, payer..."
              />
            </div>
            <div className="flex items-center gap-2">
              <Filter className="w-4 h-4 text-dark-400" />
              {['all', 'submitted', 'pending', 'paid', 'denied'].map((s) => (
                <button
                  key={s}
                  onClick={() => { setStatusFilter(s); setPage(1); }}
                  className={clsx(
                    'px-3 py-1.5 rounded-lg text-xs font-medium transition-all capitalize',
                    statusFilter === s ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30' : 'text-dark-400 hover:text-white hover:bg-dark-700/50'
                  )}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        </GlassCard>
      </FadeIn>

      {/* Table */}
      <FadeIn delay={0.2}>
        <GlassCard className="overflow-hidden">
          {isLoading && !data ? <LoadingSpinner /> : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-dark-700/50 bg-dark-800/30">
                    {['Claim ID', 'Patient', 'Payer', 'CPT', 'ICD-10', 'Amount', 'Status', 'Risk', 'Date', ''].map((h) => (
                      <th key={h} className="text-left text-[10px] text-dark-400 uppercase tracking-wider py-3 px-4 font-semibold">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {claims.map((claim: any) => (
                    <tr key={claim.id} className="table-row cursor-pointer" onClick={() => router.push(`/dashboard/claims/${claim.claim_id}`)}>
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <FileText className="w-4 h-4 text-primary-400" />
                          <span className="text-sm text-white font-mono">{claim.claim_id}</span>
                        </div>
                      </td>
                      <td className="py-3 px-4 text-sm text-dark-300">{claim.patient_name}</td>
                      <td className="py-3 px-4 text-sm text-dark-300">{claim.payer_name}</td>
                      <td className="py-3 px-4 text-sm text-dark-300 font-mono">{claim.cpt_code}</td>
                      <td className="py-3 px-4 text-sm text-dark-300 font-mono">{claim.primary_icd10}</td>
                      <td className="py-3 px-4 text-sm text-white font-medium">${claim.billed_amount.toLocaleString()}</td>
                      <td className="py-3 px-4"><span className={statusColors[claim.claim_status] || 'badge-info'}>{claim.claim_status}</span></td>
                      <td className="py-3 px-4">{getRiskBadge(claim.ptl_risk_score)}</td>
                      <td className="py-3 px-4 text-sm text-dark-400">{claim.service_date}</td>
                      <td className="py-3 px-4"><Eye className="w-4 h-4 text-dark-500 hover:text-primary-400 transition-colors" /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          <div className="flex items-center justify-between px-4 py-3 border-t border-dark-700/30">
            <p className="text-xs text-dark-400">Showing {claims.length} of {data?.total || 24} claims</p>
            <div className="flex items-center gap-2">
              <button onClick={() => setPage(Math.max(1, page - 1))} disabled={page <= 1} className="p-1.5 rounded-lg text-dark-400 hover:text-white hover:bg-dark-700/50 disabled:opacity-30">
                <ChevronLeft className="w-4 h-4" />
              </button>
              <span className="text-sm text-dark-300">Page {page}</span>
              <button onClick={() => setPage(page + 1)} disabled={page >= (data?.pages || 3)} className="p-1.5 rounded-lg text-dark-400 hover:text-white hover:bg-dark-700/50 disabled:opacity-30">
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </GlassCard>
      </FadeIn>
    </div>
  );
}
