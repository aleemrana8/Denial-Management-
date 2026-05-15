'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { FlaskConical, RefreshCcw, CheckCircle, XCircle, Clock, HardDrive, TrendingUp, BarChart3 } from 'lucide-react';
import { FadeIn, GlassCard } from '@/components/Animated';
import KPICard from '@/components/KPICard';

const models = [
  { name: 'parent_catboost', filename: 'parent_catboost.cbm', description: 'Binary denial/accepted', exists: true, size_bytes: 4200000, metrics: { f1: 0.924, auc_roc: 0.961, accuracy: 0.918 } },
  { name: 'parent_xgboost', filename: 'parent_xgboost.joblib', description: 'Binary denial/accepted', exists: true, size_bytes: 3800000, metrics: { f1: 0.912, auc_roc: 0.953, accuracy: 0.907 } },
  { name: 'parent_lightgbm', filename: 'parent_lightgbm.joblib', description: 'Binary denial/accepted', exists: true, size_bytes: 2100000, metrics: { f1: 0.908, auc_roc: 0.948, accuracy: 0.901 } },
  { name: 'child_catboost', filename: 'child_catboost.cbm', description: 'Denial category (8-class)', exists: true, size_bytes: 5600000, metrics: { f1: 0.876, accuracy: 0.872 } },
  { name: 'child_xgboost', filename: 'child_xgboost.joblib', description: 'Denial category (8-class)', exists: true, size_bytes: 4900000, metrics: { f1: 0.861, accuracy: 0.858 } },
  { name: 'child_lightgbm', filename: 'child_lightgbm.joblib', description: 'Denial category (8-class)', exists: true, size_bytes: 2800000, metrics: { f1: 0.854, accuracy: 0.851 } },
  { name: 'subchild_catboost', filename: 'subchild_catboost.cbm', description: 'Denial code (16-class)', exists: true, size_bytes: 6200000, metrics: { f1: 0.812, accuracy: 0.808 } },
  { name: 'subchild_xgboost', filename: 'subchild_xgboost.joblib', description: 'Denial code (16-class)', exists: true, size_bytes: 5500000, metrics: { f1: 0.798, accuracy: 0.794 } },
  { name: 'ptl_lightgbm', filename: 'ptl_lightgbm.joblib', description: 'PTL type classifier', exists: false, size_bytes: 0, metrics: null },
];

const experiments = [
  { id: 'exp_a1b2c3', name: 'Parent Ensemble v2.1', model_type: 'parent', metrics: { f1: 0.924, auc_roc: 0.961 }, timestamp: '2024-01-15 14:32' },
  { id: 'exp_d4e5f6', name: 'Child Category v1.8', model_type: 'child', metrics: { f1: 0.876 }, timestamp: '2024-01-14 09:15' },
  { id: 'exp_g7h8i9', name: 'Parent Ensemble v2.0', model_type: 'parent', metrics: { f1: 0.918, auc_roc: 0.955 }, timestamp: '2024-01-12 16:48' },
  { id: 'exp_j0k1l2', name: 'SubChild Codes v1.2', model_type: 'subchild', metrics: { f1: 0.812 }, timestamp: '2024-01-10 11:20' },
];

const driftStatus = {
  has_reference: true,
  drift_detected: false,
  drifted_count: 2,
  total_features: 38,
  drift_ratio: 0.053,
  last_checked: '2024-01-15 18:00',
};

export default function ModelLabPage() {
  const [activeTab, setActiveTab] = useState<'models' | 'experiments' | 'drift'>('models');

  return (
    <div className="space-y-6">
      <FadeIn>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">Model Lab</h1>
            <p className="text-dark-400 mt-1">ML model management, experiments, and drift monitoring</p>
          </div>
          <button className="btn-primary flex items-center gap-2">
            <RefreshCcw className="w-4 h-4" /> Reload Models
          </button>
        </div>
      </FadeIn>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <KPICard title="Total Models" value={models.filter(m => m.exists).length} icon={FlaskConical} color="primary" />
        <KPICard title="Best Parent F1" value="0.924" icon={TrendingUp} color="success" />
        <KPICard title="Experiments" value={experiments.length} icon={BarChart3} color="accent" />
        <KPICard title="Drift Status" value={driftStatus.drift_detected ? 'Detected' : 'Stable'} icon={HardDrive} color={driftStatus.drift_detected ? 'danger' : 'success'} />
      </div>

      <div className="flex gap-2 border-b border-dark-700/50 pb-0">
        {(['models', 'experiments', 'drift'] as const).map(tab => (
          <button key={tab} onClick={() => setActiveTab(tab)} className={`px-4 py-2.5 text-sm font-medium border-b-2 transition-all ${activeTab === tab ? 'border-primary-500 text-white' : 'border-transparent text-dark-400 hover:text-white'}`}>
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {activeTab === 'models' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {models.map((m, i) => (
            <motion.div key={m.name} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}>
              <GlassCard>
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <h3 className="text-white font-semibold text-sm">{m.name}</h3>
                    <p className="text-xs text-dark-400">{m.description}</p>
                  </div>
                  {m.exists ? <CheckCircle className="w-5 h-5 text-success-400" /> : <XCircle className="w-5 h-5 text-dark-500" />}
                </div>
                {m.metrics && (
                  <div className="space-y-2 mb-3">
                    {Object.entries(m.metrics).map(([k, v]) => (
                      <div key={k} className="flex items-center justify-between">
                        <span className="text-xs text-dark-400 uppercase">{k}</span>
                        <div className="flex items-center gap-2">
                          <div className="w-20 bg-dark-700 rounded-full h-1.5">
                            <div className="bg-primary-500 h-1.5 rounded-full" style={{ width: `${v * 100}%` }} />
                          </div>
                          <span className="text-xs text-white font-mono w-12 text-right">{(v * 100).toFixed(1)}%</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
                <div className="text-xs text-dark-500">
                  {m.exists ? `${(m.size_bytes / 1000000).toFixed(1)} MB` : 'Not trained'}
                </div>
              </GlassCard>
            </motion.div>
          ))}
        </div>
      )}

      {activeTab === 'experiments' && (
        <GlassCard>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-dark-700/50">
                  <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Experiment</th>
                  <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Model</th>
                  <th className="text-right py-3 px-4 text-xs font-medium text-dark-400 uppercase">F1</th>
                  <th className="text-right py-3 px-4 text-xs font-medium text-dark-400 uppercase">AUC-ROC</th>
                  <th className="text-left py-3 px-4 text-xs font-medium text-dark-400 uppercase">Date</th>
                </tr>
              </thead>
              <tbody>
                {experiments.map((e, i) => (
                  <motion.tr key={e.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.1 }} className="border-b border-dark-800/50 hover:bg-dark-800/30">
                    <td className="py-3 px-4"><div><p className="text-sm text-white">{e.name}</p><p className="text-xs text-dark-500 font-mono">{e.id}</p></div></td>
                    <td className="py-3 px-4 text-sm text-dark-300">{e.model_type}</td>
                    <td className="py-3 px-4 text-sm text-right font-mono text-success-400">{(e.metrics.f1 * 100).toFixed(1)}%</td>
                    <td className="py-3 px-4 text-sm text-right font-mono text-primary-400">{e.metrics.auc_roc ? `${(e.metrics.auc_roc * 100).toFixed(1)}%` : '—'}</td>
                    <td className="py-3 px-4 text-sm text-dark-400">{e.timestamp}</td>
                  </motion.tr>
                ))}
              </tbody>
            </table>
          </div>
        </GlassCard>
      )}

      {activeTab === 'drift' && (
        <GlassCard>
          <div className="space-y-6">
            <div className={`flex items-center gap-3 p-4 rounded-xl border ${driftStatus.drift_detected ? 'bg-danger-500/10 border-danger-500/20' : 'bg-success-500/10 border-success-500/20'}`}>
              {driftStatus.drift_detected ? <XCircle className="w-6 h-6 text-danger-400" /> : <CheckCircle className="w-6 h-6 text-success-400" />}
              <div>
                <p className={`font-semibold ${driftStatus.drift_detected ? 'text-danger-400' : 'text-success-400'}`}>
                  {driftStatus.drift_detected ? 'Drift Detected — Retraining Recommended' : 'No Significant Drift Detected'}
                </p>
                <p className="text-sm text-dark-400">
                  {driftStatus.drifted_count}/{driftStatus.total_features} features shifted · Drift ratio: {(driftStatus.drift_ratio * 100).toFixed(1)}%
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-dark-800/30">
                <p className="text-xs text-dark-400 uppercase mb-1">Reference Data</p>
                <p className="text-lg font-semibold text-white">{driftStatus.has_reference ? 'Available' : 'Not Set'}</p>
              </div>
              <div className="p-4 rounded-xl bg-dark-800/30">
                <p className="text-xs text-dark-400 uppercase mb-1">Last Checked</p>
                <p className="text-lg font-semibold text-white">{driftStatus.last_checked}</p>
              </div>
            </div>
          </div>
        </GlassCard>
      )}
    </div>
  );
}
