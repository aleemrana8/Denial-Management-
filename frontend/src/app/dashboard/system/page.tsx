'use client';

import { useQuery, useMutation } from '@tanstack/react-query';
import { systemAPI } from '@/lib/api';
import { GlassCard, FadeIn, StaggerContainer, StaggerItem } from '@/components/Animated';
import {
  Activity, Server, Database, Brain, Cpu, HardDrive,
  CheckCircle, XCircle, RefreshCw, Wifi, Clock,
} from 'lucide-react';
import toast from 'react-hot-toast';

const demoHealth = {
  status: 'healthy',
  version: '2.0.0',
  uptime: '14d 6h 32m',
  services: {
    database: { status: 'healthy', latency_ms: 12 },
    redis: { status: 'healthy', latency_ms: 3 },
    ml_models: { status: 'loaded', models_count: 3 },
    celery: { status: 'active', workers: 4 },
    openai: { status: 'connected' },
  },
};

export default function SystemPage() {
  const { data: health, refetch, isRefetching } = useQuery({
    queryKey: ['health'],
    queryFn: () => systemAPI.healthDetailed().then(r => r.data),
    placeholderData: demoHealth,
    refetchInterval: 30000,
  });

  const reloadMutation = useMutation({
    mutationFn: () => systemAPI.reloadModels(),
    onSuccess: () => toast.success('Models reloaded!'),
    onError: () => toast.error('Reload failed'),
  });

  const h = health || demoHealth;

  const services = [
    { name: 'API Server', icon: Server, status: h.status, detail: `v${h.version}`, color: 'primary' },
    { name: 'Database (SQL Server)', icon: Database, status: h.services?.database?.status || 'unknown', detail: `${h.services?.database?.latency_ms || 0}ms latency`, color: 'accent' },
    { name: 'Redis Cache', icon: HardDrive, status: h.services?.redis?.status || 'unknown', detail: `${h.services?.redis?.latency_ms || 0}ms latency`, color: 'success' },
    { name: 'ML Models', icon: Brain, status: h.services?.ml_models?.status || 'unknown', detail: `${h.services?.ml_models?.models_count || 0} models loaded`, color: 'warning' },
    { name: 'Celery Workers', icon: Cpu, status: h.services?.celery?.status || 'unknown', detail: `${h.services?.celery?.workers || 0} workers`, color: 'danger' },
    { name: 'OpenAI (GPT-4)', icon: Wifi, status: h.services?.openai?.status || 'unknown', detail: 'LangChain connected', color: 'accent' },
  ];

  return (
    <div className="space-y-6">
      <FadeIn>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="section-title text-3xl">System Health</h1>
            <p className="section-subtitle">Monitor platform services and ML model status</p>
          </div>
          <div className="flex gap-3">
            <button onClick={() => refetch()} className="btn-secondary flex items-center gap-2 text-sm" disabled={isRefetching}>
              <RefreshCw className={`w-4 h-4 ${isRefetching ? 'animate-spin' : ''}`} /> Refresh
            </button>
            <button onClick={() => reloadMutation.mutate()} className="btn-primary flex items-center gap-2 text-sm" disabled={reloadMutation.isPending}>
              <Brain className="w-4 h-4" /> Reload Models
            </button>
          </div>
        </div>
      </FadeIn>

      {/* Overall status */}
      <FadeIn delay={0.1}>
        <GlassCard glow className="p-6 flex items-center gap-6">
          <div className={`w-16 h-16 rounded-2xl flex items-center justify-center ${h.status === 'healthy' ? 'bg-success-500/15' : 'bg-danger-500/15'}`}>
            {h.status === 'healthy' ? <Activity className="w-8 h-8 text-success-400" /> : <XCircle className="w-8 h-8 text-danger-400" />}
          </div>
          <div>
            <p className="text-2xl font-bold text-white capitalize">{h.status === 'healthy' ? 'All Systems Operational' : 'Issues Detected'}</p>
            <div className="flex items-center gap-4 mt-1">
              <span className="text-sm text-dark-400 flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> Uptime: {h.uptime}</span>
              <span className="badge-success">v{h.version}</span>
            </div>
          </div>
        </GlassCard>
      </FadeIn>

      {/* Services grid */}
      <StaggerContainer className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {services.map((svc) => (
          <StaggerItem key={svc.name}>
            <GlassCard hover className="p-5">
              <div className="flex items-center gap-3 mb-3">
                <svc.icon className="w-5 h-5 text-primary-400" />
                <h3 className="text-sm font-semibold text-white">{svc.name}</h3>
                <div className="ml-auto">
                  {['healthy', 'loaded', 'active', 'connected'].includes(svc.status) ? (
                    <CheckCircle className="w-5 h-5 text-success-400" />
                  ) : (
                    <XCircle className="w-5 h-5 text-danger-400" />
                  )}
                </div>
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className={`font-medium capitalize ${['healthy', 'loaded', 'active', 'connected'].includes(svc.status) ? 'text-success-400' : 'text-danger-400'}`}>
                  {svc.status}
                </span>
                <span className="text-dark-400">{svc.detail}</span>
              </div>
            </GlassCard>
          </StaggerItem>
        ))}
      </StaggerContainer>

      {/* Architecture diagram */}
      <FadeIn delay={0.3}>
        <GlassCard className="p-6">
          <h3 className="text-lg font-semibold text-white mb-6">Platform Architecture</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              { title: 'Frontend', items: ['Next.js 14', 'React 18', 'Tailwind CSS', 'React Flow', 'Framer Motion', 'Recharts'] },
              { title: 'Backend', items: ['FastAPI', 'SQLAlchemy 2.0', 'Celery + Redis', 'LangChain + GPT-4', 'CatBoost / XGBoost', 'SHAP Explainability'] },
              { title: 'Infrastructure', items: ['Docker Compose', 'Kubernetes (HPA)', 'SQL Server 2022', 'Prometheus + Grafana', 'GitHub Actions CI/CD', 'HIPAA Compliant'] },
            ].map((col) => (
              <div key={col.title}>
                <h4 className="text-sm font-semibold text-primary-400 uppercase tracking-wider mb-3">{col.title}</h4>
                <ul className="space-y-2">
                  {col.items.map((item) => (
                    <li key={item} className="flex items-center gap-2 text-sm text-dark-300">
                      <div className="w-1.5 h-1.5 rounded-full bg-primary-500" />
                      {item}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </GlassCard>
      </FadeIn>
    </div>
  );
}
