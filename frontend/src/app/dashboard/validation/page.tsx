'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { CheckSquare, AlertTriangle, XCircle, CheckCircle, Shield, Loader2 } from 'lucide-react';
import { FadeIn, GlassCard } from '@/components/Animated';

const sampleClaim = {
  claim_id: 'CLM-2024-DEMO',
  patient_id: 'PAT-001',
  patient_gender: 'F',
  provider_npi: '1234567890',
  payer_id: 'BCBS-001',
  primary_icd10: 'M54.5',
  cpt_code: '99213',
  billed_amount: 250,
  service_date: '2024-01-15',
  place_of_service: '11',
  claim_type: 'professional',
};

export default function ValidationPage() {
  const [claim, setClaim] = useState(JSON.stringify(sampleClaim, null, 2));
  const [result, setResult] = useState<null | {
    is_valid: boolean;
    errors: Array<{ rule: string; message: string; field: string }>;
    warnings: Array<{ rule: string; message: string; field: string }>;
    risk_score: number;
    rules_checked: number;
    rules_passed: number;
    rules_failed: number;
  }>(null);
  const [loading, setLoading] = useState(false);

  const handleValidate = () => {
    setLoading(true);
    // Demo validation — in production, call validationAPI.validate()
    setTimeout(() => {
      setResult({
        is_valid: true,
        errors: [],
        warnings: [
          { rule: 'AUTH_HIGH_VALUE', message: 'Consider verifying authorization for this service', field: 'authorization_number' },
          { rule: 'PROVIDER_TAXONOMY_MISSING', message: 'Provider taxonomy code is recommended', field: 'provider_taxonomy' },
        ],
        risk_score: 15,
        rules_checked: 20,
        rules_passed: 18,
        rules_failed: 0,
      });
      setLoading(false);
    }, 800);
  };

  const handleValidateInvalid = () => {
    setLoading(true);
    setTimeout(() => {
      setResult({
        is_valid: false,
        errors: [
          { rule: 'NPI_LUHN_FAIL', message: 'NPI fails Luhn checksum validation', field: 'provider_npi' },
          { rule: 'AUTH_MISSING', message: 'Prior authorization required but missing', field: 'authorization_number' },
        ],
        warnings: [
          { rule: 'TIMELY_FILING_WARNING', message: 'Claim is 340 days old — approaching filing limit', field: 'service_date' },
        ],
        risk_score: 65,
        rules_checked: 20,
        rules_passed: 16,
        rules_failed: 2,
      });
      setLoading(false);
    }, 800);
  };

  return (
    <div className="space-y-6">
      <FadeIn>
        <h1 className="text-2xl font-bold text-white">Claim Validation</h1>
        <p className="text-dark-400 mt-1">Pre-submission validation against 20+ business rules</p>
      </FadeIn>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <GlassCard>
          <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <Shield className="w-5 h-5 text-primary-400" /> Claim Data
          </h2>
          <textarea value={claim} onChange={e => setClaim(e.target.value)} className="input-field w-full h-80 font-mono text-sm" />
          <div className="flex gap-3 mt-4">
            <button onClick={handleValidate} disabled={loading} className="btn-primary flex items-center gap-2">
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckSquare className="w-4 h-4" />} Validate (Valid)
            </button>
            <button onClick={handleValidateInvalid} disabled={loading} className="btn-danger flex items-center gap-2">
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <XCircle className="w-4 h-4" />} Validate (Errors)
            </button>
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="text-lg font-semibold text-white mb-4">Validation Results</h2>
          {!result && <p className="text-dark-400 text-center py-16">Click Validate to check claim</p>}

          {result && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-4">
              <div className={`flex items-center gap-3 p-4 rounded-xl border ${result.is_valid ? 'bg-success-500/10 border-success-500/20' : 'bg-danger-500/10 border-danger-500/20'}`}>
                {result.is_valid ? <CheckCircle className="w-6 h-6 text-success-400" /> : <XCircle className="w-6 h-6 text-danger-400" />}
                <div>
                  <p className={`font-semibold ${result.is_valid ? 'text-success-400' : 'text-danger-400'}`}>{result.is_valid ? 'Claim is Valid' : 'Validation Failed'}</p>
                  <p className="text-sm text-dark-400">{result.rules_passed}/{result.rules_checked} rules passed · Risk: {result.risk_score}%</p>
                </div>
              </div>

              <div className="w-full bg-dark-700 rounded-full h-2">
                <div className={`h-2 rounded-full transition-all ${result.risk_score > 50 ? 'bg-danger-500' : result.risk_score > 25 ? 'bg-warning-500' : 'bg-success-500'}`} style={{ width: `${result.risk_score}%` }} />
              </div>

              {result.errors.length > 0 && (
                <div>
                  <h3 className="text-sm font-medium text-danger-400 mb-2 flex items-center gap-1.5"><XCircle className="w-4 h-4" /> Errors ({result.errors.length})</h3>
                  {result.errors.map((e, i) => (
                    <div key={i} className="p-3 rounded-lg bg-danger-500/5 border border-danger-500/10 mb-2">
                      <p className="text-sm text-white">{e.message}</p>
                      <p className="text-xs text-dark-400 mt-1">Rule: {e.rule} · Field: {e.field}</p>
                    </div>
                  ))}
                </div>
              )}

              {result.warnings.length > 0 && (
                <div>
                  <h3 className="text-sm font-medium text-warning-400 mb-2 flex items-center gap-1.5"><AlertTriangle className="w-4 h-4" /> Warnings ({result.warnings.length})</h3>
                  {result.warnings.map((w, i) => (
                    <div key={i} className="p-3 rounded-lg bg-warning-500/5 border border-warning-500/10 mb-2">
                      <p className="text-sm text-white">{w.message}</p>
                      <p className="text-xs text-dark-400 mt-1">Rule: {w.rule} · Field: {w.field}</p>
                    </div>
                  ))}
                </div>
              )}
            </motion.div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
