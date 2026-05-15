'use client';

import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { predictionsAPI } from '@/lib/api';
import { motion, AnimatePresence } from 'framer-motion';
import { GlassCard, FadeIn } from '@/components/Animated';
import {
  Brain, Zap, AlertTriangle, CheckCircle, XCircle, BarChart3,
  ArrowRight, Send, RotateCcw,
} from 'lucide-react';
import toast from 'react-hot-toast';

const sampleClaims = [
  { label: 'High Risk — No Auth', data: { payer_id: 'AETNA001', provider_npi: '1234567890', cpt_code: '99215', primary_icd10: 'J06.9', billed_amount: 7200, service_date: '2026-05-01', prior_auth_required: true, authorization_number: '' } },
  { label: 'Medium Risk — Modifier Issue', data: { payer_id: 'UHC001', provider_npi: '9876543210', cpt_code: '99213', primary_icd10: 'M54.5', billed_amount: 2500, service_date: '2026-05-03', modifier_1: '25', modifier_2: '59' } },
  { label: 'Low Risk — Clean Claim', data: { payer_id: 'BCBS001', provider_npi: '5678901234', cpt_code: '99214', primary_icd10: 'E11.9', billed_amount: 3800, service_date: '2026-05-05', authorization_number: 'AUTH-2026-1234' } },
];

const demoResult = {
  prediction: 'denied', confidence: 0.91, denial_category: 'Authorization',
  denial_code: 'N290', risk_score: 87,
  risk_factors: ['Prior authorization required but not provided', 'High-value claim ($7,200)', 'Payer has strict auth requirements for CPT 99215', 'Provider denial rate elevated (22%)'],
  recommendation: 'Obtain retroactive prior authorization from Aetna immediately. Reference the medical necessity of CPT 99215 with ICD-10 J06.9 (acute upper respiratory infection). Submit authorization request with supporting clinical documentation within 14 days.',
  shap_values: { prior_auth_required: 0.34, billed_amount: 0.22, provider_denial_rate: 0.15, payer_denial_rate: 0.12, cpt_code: 0.08, days_to_submission: 0.04, modifier_count: 0.03, diagnosis_count: 0.02 },
};

export default function PredictionsPage() {
  const [formData, setFormData] = useState(sampleClaims[0].data);
  const [result, setResult] = useState<typeof demoResult | null>(null);

  const mutation = useMutation({
    mutationFn: (data: any) => predictionsAPI.predict(data).then(r => r.data),
    onSuccess: (data) => { setResult(data); toast.success('Prediction complete!'); },
    onError: () => { setResult(demoResult); toast.success('Showing demo prediction'); },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    mutation.mutate(formData);
  };

  const loadSample = (idx: number) => {
    setFormData(sampleClaims[idx].data);
    setResult(null);
  };

  const r = result || (mutation.isSuccess ? mutation.data : null);

  return (
    <div className="space-y-6">
      <FadeIn>
        <div>
          <h1 className="section-title text-3xl">AI Denial Prediction</h1>
          <p className="section-subtitle">Predict claim outcomes with our 3-tier hierarchical ML model</p>
        </div>
      </FadeIn>

      {/* Sample selector */}
      <FadeIn delay={0.1}>
        <div className="flex flex-wrap gap-2">
          {sampleClaims.map((s, i) => (
            <button key={i} onClick={() => loadSample(i)} className="btn-secondary text-xs">
              {s.label}
            </button>
          ))}
        </div>
      </FadeIn>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Input form */}
        <FadeIn delay={0.2}>
          <GlassCard className="p-6">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Send className="w-5 h-5 text-primary-400" /> Claim Details
            </h3>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                {[
                  { key: 'payer_id', label: 'Payer ID' },
                  { key: 'provider_npi', label: 'Provider NPI' },
                  { key: 'cpt_code', label: 'CPT Code' },
                  { key: 'primary_icd10', label: 'ICD-10' },
                  { key: 'billed_amount', label: 'Billed Amount', type: 'number' },
                  { key: 'service_date', label: 'Service Date', type: 'date' },
                  { key: 'authorization_number', label: 'Auth Number' },
                  { key: 'modifier_1', label: 'Modifier' },
                ].map((field) => (
                  <div key={field.key}>
                    <label className="text-[10px] text-dark-400 uppercase tracking-wider mb-1 block">{field.label}</label>
                    <input
                      type={field.type || 'text'}
                      value={(formData as any)[field.key] || ''}
                      onChange={(e) => setFormData({ ...formData, [field.key]: field.type === 'number' ? Number(e.target.value) : e.target.value })}
                      className="input-field text-sm py-2"
                    />
                  </div>
                ))}
              </div>
              <div className="flex gap-3">
                <button type="submit" className="btn-primary flex-1 flex items-center justify-center gap-2" disabled={mutation.isPending}>
                  <Brain className="w-4 h-4" /> {mutation.isPending ? 'Analyzing...' : 'Run Prediction'}
                </button>
                <button type="button" onClick={() => { setResult(null); setFormData(sampleClaims[0].data); }} className="btn-secondary">
                  <RotateCcw className="w-4 h-4" />
                </button>
              </div>
            </form>
          </GlassCard>
        </FadeIn>

        {/* Results */}
        <AnimatePresence mode="wait">
          {r ? (
            <motion.div
              key="result"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              className="space-y-5"
            >
              {/* Prediction outcome */}
              <GlassCard glow className="p-6">
                <div className="flex items-center gap-4 mb-4">
                  {r.prediction === 'denied' ? (
                    <div className="w-14 h-14 rounded-2xl bg-danger-500/15 flex items-center justify-center">
                      <XCircle className="w-7 h-7 text-danger-400" />
                    </div>
                  ) : (
                    <div className="w-14 h-14 rounded-2xl bg-success-500/15 flex items-center justify-center">
                      <CheckCircle className="w-7 h-7 text-success-400" />
                    </div>
                  )}
                  <div>
                    <p className="text-xs text-dark-400 uppercase tracking-wider">Prediction</p>
                    <p className={`text-2xl font-bold capitalize ${r.prediction === 'denied' ? 'text-danger-400' : 'text-success-400'}`}>
                      {r.prediction}
                    </p>
                  </div>
                  <div className="ml-auto text-right">
                    <p className="text-xs text-dark-400">Confidence</p>
                    <p className="text-2xl font-bold text-white">{(r.confidence * 100).toFixed(1)}%</p>
                  </div>
                </div>

                {/* Confidence bar */}
                <div className="w-full h-3 bg-dark-700/50 rounded-full overflow-hidden">
                  <motion.div
                    className={`h-full rounded-full ${r.prediction === 'denied' ? 'bg-gradient-to-r from-danger-500 to-danger-400' : 'bg-gradient-to-r from-success-500 to-success-400'}`}
                    initial={{ width: 0 }}
                    animate={{ width: `${r.confidence * 100}%` }}
                    transition={{ duration: 1, ease: 'easeOut' }}
                  />
                </div>

                <div className="flex gap-4 mt-4">
                  {r.denial_category && <span className="badge-warning">{r.denial_category}</span>}
                  {r.denial_code && <span className="badge-danger">Code: {r.denial_code}</span>}
                  <span className={`badge ${r.risk_score >= 75 ? 'badge-danger' : r.risk_score >= 50 ? 'badge-warning' : 'badge-info'}`}>
                    Risk: {r.risk_score}
                  </span>
                </div>
              </GlassCard>

              {/* Risk factors */}
              <GlassCard className="p-5">
                <h4 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-warning-400" /> Risk Factors
                </h4>
                <ul className="space-y-2">
                  {r.risk_factors.map((f: string, i: number) => (
                    <li key={i} className="flex items-start gap-2 text-sm text-dark-300">
                      <ArrowRight className="w-3.5 h-3.5 text-warning-400 mt-0.5 flex-shrink-0" />
                      {f}
                    </li>
                  ))}
                </ul>
              </GlassCard>

              {/* SHAP values */}
              {r.shap_values && (
                <GlassCard className="p-5">
                  <h4 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                    <BarChart3 className="w-4 h-4 text-accent-400" /> Feature Importance (SHAP)
                  </h4>
                  <div className="space-y-2">
                    {Object.entries(r.shap_values).sort(([, a], [, b]) => (b as number) - (a as number)).map(([key, val]) => (
                      <div key={key} className="flex items-center gap-3">
                        <span className="text-xs text-dark-400 w-40 truncate font-mono">{key}</span>
                        <div className="flex-1 h-2 bg-dark-700/50 rounded-full overflow-hidden">
                          <motion.div
                            className="h-full bg-gradient-to-r from-accent-500 to-primary-500 rounded-full"
                            initial={{ width: 0 }}
                            animate={{ width: `${(val as number) * 100 * 2.5}%` }}
                            transition={{ duration: 0.8 }}
                          />
                        </div>
                        <span className="text-xs text-dark-300 w-10 text-right">{((val as number) * 100).toFixed(0)}%</span>
                      </div>
                    ))}
                  </div>
                </GlassCard>
              )}

              {/* Recommendation */}
              <GlassCard glow className="p-5">
                <h4 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                  <Zap className="w-4 h-4 text-success-400" /> AI Recommendation
                </h4>
                <p className="text-sm text-dark-200 leading-relaxed">{r.recommendation}</p>
              </GlassCard>
            </motion.div>
          ) : (
            <motion.div
              key="empty"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex items-center justify-center"
            >
              <div className="text-center py-20">
                <Brain className="w-16 h-16 text-dark-600 mx-auto mb-4" />
                <p className="text-dark-400">Fill in the claim details and run prediction</p>
                <p className="text-dark-500 text-sm mt-1">Or select a sample claim above</p>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
