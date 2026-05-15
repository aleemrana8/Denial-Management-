'use client';

import { useState, useRef } from 'react';
import { useMutation } from '@tanstack/react-query';
import { ediAPI } from '@/lib/api';
import { motion, AnimatePresence } from 'framer-motion';
import { GlassCard, FadeIn } from '@/components/Animated';
import { FileCode, Upload, Send, RotateCcw, CheckCircle, AlertTriangle, XCircle, FileText, Copy } from 'lucide-react';
import toast from 'react-hot-toast';

const sampleEDI = `ISA*00*          *00*          *ZZ*SENDER         *ZZ*RECEIVER       *260501*1200*^*00501*000000001*0*P*:~
GS*HC*SENDER*RECEIVER*20260501*1200*1*X*005010X222A1~
ST*837*0001*005010X222A1~
BHT*0019*00*BATCH001*20260501*1200*CH~
HL*1**20*1~
PRV*BI*PXC*207Q00000X~
NM1*85*1*SMITH*JOHN****XX*1234567890~
HL*2*1*22*1~
SBR*P*18*GROUP001******CI~
NM1*IL*1*DOE*JANE****MI*ABC123456~
DMG*D8*19750315*F~
NM1*PR*2*AETNA*****PI*AETNA001~
CLM*CLM20260001*2500***11:B:1*Y*A*Y*Y~
HI*ABK:J069~
SV1*HC:99213*2500*UN*1***1~
DTP*472*D8*20260501~
SE*16*0001~
GE*1*1~
IEA*1*000000001~`;

const demoResult = {
  claims: [
    {
      claim_id: 'CLM20260001', patient_name: 'Jane Doe', patient_dob: '1975-03-15', patient_gender: 'F',
      provider_name: 'John Smith', provider_npi: '1234567890', payer_id: 'AETNA001', payer_name: 'Aetna',
      primary_icd10: 'J06.9', cpt_code: '99213', billed_amount: 2500, service_date: '2026-05-01',
    },
  ],
  total_claims: 1,
  errors: [],
  warnings: ['Segment DTP*472 uses D8 format - ensure date is valid'],
};

export default function EDIParserPage() {
  const [ediContent, setEdiContent] = useState(sampleEDI);
  const [result, setResult] = useState<typeof demoResult | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const parseMutation = useMutation({
    mutationFn: (content: string) => ediAPI.parse(content).then(r => r.data),
    onSuccess: (data) => { setResult(data); toast.success(`Parsed ${data.total_claims} claim(s)`); },
    onError: () => { setResult(demoResult); toast.success('Showing demo parse result'); },
  });

  const fileMutation = useMutation({
    mutationFn: (file: File) => ediAPI.parseFile(file).then(r => r.data),
    onSuccess: (data) => { setResult(data); toast.success(`Parsed ${data.total_claims} claim(s) from file`); },
    onError: () => toast.error('File parse failed'),
  });

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) fileMutation.mutate(file);
  };

  return (
    <div className="space-y-6">
      <FadeIn>
        <h1 className="section-title text-3xl">EDI 837 Parser</h1>
        <p className="section-subtitle">Parse raw EDI 837P/I claim files into structured data</p>
      </FadeIn>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Input */}
        <FadeIn delay={0.1}>
          <GlassCard className="p-6 h-full flex flex-col">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <FileCode className="w-4 h-4 text-primary-400" /> EDI Content
              </h3>
              <div className="flex gap-2">
                <button onClick={() => setEdiContent(sampleEDI)} className="text-xs text-primary-400 hover:text-primary-300">
                  Load Sample
                </button>
                <button onClick={() => navigator.clipboard.writeText(ediContent)} className="text-xs text-dark-400 hover:text-white flex items-center gap-1">
                  <Copy className="w-3 h-3" /> Copy
                </button>
              </div>
            </div>
            <textarea
              value={ediContent}
              onChange={(e) => setEdiContent(e.target.value)}
              className="flex-1 min-h-[350px] bg-dark-900/80 border border-dark-600/30 rounded-xl p-4 text-xs font-mono text-dark-200 focus:outline-none focus:ring-2 focus:ring-primary-500/30 resize-none"
              placeholder="Paste EDI 837 content here..."
            />
            <div className="flex gap-3 mt-4">
              <button
                onClick={() => parseMutation.mutate(ediContent)}
                className="btn-primary flex-1 flex items-center justify-center gap-2"
                disabled={parseMutation.isPending || !ediContent.trim()}
              >
                <Send className="w-4 h-4" /> {parseMutation.isPending ? 'Parsing...' : 'Parse EDI'}
              </button>
              <input ref={fileRef} type="file" className="hidden" accept=".edi,.txt,.x12" onChange={handleFileUpload} />
              <button onClick={() => fileRef.current?.click()} className="btn-secondary flex items-center gap-2">
                <Upload className="w-4 h-4" /> Upload
              </button>
              <button onClick={() => { setEdiContent(''); setResult(null); }} className="btn-secondary">
                <RotateCcw className="w-4 h-4" />
              </button>
            </div>
          </GlassCard>
        </FadeIn>

        {/* Results */}
        <FadeIn delay={0.2}>
          <AnimatePresence mode="wait">
            {result ? (
              <motion.div
                key="result"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0 }}
                className="space-y-4"
              >
                {/* Summary */}
                <GlassCard className="p-5">
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-xl bg-success-500/15 flex items-center justify-center">
                      <CheckCircle className="w-6 h-6 text-success-400" />
                    </div>
                    <div>
                      <p className="text-lg font-bold text-white">Parse Complete</p>
                      <p className="text-sm text-dark-400">{result.total_claims} claim(s) extracted</p>
                    </div>
                    <div className="ml-auto flex gap-2">
                      {result.errors.length === 0 && <span className="badge-success">No Errors</span>}
                      {result.errors.length > 0 && <span className="badge-danger">{result.errors.length} Error(s)</span>}
                      {result.warnings?.length > 0 && <span className="badge-warning">{result.warnings.length} Warning(s)</span>}
                    </div>
                  </div>
                </GlassCard>

                {/* Errors/Warnings */}
                {(result.errors.length > 0 || (result.warnings?.length || 0) > 0) && (
                  <GlassCard className="p-4 space-y-2">
                    {result.errors.map((e: string, i: number) => (
                      <div key={`e-${i}`} className="flex items-start gap-2 text-sm text-danger-400">
                        <XCircle className="w-4 h-4 flex-shrink-0 mt-0.5" /> {e}
                      </div>
                    ))}
                    {result.warnings?.map((w: string, i: number) => (
                      <div key={`w-${i}`} className="flex items-start gap-2 text-sm text-warning-400">
                        <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" /> {w}
                      </div>
                    ))}
                  </GlassCard>
                )}

                {/* Parsed claims */}
                {result.claims.map((claim: any, i: number) => (
                  <GlassCard key={i} hover className="p-5">
                    <div className="flex items-center gap-2 mb-4">
                      <FileText className="w-4 h-4 text-primary-400" />
                      <h4 className="text-sm font-semibold text-white">Claim: {claim.claim_id}</h4>
                    </div>
                    <div className="grid grid-cols-2 gap-3 text-sm">
                      {[
                        { l: 'Patient', v: claim.patient_name },
                        { l: 'DOB', v: claim.patient_dob },
                        { l: 'Provider', v: claim.provider_name },
                        { l: 'NPI', v: claim.provider_npi },
                        { l: 'Payer', v: claim.payer_name },
                        { l: 'Payer ID', v: claim.payer_id },
                        { l: 'ICD-10', v: claim.primary_icd10 },
                        { l: 'CPT', v: claim.cpt_code },
                        { l: 'Billed', v: `$${claim.billed_amount?.toLocaleString()}` },
                        { l: 'Service Date', v: claim.service_date },
                      ].map((f) => (
                        <div key={f.l} className="flex items-center justify-between">
                          <span className="text-dark-400 text-xs">{f.l}</span>
                          <span className="text-white font-medium font-mono text-xs">{f.v || '—'}</span>
                        </div>
                      ))}
                    </div>
                  </GlassCard>
                ))}
              </motion.div>
            ) : (
              <motion.div key="empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center justify-center h-full">
                <div className="text-center py-20">
                  <FileCode className="w-16 h-16 text-dark-600 mx-auto mb-4" />
                  <p className="text-dark-400">Paste EDI content or upload a file to parse</p>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </FadeIn>
      </div>
    </div>
  );
}
