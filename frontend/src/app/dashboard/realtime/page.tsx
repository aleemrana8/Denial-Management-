'use client';

import { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Activity, Zap, AlertTriangle, CheckCircle2, Clock, TrendingUp, Radio } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

interface LiveEvent {
  id: string;
  type: 'claim_submitted' | 'prediction_made' | 'denial_detected' | 'auto_fixed' | 'workflow_routed';
  timestamp: string;
  data: Record<string, any>;
}

export default function RealTimePage() {
  const [events, setEvents] = useState<LiveEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const [stats, setStats] = useState({
    claimsPerMin: 0,
    predictionsPerMin: 0,
    denialsDetected: 0,
    autoFixed: 0,
  });
  const wsRef = useRef<WebSocket | null>(null);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  // Simulate real-time events for demo
  const generateEvent = useCallback((): LiveEvent => {
    const types: LiveEvent['type'][] = ['claim_submitted', 'prediction_made', 'denial_detected', 'auto_fixed', 'workflow_routed'];
    const type = types[Math.floor(Math.random() * types.length)];
    const payers = ['BCBS', 'UHC', 'AETNA', 'CIGNA', 'HUMANA', 'MEDICARE'];
    const codes = ['CO-16', 'CO-4', 'PR-1', 'CO-97', 'OA-23', 'CO-50'];

    const dataMap: Record<string, any> = {
      claim_submitted: { claim_id: `CLM-${Math.floor(Math.random() * 99999)}`, payer: payers[Math.floor(Math.random() * payers.length)], amount: (Math.random() * 5000 + 100).toFixed(2) },
      prediction_made: { claim_id: `CLM-${Math.floor(Math.random() * 99999)}`, confidence: (Math.random() * 0.4 + 0.6).toFixed(3), risk: Math.random() > 0.5 ? 'high' : 'low' },
      denial_detected: { claim_id: `CLM-${Math.floor(Math.random() * 99999)}`, code: codes[Math.floor(Math.random() * codes.length)], payer: payers[Math.floor(Math.random() * payers.length)] },
      auto_fixed: { claim_id: `CLM-${Math.floor(Math.random() * 99999)}`, fix_type: ['modifier_correction', 'auth_added', 'code_rebundle'][Math.floor(Math.random() * 3)] },
      workflow_routed: { claim_id: `CLM-${Math.floor(Math.random() * 99999)}`, queue: ['urgent', 'review', 'escalation'][Math.floor(Math.random() * 3)] },
    };

    return {
      id: crypto.randomUUID(),
      type,
      timestamp: new Date().toISOString(),
      data: dataMap[type],
    };
  }, []);

  useEffect(() => {
    setConnected(true);
    intervalRef.current = setInterval(() => {
      const event = generateEvent();
      setEvents(prev => [event, ...prev].slice(0, 50));
      setStats(prev => ({
        claimsPerMin: prev.claimsPerMin + (event.type === 'claim_submitted' ? 1 : 0),
        predictionsPerMin: prev.predictionsPerMin + (event.type === 'prediction_made' ? 1 : 0),
        denialsDetected: prev.denialsDetected + (event.type === 'denial_detected' ? 1 : 0),
        autoFixed: prev.autoFixed + (event.type === 'auto_fixed' ? 1 : 0),
      }));
    }, 1500);

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [generateEvent]);

  const getEventIcon = (type: LiveEvent['type']) => {
    switch (type) {
      case 'claim_submitted': return <Zap className="h-4 w-4 text-blue-400" />;
      case 'prediction_made': return <TrendingUp className="h-4 w-4 text-purple-400" />;
      case 'denial_detected': return <AlertTriangle className="h-4 w-4 text-red-400" />;
      case 'auto_fixed': return <CheckCircle2 className="h-4 w-4 text-emerald-400" />;
      case 'workflow_routed': return <Clock className="h-4 w-4 text-amber-400" />;
    }
  };

  const getEventColor = (type: LiveEvent['type']) => {
    switch (type) {
      case 'claim_submitted': return 'border-blue-500/30 bg-blue-500/5';
      case 'prediction_made': return 'border-purple-500/30 bg-purple-500/5';
      case 'denial_detected': return 'border-red-500/30 bg-red-500/5';
      case 'auto_fixed': return 'border-emerald-500/30 bg-emerald-500/5';
      case 'workflow_routed': return 'border-amber-500/30 bg-amber-500/5';
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-cyan-400 to-blue-400 bg-clip-text text-transparent">
            Real-Time Processing
          </h1>
          <p className="text-gray-400 mt-1">Live claim processing events and AI predictions</p>
        </div>
        <Badge variant={connected ? 'success' : 'destructive'} className="flex items-center gap-1">
          <Radio className="h-3 w-3" />
          {connected ? 'Connected' : 'Disconnected'}
        </Badge>
      </div>

      {/* Live Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: 'Claims Processed', value: stats.claimsPerMin, icon: Zap, color: 'text-blue-400' },
          { label: 'Predictions Made', value: stats.predictionsPerMin, icon: TrendingUp, color: 'text-purple-400' },
          { label: 'Denials Detected', value: stats.denialsDetected, icon: AlertTriangle, color: 'text-red-400' },
          { label: 'Auto-Fixed', value: stats.autoFixed, icon: CheckCircle2, color: 'text-emerald-400' },
        ].map((stat) => (
          <Card key={stat.label}>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-gray-500">{stat.label}</p>
                  <p className={`text-2xl font-bold ${stat.color}`}>{stat.value}</p>
                </div>
                <stat.icon className={`h-8 w-8 ${stat.color} opacity-50`} />
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Event Stream */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-cyan-400 animate-pulse" />
            Live Event Stream
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-2 max-h-[500px] overflow-y-auto">
            <AnimatePresence>
              {events.map((event) => (
                <motion.div
                  key={event.id}
                  initial={{ opacity: 0, y: -20, height: 0 }}
                  animate={{ opacity: 1, y: 0, height: 'auto' }}
                  exit={{ opacity: 0 }}
                  className={`p-3 rounded-lg border ${getEventColor(event.type)}`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      {getEventIcon(event.type)}
                      <div>
                        <span className="text-sm font-medium text-gray-200">
                          {event.type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                        </span>
                        <span className="text-xs text-gray-500 ml-2">
                          {event.data.claim_id}
                        </span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {event.data.payer && <Badge variant="outline" className="text-[10px]">{event.data.payer}</Badge>}
                      {event.data.confidence && <Badge className="text-[10px]">{(parseFloat(event.data.confidence) * 100).toFixed(0)}%</Badge>}
                      {event.data.code && <Badge variant="destructive" className="text-[10px]">{event.data.code}</Badge>}
                      <span className="text-[10px] text-gray-600">{new Date(event.timestamp).toLocaleTimeString()}</span>
                    </div>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
            {events.length === 0 && (
              <div className="text-center py-12 text-gray-500">
                <Activity className="h-8 w-8 mx-auto mb-2 animate-pulse" />
                <p>Waiting for events...</p>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
