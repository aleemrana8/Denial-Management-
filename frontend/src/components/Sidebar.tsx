'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useAuthStore } from '@/lib/store';
import {
  LayoutDashboard, FileText, Brain, TrendingUp, AlertTriangle,
  FileCode, Workflow, Activity, Settings, LogOut, ChevronLeft,
  ChevronRight, Shield, Zap, Ban, Building2, Bell, BarChart3,
  CheckSquare, FlaskConical, DollarSign, Bot, Radar, Sparkles, Radio, UserPlus,
} from 'lucide-react';
import clsx from 'clsx';

const navItems = [
  { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, color: 'text-primary-400' },
  { href: '/dashboard/claims', label: 'Claims', icon: FileText, color: 'text-accent-400' },
  { href: '/dashboard/predictions', label: 'AI Predictions', icon: Brain, color: 'text-success-400' },
  { href: '/dashboard/denials', label: 'Denials', icon: Ban, color: 'text-danger-400' },
  { href: '/dashboard/workflow', label: 'Workflow', icon: Workflow, color: 'text-warning-400' },
  { href: '/dashboard/ar-aging', label: 'AR Aging', icon: TrendingUp, color: 'text-primary-400' },
  { href: '/dashboard/ptl-queue', label: 'PTL Queue', icon: AlertTriangle, color: 'text-danger-400' },
  { href: '/dashboard/validation', label: 'Validation', icon: CheckSquare, color: 'text-success-400' },
  { href: '/dashboard/edi-parser', label: 'EDI Parser', icon: FileCode, color: 'text-accent-400' },
  { href: '/dashboard/payer-intelligence', label: 'Payer Intel', icon: Radar, color: 'text-purple-400' },
  { href: '/dashboard/revenue', label: 'Revenue Forecast', icon: DollarSign, color: 'text-emerald-400' },
  { href: '/dashboard/ai-monitoring', label: 'AI Monitor', icon: Bot, color: 'text-pink-400' },
  { href: '/dashboard/copilot', label: 'AI Copilot', icon: Sparkles, color: 'text-violet-400' },
  { href: '/dashboard/realtime', label: 'Real-Time', icon: Radio, color: 'text-cyan-400' },
  { href: '/dashboard/onboarding', label: 'Onboarding', icon: UserPlus, color: 'text-teal-400' },
  { href: '/dashboard/reports', label: 'Reports', icon: BarChart3, color: 'text-primary-400' },
  { href: '/dashboard/practices', label: 'Practices', icon: Building2, color: 'text-accent-400' },
  { href: '/dashboard/pipeline', label: 'ML Pipeline', icon: Activity, color: 'text-success-400' },
  { href: '/dashboard/models', label: 'Model Lab', icon: FlaskConical, color: 'text-warning-400' },
  { href: '/dashboard/system', label: 'System', icon: Settings, color: 'text-dark-400' },
];

export default function Sidebar() {
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname();
  const { user, logout } = useAuthStore();

  return (
    <motion.aside
      animate={{ width: collapsed ? 72 : 260 }}
      transition={{ duration: 0.3, ease: 'easeInOut' }}
      className="h-screen sticky top-0 flex flex-col bg-dark-900/80 backdrop-blur-xl border-r border-dark-700/50 z-50"
    >
      {/* Logo */}
      <div className="p-4 flex items-center gap-3 border-b border-dark-700/50">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center flex-shrink-0 shadow-lg shadow-primary-500/25">
          <Shield className="w-5 h-5 text-white" />
        </div>
        <AnimatePresence>
          {!collapsed && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
              <h1 className="font-bold text-lg gradient-text">DenialAI</h1>
              <p className="text-[10px] text-dark-400 uppercase tracking-widest">RCM Platform</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-4 px-2 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const active = pathname === item.href || (item.href !== '/dashboard' && pathname?.startsWith(item.href));
          return (
            <Link
              key={item.href}
              href={item.href}
              className={clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-200 group relative',
                active
                  ? 'bg-primary-500/10 text-white border border-primary-500/20'
                  : 'text-dark-400 hover:text-white hover:bg-dark-800/50'
              )}
            >
              {active && (
                <motion.div
                  layoutId="nav-indicator"
                  className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-primary-500 rounded-full"
                />
              )}
              <item.icon className={clsx('w-5 h-5 flex-shrink-0', active ? item.color : '')} />
              <AnimatePresence>
                {!collapsed && (
                  <motion.span
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="text-sm font-medium whitespace-nowrap"
                  >
                    {item.label}
                  </motion.span>
                )}
              </AnimatePresence>
            </Link>
          );
        })}
      </nav>

      {/* User section */}
      <div className="p-3 border-t border-dark-700/50">
        <AnimatePresence>
          {!collapsed && user && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="mb-2 px-2">
              <p className="text-sm font-medium text-white truncate">{user.full_name}</p>
              <div className="flex items-center gap-1.5 mt-0.5">
                <Zap className="w-3 h-3 text-accent-400" />
                <span className="text-xs text-dark-400 capitalize">{user.role}</span>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
        <div className="flex items-center gap-2">
          <button
            onClick={logout}
            className="flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-dark-400 hover:text-danger-400 hover:bg-danger-500/10 transition-all duration-200"
          >
            <LogOut className="w-4 h-4" />
            {!collapsed && <span className="text-sm">Logout</span>}
          </button>
          <button
            onClick={() => setCollapsed(!collapsed)}
            className="p-2 rounded-xl text-dark-400 hover:text-white hover:bg-dark-800/50 transition-all"
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>
      </div>
    </motion.aside>
  );
}
