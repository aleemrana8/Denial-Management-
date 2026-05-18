'use client';

import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Building2, CheckCircle2, Circle, ArrowRight, Upload, Shield, Users, Settings } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { tenantAPI } from '@/lib/api';

interface OnboardingStep {
  id: number;
  title: string;
  description: string;
  icon: any;
  status: 'completed' | 'current' | 'upcoming';
}

export default function OnboardingPage() {
  const [currentStep, setCurrentStep] = useState(1);
  const [formData, setFormData] = useState({
    name: '',
    slug: '',
    admin_email: '',
    plan: 'professional',
    npi: '',
    payer_ids: '',
    baa_accepted: false,
  });

  const steps: OnboardingStep[] = [
    { id: 1, title: 'Organization Details', description: 'Name, NPI, and contact info', icon: Building2, status: currentStep > 1 ? 'completed' : currentStep === 1 ? 'current' : 'upcoming' },
    { id: 2, title: 'HIPAA & BAA', description: 'Sign Business Associate Agreement', icon: Shield, status: currentStep > 2 ? 'completed' : currentStep === 2 ? 'current' : 'upcoming' },
    { id: 3, title: 'Payer Configuration', description: 'Configure enrolled payers', icon: Settings, status: currentStep > 3 ? 'completed' : currentStep === 3 ? 'current' : 'upcoming' },
    { id: 4, title: 'Data Upload', description: 'Import historical claims', icon: Upload, status: currentStep > 4 ? 'completed' : currentStep === 4 ? 'current' : 'upcoming' },
    { id: 5, title: 'Team Setup', description: 'Invite team members', icon: Users, status: currentStep > 5 ? 'completed' : currentStep === 5 ? 'current' : 'upcoming' },
  ];

  const createTenantMutation = useMutation({
    mutationFn: () => tenantAPI.create({
      name: formData.name,
      slug: formData.slug,
      admin_email: formData.admin_email,
      plan: formData.plan,
    }),
    onSuccess: () => setCurrentStep(prev => prev + 1),
  });

  const progress = ((currentStep - 1) / steps.length) * 100;

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-3xl font-bold bg-gradient-to-r from-cyan-400 to-blue-400 bg-clip-text text-transparent">
          Practice Onboarding
        </h1>
        <p className="text-gray-400 mt-1">Set up your organization on the AI Revenue Intelligence Platform</p>
      </div>

      {/* Progress */}
      <Card>
        <CardContent className="p-6">
          <div className="flex items-center justify-between mb-3">
            <span className="text-sm text-gray-400">Onboarding Progress</span>
            <Badge variant={progress === 100 ? 'success' : 'default'}>{Math.round(progress)}% Complete</Badge>
          </div>
          <Progress value={progress} indicatorClassName="bg-gradient-to-r from-cyan-500 to-blue-500" />
          <div className="flex justify-between mt-4">
            {steps.map((step) => (
              <div key={step.id} className="flex flex-col items-center">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                  step.status === 'completed' ? 'bg-emerald-600' :
                  step.status === 'current' ? 'bg-blue-600 ring-2 ring-blue-400/50' :
                  'bg-gray-700'
                }`}>
                  {step.status === 'completed' ? (
                    <CheckCircle2 className="h-4 w-4 text-white" />
                  ) : (
                    <span className="text-xs text-white">{step.id}</span>
                  )}
                </div>
                <span className="text-[10px] text-gray-500 mt-1 text-center max-w-[60px]">{step.title}</span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Step Content */}
      <motion.div key={currentStep} initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
        {currentStep === 1 && (
          <Card>
            <CardHeader>
              <CardTitle>Organization Details</CardTitle>
              <CardDescription>Tell us about your healthcare organization</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="text-sm text-gray-400">Organization Name</label>
                  <input
                    type="text" value={formData.name}
                    onChange={(e) => setFormData(p => ({ ...p, name: e.target.value, slug: e.target.value.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '') }))}
                    className="w-full mt-1 px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-sm text-gray-200 focus:border-blue-500 outline-none"
                    placeholder="Acme Medical Group"
                  />
                </div>
                <div>
                  <label className="text-sm text-gray-400">Admin Email</label>
                  <input
                    type="email" value={formData.admin_email}
                    onChange={(e) => setFormData(p => ({ ...p, admin_email: e.target.value }))}
                    className="w-full mt-1 px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-sm text-gray-200 focus:border-blue-500 outline-none"
                    placeholder="admin@acmemedical.com"
                  />
                </div>
                <div>
                  <label className="text-sm text-gray-400">Primary NPI</label>
                  <input
                    type="text" value={formData.npi}
                    onChange={(e) => setFormData(p => ({ ...p, npi: e.target.value }))}
                    className="w-full mt-1 px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-sm text-gray-200 focus:border-blue-500 outline-none"
                    placeholder="1234567890"
                  />
                </div>
                <div>
                  <label className="text-sm text-gray-400">Plan</label>
                  <select
                    value={formData.plan}
                    onChange={(e) => setFormData(p => ({ ...p, plan: e.target.value }))}
                    className="w-full mt-1 px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-sm text-gray-200 focus:border-blue-500 outline-none"
                  >
                    <option value="starter">Starter — 1,000 claims/mo</option>
                    <option value="professional">Professional — 10,000 claims/mo</option>
                    <option value="enterprise">Enterprise — Unlimited</option>
                  </select>
                </div>
              </div>
              <Button onClick={() => setCurrentStep(2)} disabled={!formData.name || !formData.admin_email}>
                Continue <ArrowRight className="h-4 w-4 ml-2" />
              </Button>
            </CardContent>
          </Card>
        )}

        {currentStep === 2 && (
          <Card>
            <CardHeader>
              <CardTitle>HIPAA & BAA Agreement</CardTitle>
              <CardDescription>Review and accept the Business Associate Agreement</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="p-4 rounded-lg bg-gray-800/50 border border-gray-700 max-h-48 overflow-y-auto">
                <p className="text-sm text-gray-300 leading-relaxed">
                  This Business Associate Agreement (&quot;BAA&quot;) is entered into by and between the healthcare organization
                  (&quot;Covered Entity&quot;) and DenialAI Platform (&quot;Business Associate&quot;). The Business Associate agrees to:
                  (1) not use or disclose PHI other than as permitted by this Agreement; (2) use appropriate safeguards
                  to prevent unauthorized use or disclosure of PHI; (3) report any unauthorized use or disclosure;
                  (4) ensure subcontractors agree to the same restrictions; (5) make PHI available for access requests;
                  (6) maintain audit logs of all PHI access; (7) return or destroy PHI upon termination.
                  All data is encrypted at rest (AES-256) and in transit (TLS 1.3). Access is role-based with full audit trails.
                </p>
              </div>
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox" checked={formData.baa_accepted}
                  onChange={(e) => setFormData(p => ({ ...p, baa_accepted: e.target.checked }))}
                  className="w-4 h-4 rounded border-gray-600 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-300">I accept the Business Associate Agreement on behalf of my organization</span>
              </label>
              <div className="flex gap-2">
                <Button variant="outline" onClick={() => setCurrentStep(1)}>Back</Button>
                <Button onClick={() => setCurrentStep(3)} disabled={!formData.baa_accepted}>
                  Accept & Continue <ArrowRight className="h-4 w-4 ml-2" />
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {currentStep === 3 && (
          <Card>
            <CardHeader>
              <CardTitle>Payer Configuration</CardTitle>
              <CardDescription>Add the payers your organization works with</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-sm text-gray-400">Enrolled Payer IDs (comma-separated)</label>
                <textarea
                  value={formData.payer_ids}
                  onChange={(e) => setFormData(p => ({ ...p, payer_ids: e.target.value }))}
                  rows={4}
                  className="w-full mt-1 px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-sm text-gray-200 focus:border-blue-500 outline-none"
                  placeholder="BCBS, UHC, AETNA, CIGNA, HUMANA, MEDICARE, MEDICAID"
                />
              </div>
              <div className="flex gap-2">
                <Button variant="outline" onClick={() => setCurrentStep(2)}>Back</Button>
                <Button onClick={() => { createTenantMutation.mutate(); }}>
                  Create Organization <ArrowRight className="h-4 w-4 ml-2" />
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {currentStep === 4 && (
          <Card>
            <CardHeader>
              <CardTitle>Historical Data Upload</CardTitle>
              <CardDescription>Upload past claims data to train your AI models</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="border-2 border-dashed border-gray-700 rounded-xl p-8 text-center hover:border-blue-500/50 transition-colors cursor-pointer">
                <Upload className="h-10 w-10 text-gray-500 mx-auto mb-3" />
                <p className="text-sm text-gray-300">Drop EDI 837 files or CSV claim exports here</p>
                <p className="text-xs text-gray-500 mt-1">Supports: .edi, .csv, .xlsx — Up to 50MB per file</p>
              </div>
              <p className="text-xs text-gray-500">
                Minimum 500 claims recommended for initial model training. More data = better predictions.
              </p>
              <div className="flex gap-2">
                <Button variant="outline" onClick={() => setCurrentStep(3)}>Back</Button>
                <Button onClick={() => setCurrentStep(5)}>
                  Skip for Now <ArrowRight className="h-4 w-4 ml-2" />
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {currentStep === 5 && (
          <Card>
            <CardHeader>
              <CardTitle>Invite Team Members</CardTitle>
              <CardDescription>Add your billing team to the platform</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {['Admin', 'Analyst', 'Reviewer'].map((role) => (
                  <div key={role} className="p-4 rounded-lg bg-gray-800/50 border border-gray-700">
                    <h4 className="text-sm font-medium text-gray-200">{role}</h4>
                    <p className="text-xs text-gray-500 mt-1">
                      {role === 'Admin' ? 'Full access to all features' :
                       role === 'Analyst' ? 'View claims, run predictions' :
                       'Review and fix flagged claims'}
                    </p>
                    <input
                      type="email"
                      placeholder={`${role.toLowerCase()}@company.com`}
                      className="w-full mt-2 px-2 py-1.5 rounded bg-gray-900 border border-gray-700 text-xs text-gray-200 focus:border-blue-500 outline-none"
                    />
                  </div>
                ))}
              </div>
              <div className="flex gap-2">
                <Button variant="outline" onClick={() => setCurrentStep(4)}>Back</Button>
                <Button onClick={() => setCurrentStep(6)}>
                  Complete Setup <CheckCircle2 className="h-4 w-4 ml-2" />
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {currentStep >= 6 && (
          <Card>
            <CardContent className="p-12 text-center">
              <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring' }}>
                <CheckCircle2 className="h-16 w-16 text-emerald-400 mx-auto mb-4" />
              </motion.div>
              <h2 className="text-2xl font-bold text-white">Onboarding Complete!</h2>
              <p className="text-gray-400 mt-2">Your organization is set up. AI models will begin training once data is uploaded.</p>
              <Button className="mt-6" onClick={() => window.location.href = '/dashboard'}>
                Go to Dashboard <ArrowRight className="h-4 w-4 ml-2" />
              </Button>
            </CardContent>
          </Card>
        )}
      </motion.div>
    </div>
  );
}
