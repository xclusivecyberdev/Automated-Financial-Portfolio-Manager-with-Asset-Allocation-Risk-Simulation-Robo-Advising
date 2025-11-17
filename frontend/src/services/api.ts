import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// API endpoints
export const authAPI = {
  login: (username: string, password: string) =>
    api.post('/auth/login', new URLSearchParams({ username, password }), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    }),
  register: (data: any) => api.post('/auth/register', data),
  getCurrentUser: () => api.get('/auth/me'),
};

export const portfolioAPI = {
  getAll: () => api.get('/portfolios'),
  getById: (id: number) => api.get(`/portfolios/${id}`),
  create: (data: any) => api.post('/portfolios', data),
  update: (id: number, data: any) => api.put(`/portfolios/${id}`, data),
  delete: (id: number) => api.delete(`/portfolios/${id}`),
};

export const optimizationAPI = {
  mpt: (data: any) => api.post('/optimize/mpt', data),
  blackLitterman: (data: any) => api.post('/optimize/black-litterman', data),
  riskParity: (data: any) => api.post('/optimize/risk-parity', data),
  factorBased: (data: any) => api.post('/optimize/factor-based', data),
  compare: (symbols: string[], period: string) =>
    api.post('/optimize/compare', { symbols, period }),
};

export const marketDataAPI = {
  getQuote: (symbol: string) => api.get(`/market/quote/${symbol}`),
  getHistorical: (symbol: string, period: string) =>
    api.get(`/market/historical/${symbol}`, { params: { period } }),
  search: (query: string) => api.get('/market/search', { params: { query } }),
  getFundamentals: (symbol: string) => api.get(`/market/fundamentals/${symbol}`),
  getIndices: () => api.get('/market/indices'),
};

export const analyticsAPI = {
  monteCarlo: (data: any) => api.post('/analytics/monte-carlo', data),
  riskMetrics: (data: any) => api.post('/analytics/risk-metrics', data),
  correlation: (symbols: string[]) =>
    api.get(`/analytics/correlation/${symbols.join(',')}`),
};

export const riskAssessmentAPI = {
  getQuestionnaire: () => api.get('/risk/questionnaire'),
  submit: (responses: any) => api.post('/risk/submit', responses),
};

export const rebalancingAPI = {
  calculateTrades: (data: any) => api.post('/rebalance/calculate-trades', data),
  checkThreshold: (data: any) => api.post('/rebalance/check-threshold', data),
  smartRebalance: (data: any) => api.post('/rebalance/smart-rebalance', data),
  recommendStrategy: (params: any) => api.get('/rebalance/recommend-strategy', { params }),
};

export default api;
