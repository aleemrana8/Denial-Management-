'use client';

import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { TrendingUp, DollarSign, Target, AlertTriangle, ArrowUpRight, ArrowDownRight } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Progress } from '@/components/ui/progress';
import { revenueAPI } from '@/lib/api';
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Cell } from 'recharts';

export default function RevenueForecastPage() {
  const { data: forecast } = useQuery({
    queryKey: ['revenue-forecast'],
    queryFn: () => revenueAPI.forecast(90).then(r => r.data),
  });

  const { data: ftpr } = useQuery({
    queryKey: ['ftpr'],
    queryFn: () => revenueAPI.ftpr().then(r => r.data),
  });

  const { data: arAging } = useQuery({
    queryKey: ['ar-aging-prediction'],
    queryFn: () => revenueAPI.arAgingPrediction().then(r => r.data),
  });

  const { data: risk } = useQuery({
    queryKey: ['revenue-risk'],
    queryFn: () => revenueAPI.riskAssessment().then(r => r.data),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-emerald-400 to-blue-400 bg-clip-text text-transparent">
            Revenue Forecast
          </h1>
          <p className="text-gray-400 mt-1">AI-powered revenue predictions, FTPR trends, and risk assessment</p>
        </div>
        {risk && (
          <Badge variant={risk.risk_level === 'high' ? 'destructive' : risk.risk_level === 'medium' ? 'warning' : 'success'} className="px-3 py-1">
            Risk: {risk.composite_risk_score}%
          </Badge>
        )}
      </div>

      {/* Revenue KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-gray-400">Forecasted Revenue (90d)</p>
                  <p className="text-2xl font-bold text-emerald-400">
                    ${(forecast?.total_forecasted_revenue || 0).toLocaleString()}
                  </p>
                </div>
                <DollarSign className="h-8 w-8 text-emerald-400" />
              </div>
            </CardContent>
          </Card>
        </motion.div>
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-gray-400">Revenue at Risk</p>
                  <p className="text-2xl font-bold text-red-400">
                    ${(forecast?.revenue_at_risk || 0).toLocaleString()}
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
                  <p className="text-sm text-gray-400">Current FTPR</p>
                  <p className="text-2xl font-bold text-blue-400">
                    {ftpr?.current_ftpr || 0}%
                  </p>
                  <div className="flex items-center mt-1">
                    {ftpr?.trend === 'improving' ? (
                      <ArrowUpRight className="h-3 w-3 text-emerald-400" />
                    ) : (
                      <ArrowDownRight className="h-3 w-3 text-red-400" />
                    )}
                    <span className="text-xs text-gray-500 ml-1">{ftpr?.trend}</span>
                  </div>
                </div>
                <Target className="h-8 w-8 text-blue-400" />
              </div>
            </CardContent>
          </Card>
        </motion.div>
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-gray-400">Collection Rate</p>
                  <p className="text-2xl font-bold text-purple-400">
                    {arAging?.collection_rate || 0}%
                  </p>
                </div>
                <TrendingUp className="h-8 w-8 text-purple-400" />
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      <Tabs defaultValue="forecast" className="space-y-4">
        <TabsList>
          <TabsTrigger value="forecast">Revenue Forecast</TabsTrigger>
          <TabsTrigger value="ftpr">FTPR Trends</TabsTrigger>
          <TabsTrigger value="ar">AR Aging</TabsTrigger>
          <TabsTrigger value="risk">Risk Assessment</TabsTrigger>
        </TabsList>

        <TabsContent value="forecast">
          <Card>
            <CardHeader>
              <CardTitle>Revenue Forecast — Next 90 Days</CardTitle>
              <CardDescription>
                Model confidence: {((forecast?.model_confidence || 0) * 100).toFixed(0)}% | Monthly avg: ${(forecast?.current_monthly_avg || 0).toLocaleString()}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={forecast?.forecasted_periods || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                    <XAxis dataKey="period" tick={{ fill: '#9ca3af', fontSize: 12 }} />
                    <YAxis tick={{ fill: '#9ca3af' }} tickFormatter={(v) => `$${(v/1000).toFixed(0)}k`} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }}
                      formatter={(value: number) => [`$${value.toLocaleString()}`, '']}
                    />
                    <Area type="monotone" dataKey="confidence_upper" stroke="none" fill="#3b82f6" fillOpacity={0.1} />
                    <Area type="monotone" dataKey="forecasted_revenue" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} strokeWidth={2} />
                    <Area type="monotone" dataKey="confidence_lower" stroke="none" fill="#3b82f6" fillOpacity={0.1} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="ftpr">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>First-Time Pass Rate History</CardTitle>
                <CardDescription>Target: 95% | Current: {ftpr?.current_ftpr}% | Gap: {ftpr?.gap_to_target}%</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={ftpr?.history || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis dataKey="period" tick={{ fill: '#9ca3af', fontSize: 11 }} />
                      <YAxis domain={[60, 100]} tick={{ fill: '#9ca3af' }} />
                      <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }} />
                      <Line type="monotone" dataKey="ftpr" stroke="#3b82f6" strokeWidth={2} dot={{ r: 4 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>FTPR Improvement</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-400">Current</span>
                    <span className="text-white">{ftpr?.current_ftpr}%</span>
                  </div>
                  <Progress value={ftpr?.current_ftpr || 0} indicatorClassName="bg-blue-500" />
                </div>
                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-400">Forecasted</span>
                    <span className="text-white">{ftpr?.forecasted_ftpr}%</span>
                  </div>
                  <Progress value={ftpr?.forecasted_ftpr || 0} indicatorClassName="bg-emerald-500" />
                </div>
                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-400">Target</span>
                    <span className="text-white">95%</span>
                  </div>
                  <Progress value={95} indicatorClassName="bg-purple-500" />
                </div>
                <div className="mt-4 space-y-2">
                  <h4 className="text-sm font-medium text-gray-300">Actions</h4>
                  {(ftpr?.improvement_actions || []).map((action: string, idx: number) => (
                    <p key={idx} className="text-xs text-gray-400 flex items-start gap-2">
                      <span className="text-blue-400 mt-0.5">•</span>
                      {action}
                    </p>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="ar">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Card>
              <CardHeader>
                <CardTitle>AR Aging Buckets</CardTitle>
                <CardDescription>Total AR: ${(arAging?.total_ar || 0).toLocaleString()}</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={arAging?.ar_buckets || []} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis type="number" tick={{ fill: '#9ca3af' }} tickFormatter={(v) => `$${(v/1000).toFixed(0)}k`} />
                      <YAxis type="category" dataKey="bucket" tick={{ fill: '#9ca3af', fontSize: 11 }} width={100} />
                      <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }} />
                      <Bar dataKey="amount" radius={[0, 4, 4, 0]}>
                        {(arAging?.ar_buckets || []).map((_: any, idx: number) => (
                          <Cell key={idx} fill={['#10b981', '#3b82f6', '#f59e0b', '#f97316', '#ef4444'][idx]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Collection Probability</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {(arAging?.ar_buckets || []).map((bucket: any, idx: number) => (
                  <div key={idx}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-gray-400">{bucket.bucket}</span>
                      <span className="text-white">{(bucket.collection_prob * 100).toFixed(0)}%</span>
                    </div>
                    <Progress
                      value={bucket.collection_prob * 100}
                      indicatorClassName={
                        bucket.collection_prob > 0.7 ? 'bg-emerald-500' :
                        bucket.collection_prob > 0.4 ? 'bg-amber-500' : 'bg-red-500'
                      }
                    />
                  </div>
                ))}
                <div className="mt-4 p-4 rounded-lg bg-gray-800/50">
                  <p className="text-sm text-gray-300">Expected Collections</p>
                  <p className="text-xl font-bold text-emerald-400">${(arAging?.expected_collections || 0).toLocaleString()}</p>
                  <p className="text-xs text-gray-500 mt-1">Write-off risk: ${(arAging?.write_off_risk || 0).toLocaleString()}</p>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="risk">
          {risk && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <Card>
                <CardHeader>
                  <CardTitle>Composite Risk Score</CardTitle>
                </CardHeader>
                <CardContent className="flex flex-col items-center justify-center py-8">
                  <div className="relative h-40 w-40">
                    <svg className="h-40 w-40 transform -rotate-90" viewBox="0 0 100 100">
                      <circle cx="50" cy="50" r="45" fill="none" stroke="#374151" strokeWidth="8" />
                      <circle
                        cx="50" cy="50" r="45" fill="none"
                        stroke={risk.risk_level === 'high' ? '#ef4444' : risk.risk_level === 'medium' ? '#f59e0b' : '#10b981'}
                        strokeWidth="8"
                        strokeLinecap="round"
                        strokeDasharray={`${risk.composite_risk_score * 2.83} 283`}
                      />
                    </svg>
                    <div className="absolute inset-0 flex items-center justify-center">
                      <div className="text-center">
                        <p className="text-3xl font-bold text-white">{risk.composite_risk_score}%</p>
                        <p className="text-xs text-gray-400">{risk.risk_level} risk</p>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle>Mitigation Actions</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {(risk.mitigation_actions || []).map((action: string, idx: number) => (
                    <div key={idx} className="flex items-start gap-3 p-3 rounded-lg bg-gray-800/30">
                      <div className="h-6 w-6 rounded-full bg-blue-600/20 flex items-center justify-center flex-shrink-0">
                        <span className="text-xs text-blue-400">{idx + 1}</span>
                      </div>
                      <p className="text-sm text-gray-300">{action}</p>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
