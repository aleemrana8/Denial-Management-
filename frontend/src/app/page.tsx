'use client';

import { motion } from 'framer-motion';
import Link from 'next/link';
import {
  Shield, Brain, Workflow, TrendingUp, Zap, ArrowRight,
  BarChart3, FileText, AlertTriangle, Activity,
} from 'lucide-react';

const features = [
  { icon: Brain, title: 'AI Denial Prediction', desc: '3-tier hierarchical ML model with 95%+ accuracy using CatBoost & XGBoost', color: 'from-primary-500 to-primary-600' },
  { icon: Workflow, title: 'Smart Workflow', desc: 'End-to-end claim lifecycle visualization with real-time status tracking', color: 'from-accent-500 to-accent-600' },
  { icon: AlertTriangle, title: 'PTL Risk Engine', desc: 'Pre-submission threat detection with 9-factor risk scoring algorithm', color: 'from-warning-500 to-warning-600' },
  { icon: Zap, title: 'GPT-4 Recommendations', desc: 'Intelligent correction suggestions powered by LangChain + GPT-4', color: 'from-success-500 to-success-600' },
  { icon: FileText, title: 'EDI 837 Parser', desc: 'Full segment-level parser for professional & institutional claims', color: 'from-danger-500 to-danger-600' },
  { icon: BarChart3, title: 'Revenue Analytics', desc: 'Real-time dashboards for denial trends, AR aging & revenue recovery', color: 'from-primary-400 to-accent-500' },
];

const stats = [
  { value: '95%+', label: 'Prediction Accuracy' },
  { value: '40%', label: 'Denial Reduction' },
  { value: '<200ms', label: 'Inference Latency' },
  { value: '24/7', label: 'Automated Monitoring' },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-dark-950 relative overflow-hidden">
      {/* Animated background */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary-500/5 rounded-full blur-3xl animate-float" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-accent-500/5 rounded-full blur-3xl animate-float" style={{ animationDelay: '3s' }} />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-gradient-radial from-primary-500/3 to-transparent rounded-full" />
      </div>

      {/* Hero */}
      <header className="relative z-10">
        <nav className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center shadow-lg shadow-primary-500/25">
              <Shield className="w-5 h-5 text-white" />
            </div>
            <span className="font-bold text-xl gradient-text">DenialAI</span>
          </div>
          <div className="flex items-center gap-4">
            <Link href="/login" className="btn-secondary text-sm">Sign In</Link>
            <Link href="/login" className="btn-primary text-sm flex items-center gap-2">
              Get Started <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </nav>

        <div className="max-w-7xl mx-auto px-6 pt-20 pb-32">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8 }}
            className="text-center max-w-4xl mx-auto"
          >
            <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-primary-500/10 border border-primary-500/20 mb-8">
              <Activity className="w-4 h-4 text-primary-400" />
              <span className="text-sm text-primary-300 font-medium">Enterprise AI for Revenue Cycle Management</span>
            </div>
            <h1 className="text-5xl md:text-7xl font-black tracking-tight mb-6">
              <span className="text-white">Predict & Prevent</span>
              <br />
              <span className="gradient-text">Healthcare Denials</span>
            </h1>
            <p className="text-lg md:text-xl text-dark-300 max-w-2xl mx-auto mb-10 leading-relaxed">
              AI-powered platform that predicts claim denials before submission,
              provides actionable corrections, and automates your entire revenue cycle workflow.
            </p>
            <div className="flex items-center justify-center gap-4 flex-wrap">
              <Link href="/login" className="btn-primary text-base px-8 py-3 flex items-center gap-2">
                Launch Platform <ArrowRight className="w-5 h-5" />
              </Link>
              <Link href="/dashboard/workflow" className="btn-secondary text-base px-8 py-3 flex items-center gap-2">
                <Workflow className="w-5 h-5" /> View Workflow
              </Link>
            </div>
          </motion.div>

          {/* Stats bar */}
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.3 }}
            className="mt-20 glass-card p-1 max-w-3xl mx-auto"
          >
            <div className="grid grid-cols-2 md:grid-cols-4">
              {stats.map((s, i) => (
                <div key={i} className={`text-center py-5 ${i < stats.length - 1 ? 'border-r border-dark-700/50' : ''}`}>
                  <p className="text-2xl md:text-3xl font-bold gradient-text">{s.value}</p>
                  <p className="text-xs text-dark-400 mt-1 uppercase tracking-wider">{s.label}</p>
                </div>
              ))}
            </div>
          </motion.div>
        </div>
      </header>

      {/* Features */}
      <section className="relative z-10 max-w-7xl mx-auto px-6 pb-32">
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl md:text-4xl font-bold text-white mb-4">Powerful Capabilities</h2>
          <p className="text-dark-400 max-w-xl mx-auto">End-to-end denial management powered by state-of-the-art machine learning and natural language processing.</p>
        </motion.div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map((f, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1 }}
              className="glass-card-hover p-6 group"
            >
              <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${f.color} flex items-center justify-center mb-4 shadow-lg group-hover:scale-110 transition-transform`}>
                <f.icon className="w-6 h-6 text-white" />
              </div>
              <h3 className="text-lg font-semibold text-white mb-2">{f.title}</h3>
              <p className="text-dark-400 text-sm leading-relaxed">{f.desc}</p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Pipeline visualization preview */}
      <section className="relative z-10 max-w-7xl mx-auto px-6 pb-32">
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          className="glass-card-glow p-8 md:p-12"
        >
          <h2 className="text-2xl md:text-3xl font-bold text-white mb-8 text-center">ML Pipeline Flow</h2>
          <div className="flex flex-wrap items-center justify-center gap-3 md:gap-4">
            {['EDI 837 Input', 'Parse & Clean', 'Feature Engineering', 'Parent Model', 'Child Model', 'Sub-Child', 'PTL Score', 'GPT-4 Rec', 'Dashboard'].map((step, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, scale: 0.8 }}
                whileInView={{ opacity: 1, scale: 1 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.08 }}
                className="flex items-center gap-3"
              >
                <div className="flow-node hover:border-primary-500/50 transition-colors cursor-default">
                  <span className="text-xs text-dark-400 block">Step {i + 1}</span>
                  <span className="font-medium">{step}</span>
                </div>
                {i < 8 && <ArrowRight className="w-4 h-4 text-primary-500/50 hidden md:block" />}
              </motion.div>
            ))}
          </div>
        </motion.div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-dark-800/50 py-8">
        <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-primary-400" />
            <span className="text-sm text-dark-400">DenialAI — HIPAA Compliant AI Platform</span>
          </div>
          <p className="text-xs text-dark-500">&copy; 2026 All rights reserved. Enterprise Healthcare AI.</p>
        </div>
      </footer>
    </div>
  );
}
