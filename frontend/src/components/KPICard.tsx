'use client';

import { motion } from 'framer-motion';
import { LucideIcon } from 'lucide-react';
import clsx from 'clsx';

interface KPICardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  trend?: { value: number; positive: boolean };
  color?: 'primary' | 'accent' | 'success' | 'danger' | 'warning';
  delay?: number;
}

const colorMap = {
  primary: { bg: 'from-primary-500/20 to-primary-600/5', icon: 'text-primary-400', glow: 'shadow-primary-500/10' },
  accent:  { bg: 'from-accent-500/20 to-accent-600/5',   icon: 'text-accent-400',  glow: 'shadow-accent-500/10' },
  success: { bg: 'from-success-500/20 to-success-600/5', icon: 'text-success-400', glow: 'shadow-success-500/10' },
  danger:  { bg: 'from-danger-500/20 to-danger-600/5',   icon: 'text-danger-400',  glow: 'shadow-danger-500/10' },
  warning: { bg: 'from-warning-500/20 to-warning-600/5', icon: 'text-warning-400', glow: 'shadow-warning-500/10' },
};

export default function KPICard({ title, value, subtitle, icon: Icon, trend, color = 'primary', delay = 0 }: KPICardProps) {
  const c = colorMap[color];

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay }}
      className={clsx('kpi-card group', c.glow)}
    >
      <div className={clsx('absolute top-0 right-0 w-32 h-32 bg-gradient-to-bl rounded-full opacity-50 -translate-y-1/2 translate-x-1/2 blur-2xl', c.bg)} />
      <div className="relative">
        <div className="flex items-start justify-between mb-3">
          <div className={clsx('p-2.5 rounded-xl bg-gradient-to-br', c.bg)}>
            <Icon className={clsx('w-5 h-5', c.icon)} />
          </div>
          {trend && (
            <span className={clsx('text-xs font-semibold px-2 py-1 rounded-lg',
              trend.positive ? 'text-success-400 bg-success-500/10' : 'text-danger-400 bg-danger-500/10'
            )}>
              {trend.positive ? '↑' : '↓'} {Math.abs(trend.value)}%
            </span>
          )}
        </div>
        <p className="text-dark-400 text-xs font-medium uppercase tracking-wider mb-1">{title}</p>
        <p className="text-3xl font-bold text-white tracking-tight">{value}</p>
        {subtitle && <p className="text-dark-400 text-xs mt-1">{subtitle}</p>}
      </div>
    </motion.div>
  );
}
