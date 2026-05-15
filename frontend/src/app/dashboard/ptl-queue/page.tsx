'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { dashboardAPI } from '@/lib/api';
import { GlassCard, FadeIn, StaggerContainer, StaggerItem } from '@/components/Animated';
import KPICard from '@/components/KPICard';
import { AlertTriangle, Target, DollarSign, TrendingUp, Filter, Zap } from 'lucide-react';
import clsx from 'clsx';

const demoQueue = [
  { claim_id: 'CLM-2026-0007', patient_id: 'P-10048', payer_name: 'Medicare', cpt_code: '99205', primary_icd10: 'G43.909', billed_amount: 7200, ptl_risk_score: 95, predicted_outcome: 'denied', predicted_denial_category: 'Medical Necessity', ai_recommendation: 'Add supporting documentation for medical necessity of E/M level 5 visit.' },
  { claim_id: 'CLM-2026-0004', patient_id: 'P-10045', payer_name: 'BlueCross', cpt_code: '99203', primary_icd10: 'I10', billed_amount: 3100, ptl_risk_score: 92, predicted_outcome: 'denied', predicted_denial_category: 'Modifier', ai_recommendation: 'Review modifier usage for new patient visit with hypertension diagnosis.' },
  { claim_id: 'CLM-2026-0001', patient_id: 'P-10042', payer_name: 'Aetna', cpt_code: '99213', primary_icd10: 'J06.9', billed_amount: 2500, ptl_risk_score: 87, predicted_outcome: 'denied', predicted_denial_category: 'Authorization', ai_recommendation: 'Obtain retroactive prior authorization from Aetna for CPT 99213.' },
  { claim_id: 'CLM-2026-0010', patient_id: 'P-10051', payer_name: 'Cigna', cpt_code: '99215', primary_icd10: 'M79.3', billed_amount: 8500, ptl_risk_score: 78, predicted_outcome: 'denied', predicted_denial_category: 'Coding', ai_recommendation: 'Verify ICD-10 M79.3 specificity. Consider more specific code for panniculitis.' },
  { claim_id: 'CLM-2026-0005', patient_id: 'P-10046', payer_name: 'Humana', cpt_code: '99204', primary_icd10: 'K21.0', billed_amount: 5400, ptl_risk_score: 65, predicted_outcome: 'denied', predicted_denial_category: 'Eligibility', ai_recommendation: 'Verify patient eligibility with Humana before resubmission.' },
  { claim_id: 'CLM-2026-0008', patient_id: 'P-10049', payer_name: 'UnitedHealth', cpt_code: '99214', primary_icd10: 'J45.20', billed_amount: 3900, ptl_risk_score: 55, predicted_outcome: 'denied', predicted_denial_category: 'Authorization', ai_recommendation: 'Obtain prior authorization for asthma management visit.' },
  { claim_id: 'CLM-2026-0012', patient_id: 'P-10053', payer_name: 'Aetna', cpt_code: '99213', primary_icd10: 'R10.9', billed_amount: 2200, ptl_risk_score: 42, predicted_outcome: 'denied', predicted_denial_category: 'Coding', ai_recommendation: 'ICD-10 R10.9 is unspecified. Use more specific abdominal pain code.' },
  { claim_id: 'CLM-2026-0015', patient_id: 'P-10056', payer_name: 'Medicare', cpt_code: '99212', primary_icd10: 'Z00.00', billed_amount: 1500, ptl_risk_score: 28, predicted_outcome: 'denied', predicted_denial_category: 'Timely Filing', ai_recommendation: 'Ensure claim is filed within Medicare 365-day timely filing limit.' },
];

const riskLevels = [
  { key: 'all', label: 'All', color: '' },
  { key: 'critical', label: 'Critical (75+)', color: 'text-danger-400' },
  { key: 'high', label: 'High (50-74)', color: 'text-warning-400' },
  { key: 'medium', label: 'Medium (25-49)', color: 'text-primary-400' },
];

export default function PTLQueuePage() {
  const [riskFilter, setRiskFilter] = useState('all');

  const { data: queue } = useQuery({
    queryKey: ['ptlQueue'],
    queryFn: () => dashboardAPI.ptlQueue().then(r => r.data),
    placeholderData: demoQueue,
  });

  const items = (queue || demoQueue).filter((item: any) => {
    if (riskFilter === 'critical') return item.ptl_risk_score >= 75;
    if (riskFilter === 'high') return item.ptl_risk_score >= 50 && item.ptl_risk_score < 75;
    if (riskFilter === 'medium') return item.ptl_risk_score >= 25 && item.ptl_risk_score < 50;
    return true;
  });

  const totalAtRisk = (queue || demoQueue).length;
  const criticalCount = (queue || demoQueue).filter((i: any) => i.ptl_risk_score >= 75).length;
  const totalAmount = (queue || demoQueue).reduce((s: number, i: any) => s + i.billed_amount, 0);

  const getRiskColor = (score: number) => {
    if (score >= 75) return 'text-danger-400 bg-danger-500/10 border-danger-500/20';
    if (score >= 50) return 'text-warning-400 bg-warning-500/10 border-warning-500/20';
    return 'text-primary-400 bg-primary-500/10 border-primary-500/20';
  };

  return (
    <div className="space-y-6">
      <FadeIn>
        <h1 className="section-title text-3xl">PTL Priority Queue</h1>
        <p className="section-subtitle">Pre-submission threat list — claims sorted by AI risk score</p>
      </FadeIn>

      <StaggerContainer className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StaggerItem><KPICard title="At-Risk Claims" value={totalAtRisk} icon={AlertTriangle} color="danger" /></StaggerItem>
        <StaggerItem><KPICard title="Critical (75+)" value={criticalCount} icon={Target} color="warning" /></StaggerItem>
        <StaggerItem><KPICard title="Revenue at Risk" value={`$${(totalAmount / 1000).toFixed(0)}K`} icon={DollarSign} color="primary" /></StaggerItem>
        <StaggerItem><KPICard title="Avg Risk Score" value={(items.reduce((s: number, i: any) => s + i.ptl_risk_score, 0) / (items.length || 1)).toFixed(0)} icon={TrendingUp} color="accent" /></StaggerItem>
      </StaggerContainer>

      {/* Filter */}
      <FadeIn delay={0.1}>
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-dark-400" />
          {riskLevels.map((r) => (
            <button
              key={r.key}
              onClick={() => setRiskFilter(r.key)}
              className={clsx(
                'px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
                riskFilter === r.key ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30' : 'text-dark-400 hover:text-white hover:bg-dark-700/50'
              )}
            >
              {r.label}
            </button>
          ))}
        </div>
      </FadeIn>

      {/* Queue */}
      <FadeIn delay={0.2}>
        <div className="space-y-3">
          {items.map((item: any, i: number) => (
            <GlassCard key={item.claim_id} hover className="p-5">
              <div className="flex flex-col md:flex-row md:items-center gap-4">
                {/* Risk score */}
                <div className={`w-16 h-16 rounded-2xl flex items-center justify-center border text-2xl font-bold flex-shrink-0 ${getRiskColor(item.ptl_risk_score)}`}>
                  {item.ptl_risk_score}
                </div>

                {/* Info */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm font-mono text-white font-semibold">{item.claim_id}</span>
                    <span className="badge-danger">{item.predicted_denial_category}</span>
                    <span className="text-xs text-dark-400">{item.payer_name}</span>
                  </div>
                  <div className="flex items-center gap-4 mt-1 text-xs text-dark-400">
                    <span>CPT: {item.cpt_code}</span>
                    <span>ICD: {item.primary_icd10}</span>
                    <span className="text-white font-medium">${item.billed_amount.toLocaleString()}</span>
                  </div>
                </div>

                {/* Recommendation */}
                <div className="md:max-w-sm">
                  <div className="flex items-center gap-1.5 mb-1">
                    <Zap className="w-3.5 h-3.5 text-accent-400" />
                    <span className="text-[10px] text-dark-400 uppercase tracking-wider font-semibold">AI Recommendation</span>
                  </div>
                  <p className="text-xs text-dark-300 line-clamp-2">{item.ai_recommendation}</p>
                </div>
              </div>
            </GlassCard>
          ))}
        </div>
      </FadeIn>
    </div>
  );
}
