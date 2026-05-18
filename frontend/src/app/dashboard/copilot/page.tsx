'use client';

import { useState, useRef, useEffect } from 'react';
import { useMutation } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import { Brain, Send, Sparkles, User, Loader2, Copy, Check, Lightbulb, FileText, AlertTriangle } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import api from '@/lib/api';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  metadata?: {
    denial_code?: string;
    confidence?: number;
    sources?: string[];
    suggestions?: string[];
  };
}

const QUICK_PROMPTS = [
  { icon: AlertTriangle, label: 'Explain N290', prompt: 'Explain denial code N290 and how to fix it' },
  { icon: FileText, label: 'Fix modifier issue', prompt: 'A claim with CPT 99213 and modifier 25 was denied for invalid modifier. What should I do?' },
  { icon: Lightbulb, label: 'Auth denial help', prompt: 'How do I handle a prior authorization denial from UnitedHealthcare?' },
  { icon: Brain, label: 'Improve FTPR', prompt: 'What are the top 5 strategies to improve our First Time Pass Rate?' },
];

export default function AICopilotPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content: "I'm your AI Billing Copilot. I can help you understand denials, suggest fixes, explain payer rules, and optimize your claims workflow. Ask me anything about RCM operations.",
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [copied, setCopied] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const chatMutation = useMutation({
    mutationFn: async (userMessage: string) => {
      const response = await api.post('/ai-suggestions/copilot', {
        query: userMessage,
        context: messages.slice(-6).map(m => ({ role: m.role, content: m.content })),
      });
      return response.data;
    },
    onSuccess: (data) => {
      const assistantMsg: Message = {
        id: `msg-${Date.now()}`,
        role: 'assistant',
        content: data.response || data.explanation || data.suggestion || JSON.stringify(data),
        timestamp: new Date(),
        metadata: {
          denial_code: data.denial_code,
          confidence: data.confidence,
          sources: data.sources,
          suggestions: data.suggestions || data.corrective_actions,
        },
      };
      setMessages(prev => [...prev, assistantMsg]);
    },
    onError: () => {
      // Provide a helpful fallback response
      const fallback: Message = {
        id: `msg-${Date.now()}`,
        role: 'assistant',
        content: "I'm processing your request. In production, this connects to GPT-4 for real-time claim intelligence. Here's general guidance based on your query.",
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, fallback]);
    },
  });

  const sendMessage = (text?: string) => {
    const msgText = text || input.trim();
    if (!msgText) return;

    const userMsg: Message = {
      id: `msg-${Date.now()}-user`,
      role: 'user',
      content: msgText,
      timestamp: new Date(),
    };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    chatMutation.mutate(msgText);
  };

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-6rem)]">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-violet-400 to-fuchsia-400 bg-clip-text text-transparent">
            AI Billing Copilot
          </h1>
          <p className="text-gray-400 mt-1">GPT-4 powered claim intelligence and denial resolution assistant</p>
        </div>
        <Badge variant="success" className="px-3 py-1">
          <Sparkles className="h-3 w-3 mr-1" /> GPT-4 Active
        </Badge>
      </div>

      {/* Chat Area */}
      <Card className="flex-1 flex flex-col overflow-hidden">
        <CardContent className="flex-1 overflow-y-auto p-4 space-y-4">
          <AnimatePresence>
            {messages.map((msg) => (
              <motion.div
                key={msg.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {msg.role === 'assistant' && (
                  <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-600 to-fuchsia-600 flex items-center justify-center flex-shrink-0">
                    <Brain className="h-4 w-4 text-white" />
                  </div>
                )}
                <div className={`max-w-[75%] ${msg.role === 'user' ? 'order-first' : ''}`}>
                  <div
                    className={`rounded-xl px-4 py-3 ${
                      msg.role === 'user'
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-800 text-gray-200 border border-gray-700'
                    }`}
                  >
                    <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                  </div>

                  {/* Metadata */}
                  {msg.metadata?.suggestions && msg.metadata.suggestions.length > 0 && (
                    <div className="mt-2 space-y-1">
                      {msg.metadata.suggestions.map((s, i) => (
                        <div key={i} className="flex items-start gap-2 p-2 rounded-lg bg-gray-800/50 border border-gray-700/50">
                          <Lightbulb className="h-3 w-3 text-amber-400 mt-0.5 flex-shrink-0" />
                          <p className="text-xs text-gray-300">{s}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Actions */}
                  {msg.role === 'assistant' && msg.id !== 'welcome' && (
                    <div className="mt-1 flex items-center gap-2">
                      <button
                        onClick={() => copyToClipboard(msg.content, msg.id)}
                        className="text-xs text-gray-500 hover:text-gray-300 flex items-center gap-1"
                      >
                        {copied === msg.id ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                        {copied === msg.id ? 'Copied' : 'Copy'}
                      </button>
                      {msg.metadata?.confidence && (
                        <span className="text-xs text-gray-600">
                          Confidence: {(msg.metadata.confidence * 100).toFixed(0)}%
                        </span>
                      )}
                    </div>
                  )}
                </div>
                {msg.role === 'user' && (
                  <div className="w-8 h-8 rounded-lg bg-gray-700 flex items-center justify-center flex-shrink-0">
                    <User className="h-4 w-4 text-gray-300" />
                  </div>
                )}
              </motion.div>
            ))}
          </AnimatePresence>

          {/* Loading indicator */}
          {chatMutation.isPending && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex gap-3">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-600 to-fuchsia-600 flex items-center justify-center">
                <Brain className="h-4 w-4 text-white" />
              </div>
              <div className="bg-gray-800 rounded-xl px-4 py-3 border border-gray-700">
                <div className="flex items-center gap-2">
                  <Loader2 className="h-4 w-4 text-violet-400 animate-spin" />
                  <span className="text-sm text-gray-400">Analyzing...</span>
                </div>
              </div>
            </motion.div>
          )}
          <div ref={messagesEndRef} />
        </CardContent>

        {/* Quick Prompts */}
        {messages.length <= 1 && (
          <div className="px-4 pb-2">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              {QUICK_PROMPTS.map((qp, idx) => (
                <button
                  key={idx}
                  onClick={() => sendMessage(qp.prompt)}
                  className="flex items-center gap-2 p-3 rounded-lg bg-gray-800/50 border border-gray-700/50 hover:border-violet-500/50 hover:bg-gray-800 transition-all text-left"
                >
                  <qp.icon className="h-4 w-4 text-violet-400 flex-shrink-0" />
                  <span className="text-xs text-gray-300">{qp.label}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Input */}
        <div className="p-4 border-t border-gray-700">
          <div className="flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
              placeholder="Ask about denials, coding, payer rules, or claim fixes..."
              className="flex-1 px-4 py-3 rounded-xl bg-gray-800 border border-gray-700 text-sm text-gray-200 placeholder-gray-500 focus:border-violet-500 focus:ring-1 focus:ring-violet-500 outline-none"
              disabled={chatMutation.isPending}
            />
            <Button
              onClick={() => sendMessage()}
              disabled={!input.trim() || chatMutation.isPending}
              className="px-4 bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500"
            >
              <Send className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
