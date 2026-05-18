'use client';

import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Brain, Cpu, Zap, Activity, Bot, Wrench, CheckCircle2, XCircle, Clock } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { autoFixAPI } from '@/lib/api';

export default function AIMonitoringPage() {
  const [testClaim, setTestClaim] = useState({
    claim_id: 'TEST-001',
    cpt_code: '99213',
    primary_icd10: 'M54.5',
    provider_npi: '1234567890',
    payer_id: 'BCBS',
    billed_amount: 250,
    place_of_service: '11',
    modifier_1: '',
    authorization_number: '',
    subscriber_id: 'SUB123456',
  });

  const { data: agentStats } = useQuery({
    queryKey: ['agent-stats'],
    queryFn: () => autoFixAPI.agentStats().then(r => r.data),
  });

  const { data: fixStats } = useQuery({
    queryKey: ['fix-stats'],
    queryFn: () => autoFixAPI.stats().then(r => r.data),
  });

  const agentMutation = useMutation({
    mutationFn: (claim: Record<string, unknown>) => autoFixAPI.agentProcess(claim).then(r => r.data),
  });

  const runAgentPipeline = () => {
    agentMutation.mutate(testClaim);
  };

  const result = agentMutation.data;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
            AI Monitoring
          </h1>
          <p className="text-gray-400 mt-1">Multi-agent orchestration, auto-fix engine, and AI pipeline monitoring</p>
        </div>
        <Button onClick={runAgentPipeline} disabled={agentMutation.isPending}>
          <Brain className="h-4 w-4 mr-2" />
          {agentMutation.isPending ? 'Processing...' : 'Run Agent Pipeline'}
        </Button>
      </div>

      {/* AI Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-gray-400">Agent Executions</p>
                  <p className="text-2xl font-bold text-purple-400">{agentStats?.total_executions || 0}</p>
                </div>
                <Bot className="h-8 w-8 text-purple-400" />
              </div>
            </CardContent>
          </Card>
        </motion.div>
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-gray-400">Claims Analyzed</p>
                  <p className="text-2xl font-bold text-blue-400">{fixStats?.total_claims_analyzed || 0}</p>
                </div>
                <Cpu className="h-8 w-8 text-blue-400" />
              </div>
            </CardContent>
          </Card>
        </motion.div>
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-gray-400">Fixes Generated</p>
                  <p className="text-2xl font-bold text-emerald-400">{fixStats?.total_fixes_generated || 0}</p>
                </div>
                <Wrench className="h-8 w-8 text-emerald-400" />
              </div>
            </CardContent>
          </Card>
        </motion.div>
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-gray-400">Auto-Fix Rate</p>
                  <p className="text-2xl font-bold text-amber-400">{fixStats?.auto_fix_rate || 0}%</p>
                </div>
                <Zap className="h-8 w-8 text-amber-400" />
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      <Tabs defaultValue="pipeline" className="space-y-4">
        <TabsList>
          <TabsTrigger value="pipeline">Agent Pipeline</TabsTrigger>
          <TabsTrigger value="results">Last Result</TabsTrigger>
          <TabsTrigger value="agents">Agent Status</TabsTrigger>
        </TabsList>

        <TabsContent value="pipeline">
          <Card>
            <CardHeader>
              <CardTitle>Multi-Agent Execution Pipeline</CardTitle>
              <CardDescription>7-stage AI pipeline for comprehensive claim analysis</CardDescription>
            </CardHeader>
            <CardContent>
              {/* Agent Pipeline Visualization */}
              <div className="flex flex-wrap items-center justify-center gap-2 py-8">
                {['Validator', 'Predictor', 'Coder', 'Payer', 'Fix', 'Copilot', 'Workflow'].map((agent, idx) => {
                  const status = result?.agent_statuses?.[agent.toLowerCase()];
                  const bgColor = status === 'completed' ? 'bg-emerald-900/30 border-emerald-600'
                    : status === 'failed' ? 'bg-red-900/30 border-red-600'
                    : status === 'running' ? 'bg-blue-900/30 border-blue-600'
                    : 'bg-gray-800/50 border-gray-600';

                  return (
                    <div key={agent} className="flex items-center">
                      <motion.div
                        initial={{ scale: 0.9 }}
                        animate={{ scale: 1 }}
                        className={`p-4 rounded-lg border ${bgColor} text-center min-w-[100px]`}
                      >
                        <div className="flex justify-center mb-2">
                          {status === 'completed' ? <CheckCircle2 className="h-5 w-5 text-emerald-400" /> :
                           status === 'failed' ? <XCircle className="h-5 w-5 text-red-400" /> :
                           status === 'running' ? <Activity className="h-5 w-5 text-blue-400 animate-pulse" /> :
                           <Clock className="h-5 w-5 text-gray-500" />}
                        </div>
                        <p className="text-xs font-medium text-gray-200">{agent}</p>
                        <p className="text-[10px] text-gray-500 mt-1">{status || 'pending'}</p>
                      </motion.div>
                      {idx < 6 && <span className="text-gray-600 mx-1">→</span>}
                    </div>
                  );
                })}
              </div>

              {/* Test Claim Input */}
              <div className="mt-6 p-4 rounded-lg bg-gray-800/30 border border-gray-700">
                <h4 className="text-sm font-medium text-gray-300 mb-3">Test Claim Data</h4>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {Object.entries(testClaim).map(([key, value]) => (
                    <div key={key}>
                      <label className="text-xs text-gray-500">{key}</label>
                      <input
                        type="text"
                        value={String(value)}
                        onChange={(e) => setTestClaim(prev => ({ ...prev, [key]: e.target.value }))}
                        className="w-full mt-1 px-2 py-1.5 rounded bg-gray-900 border border-gray-700 text-sm text-gray-200 focus:border-blue-500 outline-none"
                      />
                    </div>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="results">
          {result ? (
            <div className="space-y-4">
              {/* Execution Summary */}
              <Card>
                <CardHeader>
                  <CardTitle>Execution Result</CardTitle>
                  <CardDescription>
                    Processed in {result.execution_time_ms}ms | Claim: {result.claim_id}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    {/* Prediction */}
                    {result.prediction && (
                      <div className="p-4 rounded-lg bg-gray-800/50">
                        <h4 className="text-sm font-medium text-gray-300 mb-2">Prediction</h4>
                        <Badge variant={result.prediction.predicted_outcome === 'deny' ? 'destructive' : 'success'}>
                          {result.prediction.predicted_outcome}
                        </Badge>
                        <p className="text-xs text-gray-400 mt-2">
                          Probability: {((result.prediction.denial_probability || 0) * 100).toFixed(1)}%
                        </p>
                        <p className="text-xs text-gray-400">
                          Category: {result.prediction.denial_category || 'N/A'}
                        </p>
                      </div>
                    )}
                    {/* Workflow Decision */}
                    {result.workflow_decision && (
                      <div className="p-4 rounded-lg bg-gray-800/50">
                        <h4 className="text-sm font-medium text-gray-300 mb-2">Workflow Decision</h4>
                        <Badge variant={
                          result.workflow_decision.priority === 'critical' ? 'destructive' :
                          result.workflow_decision.priority === 'high' ? 'warning' : 'default'
                        }>
                          {result.workflow_decision.action}
                        </Badge>
                        <p className="text-xs text-gray-400 mt-2">{result.workflow_decision.reason}</p>
                      </div>
                    )}
                    {/* Explanation */}
                    {result.explanation && (
                      <div className="p-4 rounded-lg bg-gray-800/50">
                        <h4 className="text-sm font-medium text-gray-300 mb-2">AI Summary</h4>
                        <p className="text-sm text-gray-300">{result.explanation.summary}</p>
                        <Badge variant={
                          result.explanation.urgency === 'critical' ? 'destructive' :
                          result.explanation.urgency === 'high' ? 'warning' : 'success'
                        } className="mt-2">
                          {result.explanation.urgency}
                        </Badge>
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>

              {/* Auto Fixes */}
              {result.auto_fixes?.fixes?.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle>Auto-Fix Suggestions ({result.auto_fixes.total_fixes})</CardTitle>
                    <CardDescription>{result.auto_fixes.recommendation}</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-2">
                      {result.auto_fixes.fixes.map((fix: any, idx: number) => (
                        <div key={idx} className="flex items-start gap-3 p-3 rounded-lg bg-gray-800/30 border border-gray-700/50">
                          <Badge variant={fix.priority === 'critical' ? 'destructive' : fix.priority === 'high' ? 'warning' : 'default'}>
                            {fix.priority}
                          </Badge>
                          <div className="flex-1">
                            <p className="text-sm text-gray-200">{fix.reason}</p>
                            <div className="flex items-center gap-4 mt-1">
                              <span className="text-xs text-gray-500">Field: {fix.field}</span>
                              <span className="text-xs text-gray-500">Type: {fix.fix_type}</span>
                              {fix.auto_applicable && (
                                <Badge variant="success" className="text-[10px]">Auto-applicable</Badge>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Agent Messages */}
              <Card>
                <CardHeader>
                  <CardTitle>Agent Communication Log</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2 max-h-60 overflow-y-auto">
                    {(result.messages || []).map((msg: any, idx: number) => (
                      <div key={idx} className="flex items-start gap-3 p-2 rounded bg-gray-800/20">
                        <Badge variant="secondary" className="text-[10px] min-w-[80px] justify-center">
                          {msg.agent}
                        </Badge>
                        <p className="text-xs text-gray-400">{JSON.stringify(msg.content)}</p>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          ) : (
            <Card>
              <CardContent className="p-12 text-center">
                <Brain className="h-12 w-12 text-gray-500 mx-auto mb-4" />
                <p className="text-gray-400">Run the agent pipeline to see results</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="agents">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[
              { name: 'Validator', icon: CheckCircle2, desc: 'Validates claim data integrity and completeness', color: 'text-emerald-400' },
              { name: 'Predictor', icon: Brain, desc: 'Runs ML prediction (parent → child → sub-child)', color: 'text-blue-400' },
              { name: 'Coder', icon: Cpu, desc: 'Analyzes coding accuracy (ICD-10, CPT, modifiers)', color: 'text-purple-400' },
              { name: 'Payer', icon: Activity, desc: 'Applies payer-specific intelligence and rules', color: 'text-amber-400' },
              { name: 'Fix', icon: Wrench, desc: 'Generates auto-fix suggestions and corrections', color: 'text-pink-400' },
              { name: 'Copilot', icon: Bot, desc: 'Generates human-readable explanations', color: 'text-cyan-400' },
              { name: 'Workflow', icon: Zap, desc: 'Determines optimal next actions', color: 'text-orange-400' },
            ].map((agent) => (
              <Card key={agent.name}>
                <CardContent className="p-6">
                  <div className="flex items-center gap-3 mb-3">
                    <agent.icon className={`h-6 w-6 ${agent.color}`} />
                    <h3 className="font-semibold text-gray-200">{agent.name} Agent</h3>
                  </div>
                  <p className="text-sm text-gray-400">{agent.desc}</p>
                  <div className="mt-3">
                    <Badge variant="success">Active</Badge>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
