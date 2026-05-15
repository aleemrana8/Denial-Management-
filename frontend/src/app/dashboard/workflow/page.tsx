'use client';

import { useCallback, useState } from 'react';
import ReactFlow, {
  Background, Controls, MiniMap,
  Node, Edge, Position, MarkerType,
  ConnectionLineType,
  useNodesState, useEdgesState,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { motion, AnimatePresence } from 'framer-motion';
import { GlassCard, FadeIn } from '@/components/Animated';
import {
  FileCode, Search, Wrench, Brain, GitBranch, AlertTriangle,
  Zap, BarChart3, CheckCircle, XCircle, ArrowRight, Play,
  RotateCcw, Info,
} from 'lucide-react';

/* ──────────────────────────────── Custom Node Types ──────────────────────────────── */

function InputNode({ data }: { data: any }) {
  return (
    <div className={`px-5 py-4 rounded-2xl border-2 min-w-[180px] shadow-xl backdrop-blur-lg transition-all duration-500 ${data.active ? 'border-primary-400 bg-primary-500/10 shadow-primary-500/20 scale-105' : 'border-dark-600/50 bg-dark-800/80'}`}>
      <div className="flex items-center gap-3 mb-1.5">
        <div className={`p-1.5 rounded-lg ${data.active ? 'bg-primary-500/20' : 'bg-dark-700/50'}`}>
          <data.icon className={`w-4 h-4 ${data.active ? 'text-primary-400' : 'text-dark-400'}`} />
        </div>
        <span className="text-[10px] font-semibold uppercase tracking-wider text-dark-400">Input</span>
      </div>
      <p className="text-sm font-bold text-white">{data.label}</p>
      <p className="text-[11px] text-dark-400 mt-0.5">{data.description}</p>
      {data.active && <div className="absolute -top-1 -right-1 w-3 h-3 rounded-full bg-primary-400 animate-pulse" />}
    </div>
  );
}

function ProcessNode({ data }: { data: any }) {
  return (
    <div className={`px-5 py-4 rounded-2xl border-2 min-w-[180px] shadow-xl backdrop-blur-lg transition-all duration-500 ${data.active ? 'border-accent-400 bg-accent-500/10 shadow-accent-500/20 scale-105' : data.complete ? 'border-success-500/50 bg-success-500/5' : 'border-dark-600/50 bg-dark-800/80'}`}>
      <div className="flex items-center gap-3 mb-1.5">
        <div className={`p-1.5 rounded-lg ${data.active ? 'bg-accent-500/20' : data.complete ? 'bg-success-500/20' : 'bg-dark-700/50'}`}>
          <data.icon className={`w-4 h-4 ${data.active ? 'text-accent-400' : data.complete ? 'text-success-400' : 'text-dark-400'}`} />
        </div>
        <span className="text-[10px] font-semibold uppercase tracking-wider text-dark-400">Process</span>
        {data.complete && <CheckCircle className="w-3.5 h-3.5 text-success-400 ml-auto" />}
      </div>
      <p className="text-sm font-bold text-white">{data.label}</p>
      <p className="text-[11px] text-dark-400 mt-0.5">{data.description}</p>
      {data.active && (
        <div className="mt-2 w-full h-1.5 bg-dark-700/50 rounded-full overflow-hidden">
          <motion.div
            className="h-full bg-gradient-to-r from-accent-500 to-primary-500 rounded-full"
            initial={{ width: '0%' }}
            animate={{ width: '100%' }}
            transition={{ duration: 2, repeat: Infinity }}
          />
        </div>
      )}
    </div>
  );
}

function DecisionNode({ data }: { data: any }) {
  return (
    <div className={`px-5 py-4 rounded-2xl border-2 min-w-[180px] shadow-xl backdrop-blur-lg transition-all duration-500 ${data.active ? 'border-warning-400 bg-warning-500/10 shadow-warning-500/20 scale-105' : 'border-dark-600/50 bg-dark-800/80'}`}>
      <div className="flex items-center gap-3 mb-1.5">
        <div className={`p-1.5 rounded-lg ${data.active ? 'bg-warning-500/20' : 'bg-dark-700/50'}`}>
          <data.icon className={`w-4 h-4 ${data.active ? 'text-warning-400' : 'text-dark-400'}`} />
        </div>
        <span className="text-[10px] font-semibold uppercase tracking-wider text-dark-400">Decision</span>
      </div>
      <p className="text-sm font-bold text-white">{data.label}</p>
      <p className="text-[11px] text-dark-400 mt-0.5">{data.description}</p>
    </div>
  );
}

function OutputNode({ data }: { data: any }) {
  return (
    <div className={`px-5 py-4 rounded-2xl border-2 min-w-[180px] shadow-xl backdrop-blur-lg transition-all duration-500 ${data.active ? 'border-success-400 bg-success-500/10 shadow-success-500/20 scale-105' : data.error ? 'border-danger-400 bg-danger-500/10 shadow-danger-500/20' : 'border-dark-600/50 bg-dark-800/80'}`}>
      <div className="flex items-center gap-3 mb-1.5">
        <div className={`p-1.5 rounded-lg ${data.active ? 'bg-success-500/20' : data.error ? 'bg-danger-500/20' : 'bg-dark-700/50'}`}>
          <data.icon className={`w-4 h-4 ${data.active ? 'text-success-400' : data.error ? 'text-danger-400' : 'text-dark-400'}`} />
        </div>
        <span className="text-[10px] font-semibold uppercase tracking-wider text-dark-400">Output</span>
      </div>
      <p className="text-sm font-bold text-white">{data.label}</p>
      <p className="text-[11px] text-dark-400 mt-0.5">{data.description}</p>
    </div>
  );
}

const nodeTypes = { input: InputNode, process: ProcessNode, decision: DecisionNode, output: OutputNode };

/* ──────────────────────────────── Nodes & Edges ──────────────────────────────── */

const initialNodes: Node[] = [
  { id: '1', type: 'input', position: { x: 50, y: 50 }, data: { label: 'EDI 837 Input', description: 'Raw claim file received', icon: FileCode, active: false } },
  { id: '2', type: 'process', position: { x: 50, y: 200 }, data: { label: 'Parse & Validate', description: 'Segment-level EDI parsing', icon: Search, active: false, complete: false } },
  { id: '3', type: 'process', position: { x: 50, y: 350 }, data: { label: 'Data Cleaning', description: 'Normalize & validate fields', icon: Wrench, active: false, complete: false } },
  { id: '4', type: 'process', position: { x: 50, y: 500 }, data: { label: 'Feature Engineering', description: '28 ML features extracted', icon: Wrench, active: false, complete: false } },
  { id: '5', type: 'decision', position: { x: 340, y: 50 }, data: { label: 'Parent Model', description: 'Accept vs Deny — CatBoost', icon: Brain, active: false } },
  { id: '6', type: 'decision', position: { x: 340, y: 200 }, data: { label: 'Child Model', description: '6 denial categories', icon: GitBranch, active: false } },
  { id: '7', type: 'decision', position: { x: 340, y: 350 }, data: { label: 'Sub-Child Model', description: 'Specific denial codes', icon: GitBranch, active: false } },
  { id: '8', type: 'process', position: { x: 340, y: 500 }, data: { label: 'PTL Risk Scoring', description: '9-factor risk assessment', icon: AlertTriangle, active: false, complete: false } },
  { id: '9', type: 'process', position: { x: 630, y: 50 }, data: { label: 'SHAP Explainability', description: 'Feature importance analysis', icon: BarChart3, active: false, complete: false } },
  { id: '10', type: 'process', position: { x: 630, y: 200 }, data: { label: 'GPT-4 Engine', description: 'AI correction suggestions', icon: Zap, active: false, complete: false } },
  { id: '11', type: 'output', position: { x: 630, y: 350 }, data: { label: 'Approved ✓', description: 'Claim passes all checks', icon: CheckCircle, active: false } },
  { id: '12', type: 'output', position: { x: 630, y: 500 }, data: { label: 'Denied / At-Risk', description: 'Needs correction & resubmit', icon: XCircle, active: false, error: true } },
];

const initialEdges: Edge[] = [
  { id: 'e1-2', source: '1', target: '2', animated: false, style: { stroke: '#3b82f6' }, markerEnd: { type: MarkerType.ArrowClosed, color: '#3b82f6' } },
  { id: 'e2-3', source: '2', target: '3', animated: false, style: { stroke: '#3b82f6' }, markerEnd: { type: MarkerType.ArrowClosed, color: '#3b82f6' } },
  { id: 'e3-4', source: '3', target: '4', animated: false, style: { stroke: '#3b82f6' }, markerEnd: { type: MarkerType.ArrowClosed, color: '#3b82f6' } },
  { id: 'e4-5', source: '4', target: '5', animated: false, style: { stroke: '#8b5cf6' }, markerEnd: { type: MarkerType.ArrowClosed, color: '#8b5cf6' } },
  { id: 'e5-6', source: '5', target: '6', animated: false, style: { stroke: '#f59e0b' }, label: 'Denied', labelStyle: { fill: '#f59e0b', fontSize: 10 }, markerEnd: { type: MarkerType.ArrowClosed, color: '#f59e0b' } },
  { id: 'e5-11', source: '5', target: '11', animated: false, style: { stroke: '#10b981' }, label: 'Accepted', labelStyle: { fill: '#10b981', fontSize: 10 }, markerEnd: { type: MarkerType.ArrowClosed, color: '#10b981' } },
  { id: 'e6-7', source: '6', target: '7', animated: false, style: { stroke: '#f59e0b' }, markerEnd: { type: MarkerType.ArrowClosed, color: '#f59e0b' } },
  { id: 'e7-8', source: '7', target: '8', animated: false, style: { stroke: '#f59e0b' }, markerEnd: { type: MarkerType.ArrowClosed, color: '#f59e0b' } },
  { id: 'e5-9', source: '5', target: '9', animated: false, style: { stroke: '#8b5cf6', strokeDasharray: '5 5' }, markerEnd: { type: MarkerType.ArrowClosed, color: '#8b5cf6' } },
  { id: 'e8-10', source: '8', target: '10', animated: false, style: { stroke: '#8b5cf6' }, markerEnd: { type: MarkerType.ArrowClosed, color: '#8b5cf6' } },
  { id: 'e10-12', source: '10', target: '12', animated: false, style: { stroke: '#ef4444' }, markerEnd: { type: MarkerType.ArrowClosed, color: '#ef4444' } },
  { id: 'e10-11', source: '10', target: '11', animated: false, style: { stroke: '#10b981', strokeDasharray: '5 5' }, label: 'Corrected', labelStyle: { fill: '#10b981', fontSize: 10 }, markerEnd: { type: MarkerType.ArrowClosed, color: '#10b981' } },
];

/* ──────────────────────────────── Simulation ──────────────────────────────── */

const simulationOrder = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '12'];

/* ──────────────────────────────── Component ──────────────────────────────── */

export default function WorkflowPage() {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [simulating, setSimulating] = useState(false);
  const [currentStep, setCurrentStep] = useState(-1);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);

  const resetSimulation = useCallback(() => {
    setSimulating(false);
    setCurrentStep(-1);
    setNodes(initialNodes);
    setEdges(initialEdges);
    setSelectedNode(null);
  }, [setNodes, setEdges]);

  const runSimulation = useCallback(() => {
    resetSimulation();
    setSimulating(true);

    simulationOrder.forEach((nodeId, index) => {
      setTimeout(() => {
        setCurrentStep(index);
        setNodes((nds) =>
          nds.map((n) => ({
            ...n,
            data: {
              ...n.data,
              active: n.id === nodeId,
              complete: simulationOrder.indexOf(n.id) < index && simulationOrder.includes(n.id) ? true : n.data.complete,
            },
          }))
        );
        // Animate edges leading to the active node
        setEdges((eds) =>
          eds.map((e) => ({
            ...e,
            animated: e.target === nodeId,
          }))
        );

        if (index === simulationOrder.length - 1) {
          setTimeout(() => {
            setSimulating(false);
            setNodes((nds) =>
              nds.map((n) => ({
                ...n,
                data: { ...n.data, active: false, complete: simulationOrder.includes(n.id) },
              }))
            );
            setEdges((eds) => eds.map((e) => ({ ...e, animated: false })));
          }, 1500);
        }
      }, index * 1200);
    });
  }, [resetSimulation, setNodes, setEdges]);

  const nodeDetails: Record<string, { title: string; details: string[] }> = {
    '1': { title: 'EDI 837 Input', details: ['Accepts 837P (Professional) & 837I (Institutional)', 'Auto-detects segment terminators', 'Supports batch file upload'] },
    '2': { title: 'Parse & Validate', details: ['Parses ISA/GS/ST/CLM/HI/SV1/DTP segments', 'Validates NPI format (10-digit Luhn)', 'Extracts patient demographics (NM1/DMG)'] },
    '3': { title: 'Data Cleaning', details: ['Normalizes strings to uppercase', 'Validates ICD-10/CPT code formats', 'Handles missing values with median/mode imputation'] },
    '4': { title: 'Feature Engineering', details: ['28 features: amount ratios, date gaps, clinical flags', 'Provider/payer denial rate lookups', 'Historical claim count computation'] },
    '5': { title: 'Parent Model (CatBoost)', details: ['Binary classification: Accepted vs Denied', 'SMOTE oversampling for class balance', 'Cross-validated AUC-ROC > 0.95'] },
    '6': { title: 'Child Model', details: ['6 denial categories: Authorization, Modifier, Eligibility, Medical Necessity, Coding, Timely Filing', 'Multiclass XGBoost classifier', 'Weighted by category prevalence'] },
    '7': { title: 'Sub-Child Model', details: ['Specific codes: N290, MA04, N294, M76, N823, N259', 'Maps to payer-specific denial reasons', 'Enables targeted correction'] },
    '8': { title: 'PTL Risk Scoring', details: ['9 risk weight factors', 'Score 0-100 with Low/Medium/High/Critical levels', 'Generates prioritized work queue'] },
    '9': { title: 'SHAP Explainability', details: ['TreeExplainer for CatBoost/XGBoost', 'Per-feature contribution values', 'Visual feature importance ranking'] },
    '10': { title: 'GPT-4 Recommendation', details: ['LangChain ChatPromptTemplate', 'Claim-specific correction suggestions', 'Fallback rule-based engine if API unavailable'] },
    '11': { title: 'Approved Claim', details: ['Claim passes all ML checks', 'Low PTL risk score (<25)', 'Routed to standard processing'] },
    '12': { title: 'Denied / At-Risk', details: ['AI recommendation generated', 'Added to PTL priority queue', 'Available for correction & resubmission'] },
  };

  return (
    <div className="space-y-6">
      <FadeIn>
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <h1 className="section-title text-3xl">Claim Processing Workflow</h1>
            <p className="section-subtitle">Interactive ML pipeline visualization — click nodes for details</p>
          </div>
          <div className="flex items-center gap-3">
            <button onClick={resetSimulation} className="btn-secondary flex items-center gap-2 text-sm" disabled={simulating}>
              <RotateCcw className="w-4 h-4" /> Reset
            </button>
            <button onClick={runSimulation} className="btn-primary flex items-center gap-2 text-sm" disabled={simulating}>
              <Play className="w-4 h-4" /> {simulating ? 'Simulating...' : 'Run Simulation'}
            </button>
          </div>
        </div>
      </FadeIn>

      {/* Legend */}
      <FadeIn delay={0.1}>
        <div className="flex flex-wrap gap-4 text-xs">
          {[
            { color: 'bg-primary-500', label: 'Input / Data Flow' },
            { color: 'bg-accent-500', label: 'Processing' },
            { color: 'bg-warning-500', label: 'ML Decision' },
            { color: 'bg-success-500', label: 'Approved' },
            { color: 'bg-danger-500', label: 'Denied / At-Risk' },
          ].map((l) => (
            <div key={l.label} className="flex items-center gap-2">
              <div className={`w-3 h-3 rounded-full ${l.color}`} />
              <span className="text-dark-400">{l.label}</span>
            </div>
          ))}
        </div>
      </FadeIn>

      {/* Flow canvas */}
      <FadeIn delay={0.2}>
        <GlassCard className="overflow-hidden" style={{ height: 620 }}>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            nodeTypes={nodeTypes}
            onNodeClick={(_, node) => setSelectedNode(node)}
            connectionLineType={ConnectionLineType.SmoothStep}
            fitView
            fitViewOptions={{ padding: 0.3 }}
            proOptions={{ hideAttribution: true }}
          >
            <Background color="#1e293b" gap={20} size={1} />
            <Controls className="!bg-dark-800/80 !border-dark-600/50 !rounded-xl [&>button]:!bg-dark-700 [&>button]:!border-dark-600/50 [&>button]:!text-dark-300 [&>button:hover]:!bg-dark-600" />
            <MiniMap
              nodeColor={(n) => {
                if (n.data?.active) return '#3b82f6';
                if (n.data?.complete) return '#10b981';
                if (n.data?.error) return '#ef4444';
                return '#334155';
              }}
              maskColor="rgba(15,23,42,0.8)"
              className="!bg-dark-800/80 !border-dark-600/50 !rounded-xl"
            />
          </ReactFlow>
        </GlassCard>
      </FadeIn>

      {/* Node detail panel */}
      <AnimatePresence>
        {selectedNode && nodeDetails[selectedNode.id] && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
          >
            <GlassCard glow className="p-6">
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <Info className="w-5 h-5 text-primary-400" />
                  <h3 className="text-lg font-semibold text-white">{nodeDetails[selectedNode.id].title}</h3>
                </div>
                <button onClick={() => setSelectedNode(null)} className="text-dark-400 hover:text-white">
                  <XCircle className="w-5 h-5" />
                </button>
              </div>
              <ul className="space-y-2">
                {nodeDetails[selectedNode.id].details.map((d, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-dark-300">
                    <ArrowRight className="w-4 h-4 text-primary-400 flex-shrink-0 mt-0.5" />
                    {d}
                  </li>
                ))}
              </ul>
            </GlassCard>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Step Progress */}
      {simulating && (
        <FadeIn>
          <GlassCard className="p-4">
            <div className="flex items-center gap-4 overflow-x-auto pb-2">
              {simulationOrder.map((nodeId, i) => {
                const node = initialNodes.find((n) => n.id === nodeId);
                const isActive = i === currentStep;
                const isDone = i < currentStep;
                return (
                  <div key={nodeId} className="flex items-center gap-2 flex-shrink-0">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold transition-all ${isActive ? 'bg-primary-500 text-white scale-110' : isDone ? 'bg-success-500/20 text-success-400' : 'bg-dark-700 text-dark-400'}`}>
                      {isDone ? '✓' : i + 1}
                    </div>
                    <span className={`text-xs whitespace-nowrap ${isActive ? 'text-white font-medium' : 'text-dark-400'}`}>
                      {node?.data.label}
                    </span>
                    {i < simulationOrder.length - 1 && <ArrowRight className="w-3 h-3 text-dark-600 flex-shrink-0" />}
                  </div>
                );
              })}
            </div>
          </GlassCard>
        </FadeIn>
      )}
    </div>
  );
}
