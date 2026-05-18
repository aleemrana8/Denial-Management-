import axios from 'axios';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('dm-token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && typeof window !== 'undefined') {
      localStorage.removeItem('dm-token');
      localStorage.removeItem('dm-user');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

export const authAPI = {
  login: (email: string, password: string) =>
    api.post('/auth/login', { email, password }),
  register: (data: { email: string; password: string; full_name: string }) =>
    api.post('/auth/register', data),
  me: () => api.get('/auth/me'),
};

export const claimsAPI = {
  list: (params: Record<string, unknown>) => api.get('/claims/', { params }),
  get: (id: string) => api.get(`/claims/${id}`),
  create: (data: Record<string, unknown>) => api.post('/claims/', data),
  update: (id: string, data: Record<string, unknown>) => api.put(`/claims/${id}`, data),
  batch: (claims: Record<string, unknown>[]) => api.post('/claims/batch', claims),
  resubmit: (id: string) => api.post(`/claims/${id}/resubmit`),
};

export const predictionsAPI = {
  predict: (data: Record<string, unknown>) => api.post('/predictions/predict', data),
  predictBatch: (data: Record<string, unknown>[]) => api.post('/predictions/predict/batch', data),
  explain: (claimId: string) => api.get(`/predictions/explain/${claimId}`),
};

export const dashboardAPI = {
  kpi: () => api.get('/dashboard/kpi'),
  denialTrends: () => api.get('/dashboard/denial-trends'),
  denialCategories: () => api.get('/dashboard/denial-categories'),
  arAging: () => api.get('/dashboard/ar-aging'),
  topPayers: () => api.get('/dashboard/top-payers'),
  ptlQueue: () => api.get('/dashboard/ptl-queue'),
};

export const ediAPI = {
  parse: (ediContent: string) => api.post('/edi/parse', { edi_content: ediContent }),
  parseFile: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/edi/parse/file', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

export const systemAPI = {
  health: () => api.get('/system/health'),
  healthDetailed: () => api.get('/system/health/detailed'),
  reloadModels: () => api.post('/system/models/reload'),
};

export const denialsAPI = {
  list: (params?: Record<string, unknown>) => api.get('/denials/', { params }),
  get: (id: number) => api.get(`/denials/${id}`),
  create: (data: Record<string, unknown>) => api.post('/denials/', data),
  update: (id: number, data: Record<string, unknown>) => api.put(`/denials/${id}`, data),
  codes: (category?: string) => api.get('/denials/codes', { params: { category } }),
  summary: () => api.get('/denials/summary'),
};

export const practicesAPI = {
  list: (params?: Record<string, unknown>) => api.get('/practices/', { params }),
  get: (id: number) => api.get(`/practices/${id}`),
  create: (data: Record<string, unknown>) => api.post('/practices/', data),
  update: (id: number, data: Record<string, unknown>) => api.put(`/practices/${id}`, data),
};

export const notificationsAPI = {
  list: (params?: Record<string, unknown>) => api.get('/notifications/', { params }),
  markRead: (id: number) => api.put(`/notifications/${id}/read`),
  markAllRead: () => api.put('/notifications/read-all'),
  unreadCount: () => api.get('/notifications/unread-count'),
};

export const aiSuggestionsAPI = {
  list: (params?: Record<string, unknown>) => api.get('/ai-suggestions/', { params }),
  generate: (claimId: string) => api.post(`/ai-suggestions/generate/${claimId}`),
  feedback: (id: number, data: Record<string, unknown>) => api.put(`/ai-suggestions/${id}/feedback`, data),
};

export const adminAPI = {
  users: () => api.get('/admin/users'),
  updateRole: (userId: number, role: string) => api.put(`/admin/users/${userId}/role`, null, { params: { role } }),
  deactivate: (userId: number) => api.put(`/admin/users/${userId}/deactivate`),
  stats: () => api.get('/admin/stats'),
  models: () => api.get('/admin/models'),
  reloadModels: () => api.post('/admin/models/reload'),
  experiments: (modelType?: string) => api.get('/admin/models/experiments', { params: { model_type: modelType } }),
  drift: () => api.get('/admin/models/drift'),
  versions: (modelName?: string) => api.get('/admin/models/versions', { params: { model_name: modelName } }),
};

export const validationAPI = {
  validate: (data: Record<string, unknown>) => api.post('/validation/validate', data),
  validateBatch: (claims: Record<string, unknown>[]) => api.post('/validation/validate/batch', { claims }),
};

export const reportsAPI = {
  executiveSummary: (params?: Record<string, unknown>) => api.get('/reports/executive-summary', { params }),
  denialByPayer: (params?: Record<string, unknown>) => api.get('/reports/denial-by-payer', { params }),
  denialByProvider: (params?: Record<string, unknown>) => api.get('/reports/denial-by-provider', { params }),
  exportClaims: (params?: Record<string, unknown>) => api.get('/reports/export/claims', { params, responseType: 'blob' }),
};

export const payerIntelligenceAPI = {
  profile: (payerId: string) => api.get(`/payer-intelligence/profile/${payerId}`),
  strategy: (payerId: string) => api.get(`/payer-intelligence/strategy/${payerId}`),
  comparison: () => api.get('/payer-intelligence/comparison'),
  predictBehavior: (payerId: string, claimData: Record<string, unknown>) =>
    api.post(`/payer-intelligence/predict-behavior/${payerId}`, claimData),
};

export const revenueAPI = {
  forecast: (horizonDays?: number) => api.get('/revenue/forecast', { params: { horizon_days: horizonDays } }),
  ftpr: () => api.get('/revenue/ftpr'),
  arAgingPrediction: () => api.get('/revenue/ar-aging-prediction'),
  riskAssessment: () => api.get('/revenue/risk-assessment'),
};

export const autoFixAPI = {
  generateFixes: (claim: Record<string, unknown>) => api.post('/ai/auto-fix', claim),
  fixWithPrediction: (claim: Record<string, unknown>) => api.post('/ai/auto-fix/with-prediction', claim),
  stats: () => api.get('/ai/auto-fix/stats'),
  agentProcess: (claim: Record<string, unknown>) => api.post('/ai/agent/process', claim),
  agentBatch: (claims: Record<string, unknown>[]) => api.post('/ai/agent/batch', { claims }),
  agentStats: () => api.get('/ai/agent/stats'),
};

export const workflowAPI = {
  evaluate: (claim: Record<string, unknown>) => api.post('/workflow/evaluate', claim),
  evaluateBatch: (claims: Record<string, unknown>[]) => api.post('/workflow/evaluate-batch', { claims }),
  getQueue: (params?: { role?: string; status?: string }) => api.get('/workflow/queue', { params }),
  completeTask: (taskId: string) => api.post(`/workflow/tasks/${taskId}/complete`),
  escalateTask: (taskId: string) => api.post(`/workflow/tasks/${taskId}/escalate`),
  slaReport: () => api.get('/workflow/sla-report'),
  addRule: (rule: Record<string, unknown>) => api.post('/workflow/rules', rule),
};

export const tenantAPI = {
  create: (data: Record<string, unknown>) => api.post('/tenants/', data),
  list: () => api.get('/tenants/'),
  get: (slug: string) => api.get(`/tenants/${slug}`),
  update: (slug: string, data: Record<string, unknown>) => api.patch(`/tenants/${slug}`, data),
  getUsage: (slug: string) => api.get(`/tenants/${slug}/usage`),
};

export const mlopsAPI = {
  getRegistry: () => api.get('/mlops/registry'),
  registerModel: (data: Record<string, unknown>) => api.post('/mlops/register', data),
  getDriftSummary: () => api.get('/mlops/drift'),
  checkDrift: (modelType: string) => api.post(`/mlops/drift/check/${modelType}`),
  triggerRetrain: (data: { model_type: string; trigger: string }) => api.post('/mlops/retrain', data),
  completeRetrain: (data: Record<string, unknown>) => api.post('/mlops/retrain/complete', data),
  getRetrainingHistory: () => api.get('/mlops/retrain/history'),
};

export default api;
