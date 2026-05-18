'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Building2, AlertTriangle, TrendingUp, Shield, BarChart3 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Progress } from '@/components/ui/progress';
import { payerIntelligenceAPI } from '@/lib/api';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

const COLORS = ['#3b82f6', '#ef4444', '#f59e0b', '#10b981', '#8b5cf6', '#ec4899'];

export default function PayerIntelligencePage() {
  const [selectedPayer, setSelectedPayer] = useState<string | null>(null);

  const { data: comparison } = useQuery({
    queryKey: ['payer-comparison'],
    queryFn: () => payerIntelligenceAPI.comparison().then(r => r.data),
  });

  const { data: profile } = useQuery({
    queryKey: ['payer-profile', selectedPayer],
    queryFn: () => selectedPayer ? payerIntelligenceAPI.profile(selectedPayer).then(r => r.data) : null,
    enabled: !!selectedPayer,
  });

  const { data: strategy } = useQuery({
    queryKey: ['payer-strategy', selectedPayer],
    queryFn: () => selectedPayer ? payerIntelligenceAPI.strategy(selectedPayer).then(r => r.data) : null,
    enabled: !!selectedPayer,
  });

  const payers = comparison?.payers || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent">
            Payer Intelligence
          </h1>
          <p className="text-gray-400 mt-1">AI-powered payer behavior analysis and submission strategies</p>
        </div>
        <Badge variant="default" className="px-3 py-1">
          {payers.length} Payers Tracked
        </Badge>
      </div>

      <Tabs defaultValue="overview" className="space-y-4">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="comparison">Comparison</TabsTrigger>
          <TabsTrigger value="profile">Payer Profile</TabsTrigger>
          <TabsTrigger value="strategy">Strategy</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          {/* KPI Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-gray-400">Total Payers</p>
                      <p className="text-2xl font-bold text-white">{payers.length}</p>
                    </div>
                    <Building2 className="h-8 w-8 text-blue-400" />
                  </div>
                </CardContent>
              </Card>
            </motion.div>
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-gray-400">High Risk Payers</p>
                      <p className="text-2xl font-bold text-red-400">
                        {payers.filter((p: any) => p.risk_level === 'high').length}
                      </p>
                    </div>
                    <AlertTriangle className="h-8 w-8 text-red-400" />
                  </div>
                </CardContent>
              </Card>
            </motion.div>
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-gray-400">Avg Resolution Rate</p>
                      <p className="text-2xl font-bold text-emerald-400">
                        {payers.length ? Math.round(payers.reduce((a: number, p: any) => a + p.resolution_rate, 0) / payers.length) : 0}%
                      </p>
                    </div>
                    <TrendingUp className="h-8 w-8 text-emerald-400" />
                  </div>
                </CardContent>
              </Card>
            </motion.div>
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-gray-400">Total Denied</p>
                      <p className="text-2xl font-bold text-amber-400">
                        ${payers.reduce((a: number, p: any) => a + p.total_denied_amount, 0).toLocaleString()}
                      </p>
                    </div>
                    <Shield className="h-8 w-8 text-amber-400" />
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          </div>

          {/* Payer Denial Chart */}
          <Card>
            <CardHeader>
              <CardTitle>Payer Denial Volume</CardTitle>
              <CardDescription>Total denials by payer</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={payers.slice(0, 10)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                    <XAxis dataKey="payer_id" tick={{ fill: '#9ca3af', fontSize: 12 }} />
                    <YAxis tick={{ fill: '#9ca3af' }} />
                    <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }} />
                    <Bar dataKey="total_denials" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="comparison" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Payer Performance Comparison</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-700">
                      <th className="text-left p-3 text-gray-400">Payer ID</th>
                      <th className="text-left p-3 text-gray-400">Total Denials</th>
                      <th className="text-left p-3 text-gray-400">Denied Amount</th>
                      <th className="text-left p-3 text-gray-400">Resolution Rate</th>
                      <th className="text-left p-3 text-gray-400">Risk Level</th>
                      <th className="text-left p-3 text-gray-400">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {payers.map((payer: any, idx: number) => (
                      <tr key={idx} className="border-b border-gray-800 hover:bg-gray-800/50">
                        <td className="p-3 font-mono text-white">{payer.payer_id}</td>
                        <td className="p-3 text-gray-300">{payer.total_denials}</td>
                        <td className="p-3 text-gray-300">${payer.total_denied_amount.toLocaleString()}</td>
                        <td className="p-3">
                          <div className="flex items-center gap-2">
                            <Progress value={payer.resolution_rate} className="w-20" />
                            <span className="text-gray-300 text-xs">{payer.resolution_rate}%</span>
                          </div>
                        </td>
                        <td className="p-3">
                          <Badge variant={payer.risk_level === 'high' ? 'destructive' : payer.risk_level === 'medium' ? 'warning' : 'success'}>
                            {payer.risk_level}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <Button size="sm" variant="ghost" onClick={() => setSelectedPayer(payer.payer_id)}>
                            View Profile
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="profile" className="space-y-4">
          {!selectedPayer ? (
            <Card>
              <CardContent className="p-12 text-center">
                <Building2 className="h-12 w-12 text-gray-500 mx-auto mb-4" />
                <p className="text-gray-400">Select a payer from the Comparison tab to view their profile</p>
              </CardContent>
            </Card>
          ) : profile ? (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <Card>
                <CardHeader>
                  <CardTitle>Payer: {profile.payer_id}</CardTitle>
                  <CardDescription>Intelligence profile</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <p className="text-sm text-gray-400">Denial Rate</p>
                      <p className="text-xl font-bold text-red-400">{profile.denial_rate}%</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-400">Risk Score</p>
                      <p className="text-xl font-bold text-amber-400">{(profile.risk_score * 100).toFixed(0)}%</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-400">Appeal Success</p>
                      <p className="text-xl font-bold text-emerald-400">{profile.appeal_success_rate}%</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-400">Auth Strictness</p>
                      <Badge variant={profile.authorization_strictness === 'high' ? 'destructive' : 'warning'}>
                        {profile.authorization_strictness}
                      </Badge>
                    </div>
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle>Top Denial Codes</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={profile.top_denial_codes?.slice(0, 6) || []}
                          dataKey="count"
                          nameKey="code"
                          cx="50%"
                          cy="50%"
                          outerRadius={80}
                          label={({ code }) => code}
                        >
                          {(profile.top_denial_codes || []).slice(0, 6).map((_: any, idx: number) => (
                            <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151' }} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </CardContent>
              </Card>
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle>Inferred Payer Rules</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {(profile.rules || []).map((rule: any, idx: number) => (
                      <div key={idx} className="p-3 rounded-lg bg-gray-800/50 border border-gray-700">
                        <div className="flex items-center justify-between mb-1">
                          <Badge variant={rule.severity === 'high' ? 'destructive' : 'warning'}>{rule.severity}</Badge>
                          <span className="text-xs text-gray-500">{rule.code}</span>
                        </div>
                        <p className="text-sm text-gray-300">{rule.description}</p>
                        <p className="text-xs text-gray-500 mt-1">{rule.recommendation}</p>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          ) : null}
        </TabsContent>

        <TabsContent value="strategy" className="space-y-4">
          {!selectedPayer ? (
            <Card>
              <CardContent className="p-12 text-center">
                <Shield className="h-12 w-12 text-gray-500 mx-auto mb-4" />
                <p className="text-gray-400">Select a payer to view submission strategy</p>
              </CardContent>
            </Card>
          ) : strategy ? (
            <div className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Submission Strategy: {strategy.payer_id}</CardTitle>
                  <CardDescription>Optimal submission approach based on payer intelligence</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 rounded-lg bg-gray-800/50">
                      <p className="text-sm text-gray-400">Risk Score</p>
                      <p className="text-2xl font-bold text-amber-400">{(strategy.risk_score * 100).toFixed(0)}%</p>
                    </div>
                    <div className="p-4 rounded-lg bg-gray-800/50">
                      <p className="text-sm text-gray-400">Denial Rate</p>
                      <p className="text-2xl font-bold text-red-400">{strategy.denial_rate}%</p>
                    </div>
                  </div>
                  <div>
                    <h4 className="text-sm font-medium text-gray-300 mb-2">Recommendations</h4>
                    {(strategy.recommendations || []).map((rec: any, idx: number) => (
                      <div key={idx} className="flex items-start gap-3 p-3 mb-2 rounded bg-gray-800/30">
                        <Badge variant={rec.priority === 'critical' ? 'destructive' : rec.priority === 'high' ? 'warning' : 'default'}>
                          {rec.priority}
                        </Badge>
                        <div>
                          <p className="text-sm text-gray-200">{rec.action}</p>
                          <p className="text-xs text-gray-500">{rec.reason}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                  {strategy.timing_advice && (
                    <div className="p-4 rounded-lg bg-blue-900/20 border border-blue-800/50">
                      <p className="text-sm font-medium text-blue-300">Filing Deadline</p>
                      <p className="text-xs text-gray-400">
                        Max {strategy.timing_advice.max_days} days — Submit by {new Date(strategy.timing_advice.recommended_submit_by).toLocaleDateString()}
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          ) : null}
        </TabsContent>
      </Tabs>
    </div>
  );
}
