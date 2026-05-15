'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Building2, Plus, Search, CheckCircle, Clock, AlertCircle } from 'lucide-react';
import { FadeIn, GlassCard } from '@/components/Animated';

const demoPractices = [
  { id: 1, name: 'Downtown Medical Group', npi: '1234567890', specialty: 'Internal Medicine', onboarding_status: 'active', edi_setup: true, contact_email: 'admin@downtown.med', created_at: '2023-08-15' },
  { id: 2, name: 'Sunrise Cardiology', npi: '2345678901', specialty: 'Cardiology', onboarding_status: 'active', edi_setup: true, contact_email: 'billing@sunrise.card', created_at: '2023-09-20' },
  { id: 3, name: 'Valley Orthopedics', npi: '3456789012', specialty: 'Orthopedics', onboarding_status: 'pending', edi_setup: false, contact_email: 'admin@valley.ortho', created_at: '2024-01-05' },
  { id: 4, name: 'Lakeside Pediatrics', npi: '4567890123', specialty: 'Pediatrics', onboarding_status: 'active', edi_setup: true, contact_email: 'front@lakeside.ped', created_at: '2023-11-10' },
  { id: 5, name: 'Metro Surgery Center', npi: '5678901234', specialty: 'General Surgery', onboarding_status: 'onboarding', edi_setup: false, contact_email: 'ops@metro.surg', created_at: '2024-01-12' },
];

const statusConfig: Record<string, { color: string; icon: typeof CheckCircle; label: string }> = {
  active: { color: 'text-success-400', icon: CheckCircle, label: 'Active' },
  pending: { color: 'text-warning-400', icon: Clock, label: 'Pending' },
  onboarding: { color: 'text-primary-400', icon: AlertCircle, label: 'Onboarding' },
};

export default function PracticesPage() {
  const [search, setSearch] = useState('');

  const filtered = demoPractices.filter(p =>
    p.name.toLowerCase().includes(search.toLowerCase()) ||
    p.npi.includes(search)
  );

  return (
    <div className="space-y-6">
      <FadeIn>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">Practice Management</h1>
            <p className="text-dark-400 mt-1">Onboard and manage healthcare practices</p>
          </div>
          <button className="btn-primary flex items-center gap-2">
            <Plus className="w-4 h-4" /> Add Practice
          </button>
        </div>
      </FadeIn>

      <GlassCard>
        <div className="flex items-center justify-between mb-4">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" />
            <input type="text" placeholder="Search practices..." value={search} onChange={e => setSearch(e.target.value)} className="input-field pl-10 w-64" />
          </div>
          <div className="flex items-center gap-4 text-sm text-dark-400">
            <span>Active: {demoPractices.filter(p => p.onboarding_status === 'active').length}</span>
            <span>Pending: {demoPractices.filter(p => p.onboarding_status !== 'active').length}</span>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((p, i) => {
            const status = statusConfig[p.onboarding_status] || statusConfig.pending;
            const Icon = status.icon;
            return (
              <motion.div key={p.id} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }} className="glass-card-hover p-4 cursor-pointer">
                <div className="flex items-start justify-between mb-3">
                  <div className="w-10 h-10 rounded-xl bg-accent-500/10 flex items-center justify-center">
                    <Building2 className="w-5 h-5 text-accent-400" />
                  </div>
                  <div className={`flex items-center gap-1.5 text-xs ${status.color}`}>
                    <Icon className="w-3.5 h-3.5" />
                    {status.label}
                  </div>
                </div>
                <h3 className="text-white font-semibold">{p.name}</h3>
                <p className="text-xs text-dark-400 mt-1">{p.specialty}</p>
                <div className="mt-3 pt-3 border-t border-dark-700/50 space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="text-dark-400">NPI</span>
                    <span className="text-dark-300 font-mono">{p.npi}</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-dark-400">EDI Setup</span>
                    <span className={p.edi_setup ? 'text-success-400' : 'text-warning-400'}>{p.edi_setup ? 'Complete' : 'Pending'}</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-dark-400">Contact</span>
                    <span className="text-dark-300 truncate max-w-[150px]">{p.contact_email}</span>
                  </div>
                </div>
              </motion.div>
            );
          })}
        </div>
      </GlassCard>
    </div>
  );
}
