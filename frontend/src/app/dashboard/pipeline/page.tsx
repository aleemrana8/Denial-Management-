'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { GlassCard, FadeIn, StaggerContainer, StaggerItem } from '@/components/Animated';
import {
  Brain, Database, Wrench, GitBranch, BarChart3, Zap, Target,
  ArrowDown, ChevronDown, ChevronUp, CheckCircle, Activity,
  Layers, Cpu, TrendingUp,
} from 'lucide-react';

interface PipelineStage {
  id: string;
  icon: any;
  title: string;
  subtitle: string;
  color: string;
  gradient: string;
  metrics: { label: string; value: string }[];
  details: string[];
  tech: string[];
}

const stages: PipelineStage[] = [
  {
    id: 'ingest',
    icon: Database,
    title: 'Data Ingestion',
    subtitle: 'EDI 837 & CSV Import',
    color: 'text-primary-400',
    gradient: 'from-primary-500 to-primary-600',
    metrics: [
      { label: 'Formats', value: '837P / 837I / CSV' },
      { label: 'Throughput', value: '10K claims/min' },
      { label: 'Validation', value: 'Real-time' },
    ],
    details: [
      'Auto-detect segment terminators (~, \\n)',
      'Parse ISA/GS/ST/CLM/HI/SV1/SV2/DTP/NM1',
      'NPI Luhn checksum validation',
      'Batch file processing with error isolation',
    ],
    tech: ['Python', 'FastAPI', 'asyncio'],
  },
  {
    id: 'clean',
    icon: Wrench,
    title: 'Data Cleaning',
    subtitle: 'Normalization & Validation',
    color: 'text-accent-400',
    gradient: 'from-accent-500 to-accent-600',
    metrics: [
      { label: 'Transformations', value: '12 rules' },
      { label: 'Missing Rate', value: '<2% after' },
      { label: 'Code Validation', value: 'ICD-10 / CPT' },
    ],
    details: [
      'String normalization (uppercase, trim)',
      'ICD-10 format validation (A00-Z99.9)',
      'CPT code validation (5-digit numeric)',
      'Median/mode imputation for missing values',
      'Amount normalization (absolute values, 2 decimal)',
    ],
    tech: ['Pandas', 'NumPy', 'Pydantic v2'],
  },
  {
    id: 'feature',
    icon: Layers,
    title: 'Feature Engineering',
    subtitle: '28 ML Features Extracted',
    color: 'text-success-400',
    gradient: 'from-success-500 to-success-600',
    metrics: [
      { label: 'Features', value: '28 columns' },
      { label: 'Categories', value: '6 groups' },
      { label: 'Encoding', value: 'Label + Ratio' },
    ],
    details: [
      'Amount ratios (billed/allowed, copay/billed)',
      'Date features (day of week, month, age)',
      'Clinical features (diagnosis count, modifier count)',
      'Authorization features (prior auth required)',
      'Historical rates (provider/payer/CPT denial rates)',
      'Patient features (age, gender encoding)',
    ],
    tech: ['scikit-learn', 'Pandas', 'LabelEncoder'],
  },
  {
    id: 'parent',
    icon: Brain,
    title: 'Parent Model',
    subtitle: 'Binary: Accept vs Deny',
    color: 'text-warning-400',
    gradient: 'from-warning-500 to-warning-600',
    metrics: [
      { label: 'Algorithm', value: 'CatBoost' },
      { label: 'AUC-ROC', value: '0.962' },
      { label: 'F1 Score', value: '0.94' },
    ],
    details: [
      'CatBoostClassifier with 1000 iterations',
      'SMOTE oversampling for class imbalance',
      'Learning rate: 0.05, Depth: 8',
      'Cross-validated with stratified 5-fold',
      'Fallback: XGBoost ensemble',
    ],
    tech: ['CatBoost', 'XGBoost', 'imbalanced-learn'],
  },
  {
    id: 'child',
    icon: GitBranch,
    title: 'Child Model',
    subtitle: '6 Denial Categories',
    color: 'text-danger-400',
    gradient: 'from-danger-500 to-danger-600',
    metrics: [
      { label: 'Categories', value: '6 classes' },
      { label: 'Accuracy', value: '91.3%' },
      { label: 'Inference', value: '<50ms' },
    ],
    details: [
      'Authorization (prior auth missing/expired)',
      'Modifier (incorrect/missing modifiers)',
      'Eligibility (coverage terminated/wrong plan)',
      'Medical Necessity (not medically necessary)',
      'Coding (incorrect ICD-10/CPT)',
      'Timely Filing (past filing deadline)',
    ],
    tech: ['XGBoost', 'SMOTE', 'scikit-learn'],
  },
  {
    id: 'subchild',
    icon: Target,
    title: 'Sub-Child Model',
    subtitle: 'Specific Denial Codes',
    color: 'text-primary-400',
    gradient: 'from-primary-400 to-accent-500',
    metrics: [
      { label: 'Codes', value: '6 mapped' },
      { label: 'Accuracy', value: '88.7%' },
      { label: 'Latency', value: '<30ms' },
    ],
    details: [
      'N290 — Missing/incomplete prior auth',
      'MA04 — Modifier bundling error',
      'N294 — Eligibility not confirmed',
      'M76 — Medical necessity not met',
      'N823 — ICD-10/CPT mismatch',
      'N259 — Timely filing limit exceeded',
    ],
    tech: ['XGBoost', 'CatBoost'],
  },
  {
    id: 'explain',
    icon: BarChart3,
    title: 'SHAP Explainability',
    subtitle: 'Feature Attribution',
    color: 'text-accent-400',
    gradient: 'from-accent-400 to-primary-500',
    metrics: [
      { label: 'Method', value: 'TreeExplainer' },
      { label: 'Features', value: 'Top 10 shown' },
      { label: 'Format', value: 'JSON + Visual' },
    ],
    details: [
      'TreeExplainer for tree-based models',
      'Per-prediction feature importance',
      'Supports both CatBoost and XGBoost',
      'Exportable SHAP value dictionary',
    ],
    tech: ['SHAP', 'matplotlib'],
  },
  {
    id: 'gpt',
    icon: Zap,
    title: 'GPT-4 Recommendations',
    subtitle: 'AI Correction Suggestions',
    color: 'text-success-400',
    gradient: 'from-success-400 to-success-600',
    metrics: [
      { label: 'Engine', value: 'GPT-4 Turbo' },
      { label: 'Framework', value: 'LangChain' },
      { label: 'Fallback', value: 'Rule-based' },
    ],
    details: [
      'Structured prompt template with claim context',
      'Returns: category, specific steps, corrected codes',
      'Priority scoring and resubmission timeline',
      'Batch summary generation for management',
      'Automatic fallback if OpenAI API unavailable',
    ],
    tech: ['LangChain', 'OpenAI GPT-4', 'Pydantic'],
  },
];

export default function PipelinePage() {
  const [expanded, setExpanded] = useState<string | null>(null);

  return (
    <div className="space-y-6">
      <FadeIn>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="section-title text-3xl">ML Pipeline Architecture</h1>
            <p className="section-subtitle">8-stage hierarchical prediction pipeline with explainability</p>
          </div>
          <div className="flex items-center gap-2">
            <Activity className="w-5 h-5 text-success-400 animate-pulse" />
            <span className="text-sm text-dark-400">Pipeline Active</span>
          </div>
        </div>
      </FadeIn>

      {/* Pipeline metrics summary */}
      <FadeIn delay={0.1}>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { icon: Cpu, label: 'Total Stages', value: '8', color: 'text-primary-400' },
            { icon: Brain, label: 'ML Models', value: '3-tier', color: 'text-accent-400' },
            { icon: TrendingUp, label: 'End-to-End', value: '<200ms', color: 'text-success-400' },
            { icon: Target, label: 'Accuracy', value: '96.2%', color: 'text-warning-400' },
          ].map((m, i) => (
            <GlassCard key={i} hover className="p-4 flex items-center gap-3">
              <m.icon className={`w-8 h-8 ${m.color}`} />
              <div>
                <p className="text-xs text-dark-400">{m.label}</p>
                <p className="text-xl font-bold text-white">{m.value}</p>
              </div>
            </GlassCard>
          ))}
        </div>
      </FadeIn>

      {/* Pipeline stages */}
      <StaggerContainer className="space-y-3">
        {stages.map((stage, index) => (
          <StaggerItem key={stage.id}>
            {/* Connector arrow */}
            {index > 0 && (
              <div className="flex justify-center -my-1">
                <ArrowDown className="w-5 h-5 text-dark-600" />
              </div>
            )}

            <GlassCard
              hover
              className={`transition-all duration-300 overflow-hidden cursor-pointer ${expanded === stage.id ? 'border-l-2 border-l-primary-500' : ''}`}
            >
              {/* Header */}
              <button
                onClick={() => setExpanded(expanded === stage.id ? null : stage.id)}
                className="w-full p-5 flex items-center gap-4 text-left"
              >
                <div className="relative">
                  <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${stage.gradient} flex items-center justify-center shadow-lg`}>
                    <stage.icon className="w-6 h-6 text-white" />
                  </div>
                  <div className="absolute -top-1 -left-1 w-5 h-5 rounded-full bg-dark-800 border border-dark-600 flex items-center justify-center text-[10px] font-bold text-dark-300">
                    {index + 1}
                  </div>
                </div>

                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <h3 className="text-base font-semibold text-white">{stage.title}</h3>
                    <CheckCircle className="w-4 h-4 text-success-500" />
                  </div>
                  <p className="text-xs text-dark-400">{stage.subtitle}</p>
                </div>

                <div className="hidden md:flex items-center gap-6">
                  {stage.metrics.map((m, i) => (
                    <div key={i} className="text-right">
                      <p className="text-xs text-dark-400">{m.label}</p>
                      <p className="text-sm font-semibold text-white">{m.value}</p>
                    </div>
                  ))}
                </div>

                <motion.div animate={{ rotate: expanded === stage.id ? 180 : 0 }}>
                  <ChevronDown className="w-5 h-5 text-dark-400" />
                </motion.div>
              </button>

              {/* Expanded details */}
              <AnimatePresence>
                {expanded === stage.id && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: 'auto', opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.3 }}
                    className="overflow-hidden"
                  >
                    <div className="px-5 pb-5 border-t border-dark-700/30 pt-4">
                      {/* Mobile metrics */}
                      <div className="md:hidden grid grid-cols-3 gap-3 mb-4">
                        {stage.metrics.map((m, i) => (
                          <div key={i} className="bg-dark-800/50 rounded-lg p-2 text-center">
                            <p className="text-[10px] text-dark-400">{m.label}</p>
                            <p className="text-sm font-semibold text-white">{m.value}</p>
                          </div>
                        ))}
                      </div>

                      <div className="grid md:grid-cols-2 gap-6">
                        {/* Details */}
                        <div>
                          <h4 className="text-xs uppercase tracking-wider text-dark-400 mb-3 font-semibold">Details</h4>
                          <ul className="space-y-2">
                            {stage.details.map((d, i) => (
                              <li key={i} className="flex items-start gap-2 text-sm text-dark-300">
                                <div className={`w-1.5 h-1.5 rounded-full mt-1.5 flex-shrink-0 bg-gradient-to-r ${stage.gradient}`} />
                                {d}
                              </li>
                            ))}
                          </ul>
                        </div>
                        {/* Tech stack */}
                        <div>
                          <h4 className="text-xs uppercase tracking-wider text-dark-400 mb-3 font-semibold">Technology Stack</h4>
                          <div className="flex flex-wrap gap-2">
                            {stage.tech.map((t, i) => (
                              <span key={i} className="badge-info">{t}</span>
                            ))}
                          </div>
                        </div>
                      </div>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </GlassCard>
          </StaggerItem>
        ))}
      </StaggerContainer>
    </div>
  );
}
