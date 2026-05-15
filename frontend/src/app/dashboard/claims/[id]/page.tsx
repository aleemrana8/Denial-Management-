'use client';

import { useParams, useRouter } from 'next/navigation';
import { useQuery, useMutation } from '@tanstack/react-query';
import { claimsAPI, predictionsAPI } from '@/lib/api';
import { GlassCard, FadeIn } from '@/components/Animated';
import LoadingSpinner from '@/components/LoadingSpinner';
import {
  ArrowLeft, Brain, AlertTriangle, Zap, Send, FileText,
  DollarSign, Calendar, User, Building, Stethoscope,
} from 'lucide-react';
import toast from 'react-hot-toast';

const demoClaim = {
  claim_id: 'CLM-2026-0001', patient_name: 'John Smith', patient_id: 'P-10042', patient_dob: '1975-03-15',
  provider_name: 'City Medical Center', provider_npi: '1234567890', payer_name: 'Aetna', payer_id: 'AETNA001',
  primary_icd10: 'J06.9', cpt_code: '99213', billed_amount: 2500, allowed_amount: 2000, paid_amount: 0,
  service_date: '2026-04-15', submission_date: '2026-04-16', claim_status: 'denied', is_denied: true,
  denial_code: 'N290', denial_category: 'Authorization', denial_reason: 'Prior authorization was not obtained',
  predicted_outcome: 'denied', prediction_confidence: 0.94, predicted_denial_category: 'Authorization',
  ptl_risk_score: 87, ai_recommendation: 'Obtain retroactive prior authorization from Aetna. Reference auth requirement for CPT 99213 with ICD-10 J06.9. Submit corrected claim with authorization number within 30 days.',
};

export default function ClaimDetailPage() {
  const params = useParams();
  const router = useRouter();
  const claimId = params.id as string;

  const { data: claim, isLoading } = useQuery({
    queryKey: ['claim', claimId],
    queryFn: () => claimsAPI.get(claimId).then(r => r.data),
    placeholderData: demoClaim,
  });

  const predictMutation = useMutation({
    mutationFn: () => predictionsAPI.predict({ claim_id: claimId }),
    onSuccess: () => toast.success('Prediction complete!'),
    onError: () => toast.error('Prediction failed'),
  });

  const resubmitMutation = useMutation({
    mutationFn: () => claimsAPI.resubmit(claimId),
    onSuccess: () => toast.success('Claim resubmitted!'),
    onError: () => toast.error('Resubmission failed'),
  });

  const c = claim || demoClaim;

  if (isLoading && !claim) return <LoadingSpinner />;

  const infoSections = [
    {
      title: 'Patient Information',
      icon: User,
      items: [
        { label: 'Patient Name', value: c.patient_name },
        { label: 'Patient ID', value: c.patient_id },
        { label: 'Date of Birth', value: c.patient_dob },
      ],
    },
    {
      title: 'Provider',
      icon: Building,
      items: [
        { label: 'Provider Name', value: c.provider_name },
        { label: 'NPI', value: c.provider_npi },
      ],
    },
    {
      title: 'Clinical',
      icon: Stethoscope,
      items: [
        { label: 'ICD-10', value: c.primary_icd10 },
        { label: 'CPT Code', value: c.cpt_code },
      ],
    },
    {
      title: 'Financial',
      icon: DollarSign,
      items: [
        { label: 'Billed', value: `$${c.billed_amount?.toLocaleString()}` },
        { label: 'Allowed', value: c.allowed_amount ? `$${c.allowed_amount.toLocaleString()}` : '—' },
        { label: 'Paid', value: c.paid_amount ? `$${c.paid_amount.toLocaleString()}` : '—' },
      ],
    },
    {
      title: 'Dates',
      icon: Calendar,
      items: [
        { label: 'Service Date', value: c.service_date },
        { label: 'Submitted', value: c.submission_date },
      ],
    },
    {
      title: 'Payer',
      icon: FileText,
      items: [
        { label: 'Payer', value: c.payer_name },
        { label: 'Payer ID', value: c.payer_id },
      ],
    },
  ];

  return (
    <div className="space-y-6">
      <FadeIn>
        <div className="flex items-center gap-4">
          <button onClick={() => router.back()} className="p-2 rounded-xl hover:bg-dark-800/50 text-dark-400 hover:text-white transition-all">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div className="flex-1">
            <h1 className="section-title text-2xl font-mono">{c.claim_id}</h1>
            <p className="section-subtitle">Claim details and AI analysis</p>
          </div>
          <div className="flex items-center gap-3">
            <button onClick={() => predictMutation.mutate()} className="btn-accent flex items-center gap-2 text-sm" disabled={predictMutation.isPending}>
              <Brain className="w-4 h-4" /> {predictMutation.isPending ? 'Predicting...' : 'Run AI Prediction'}
            </button>
            <button onClick={() => resubmitMutation.mutate()} className="btn-primary flex items-center gap-2 text-sm">
              <Send className="w-4 h-4" /> Resubmit
            </button>
          </div>
        </div>
      </FadeIn>

      {/* Status bar */}
      <FadeIn delay={0.1}>
        <GlassCard className="p-4 flex flex-wrap items-center gap-4">
          <span className={`badge ${c.is_denied ? 'badge-danger' : c.claim_status === 'paid' ? 'badge-success' : 'badge-info'}`}>
            {c.claim_status}
          </span>
          {c.denial_code && <span className="badge-warning">Code: {c.denial_code}</span>}
          {c.denial_category && <span className="badge-accent">{c.denial_category}</span>}
          {c.ptl_risk_score && (
            <span className={`badge ${c.ptl_risk_score >= 75 ? 'badge-danger' : c.ptl_risk_score >= 50 ? 'badge-warning' : 'badge-info'}`}>
              Risk: {c.ptl_risk_score}
            </span>
          )}
          {c.prediction_confidence && <span className="badge-info">AI Confidence: {(c.prediction_confidence * 100).toFixed(1)}%</span>}
        </GlassCard>
      </FadeIn>

      {/* Info grid */}
      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
        {infoSections.map((section, i) => (
          <FadeIn key={section.title} delay={0.1 + i * 0.05}>
            <GlassCard hover className="p-5">
              <div className="flex items-center gap-2 mb-3">
                <section.icon className="w-4 h-4 text-primary-400" />
                <h3 className="text-sm font-semibold text-white">{section.title}</h3>
              </div>
              <div className="space-y-2">
                {section.items.map((item) => (
                  <div key={item.label} className="flex items-center justify-between">
                    <span className="text-xs text-dark-400">{item.label}</span>
                    <span className="text-sm text-white font-medium">{item.value || '—'}</span>
                  </div>
                ))}
              </div>
            </GlassCard>
          </FadeIn>
        ))}
      </div>

      {/* AI Recommendation */}
      {(c.ai_recommendation || c.denial_reason) && (
        <FadeIn delay={0.4}>
          <GlassCard glow className="p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 rounded-xl bg-gradient-to-br from-accent-500/20 to-primary-500/20">
                <Zap className="w-5 h-5 text-accent-400" />
              </div>
              <div>
                <h3 className="text-lg font-semibold text-white">AI Recommendation</h3>
                <p className="text-xs text-dark-400">Powered by GPT-4 + ML Analysis</p>
              </div>
            </div>
            {c.denial_reason && (
              <div className="mb-4 p-3 rounded-xl bg-danger-500/5 border border-danger-500/20">
                <p className="text-xs text-danger-400 uppercase tracking-wider mb-1 font-semibold">Denial Reason</p>
                <p className="text-sm text-dark-200">{c.denial_reason}</p>
              </div>
            )}
            {c.ai_recommendation && (
              <div className="p-3 rounded-xl bg-primary-500/5 border border-primary-500/20">
                <p className="text-xs text-primary-400 uppercase tracking-wider mb-1 font-semibold">Recommended Action</p>
                <p className="text-sm text-dark-200 leading-relaxed">{c.ai_recommendation}</p>
              </div>
            )}
          </GlassCard>
        </FadeIn>
      )}
    </div>
  );
}
