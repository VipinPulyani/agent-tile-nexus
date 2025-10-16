import axios, { AxiosResponse } from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor to handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('auth_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Types
export interface LoginResponse {
  access_token: string;
  token_type: string;
}

export interface User {
  id: string;
  username: string;
  email: string;
  full_name?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Email {
  id: string;
  sender: string;
  subject: string;
  category?: string;
  sentiment?: string;
  summary?: string;
  priority_score?: number;
  received_at: string;
  is_read: boolean;
}

export interface EmailDetail extends Email {
  recipient: string;
  body: string;
  thread_id?: string;
  reply_suggestion?: string;
  attachments: any[];
  headers: any;
}

export interface DailyDigest {
  id: string;
  user_id: string;
  digest_date: string;
  summary: string;
  insights: any;
  email_count: number;
  urgent_count: number;
  category_breakdown: Record<string, number>;
  sentiment_breakdown: Record<string, number>;
  top_senders: Array<{ sender: string; count: number }>;
  priority_emails: string[];
  created_at: string;
  updated_at: string;
}

export interface EmailStats {
  total_emails: number;
  unread_emails: number;
  high_priority_emails: number;
  category_breakdown: Record<string, number>;
  sentiment_breakdown: Record<string, number>;
  period_days: number;
}

export interface DashboardData {
  statistics: EmailStats;
  recent_digests: DailyDigest[];
  priority_emails: Email[];
  last_updated: string;
}

export interface EmailAccountConfig {
  server: string;
  port: number;
  username: string;
  password: string;
  use_ssl: boolean;
}

export interface EmailFetchRequest {
  account_config: EmailAccountConfig;
  folder?: string;
  limit?: number;
  since_days?: number;
}

// Auth API
export const authAPI = {
  login: async (username: string, password: string): Promise<LoginResponse> => {
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);
    
    const response: AxiosResponse<LoginResponse> = await api.post('/token', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    });
    return response.data;
  },

  getCurrentUser: async (token?: string): Promise<User> => {
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    const response: AxiosResponse<User> = await api.get('/users/me', { headers });
    return response.data;
  },
};

// Email API
export const emailAPI = {
  fetchEmails: async (request: EmailFetchRequest) => {
    const response = await api.post('/api/emails/fetch', request);
    return response.data;
  },

  getEmails: async (params?: {
    limit?: number;
    offset?: number;
    category?: string;
    sentiment?: string;
    is_read?: boolean;
    min_priority?: number;
  }): Promise<Email[]> => {
    const response: AxiosResponse<Email[]> = await api.get('/api/emails', { params });
    return response.data;
  },

  getEmailById: async (emailId: string): Promise<EmailDetail> => {
    const response: AxiosResponse<EmailDetail> = await api.get(`/api/emails/${emailId}`);
    return response.data;
  },

  processEmail: async (emailId: string) => {
    const response = await api.post(`/api/emails/${emailId}/process`);
    return response.data;
  },

  generateReply: async (emailId: string, replyType: string = 'professional') => {
    const response = await api.post(`/api/emails/${emailId}/generate-reply`, {
      email_id: emailId,
      reply_type: replyType,
    });
    return response.data;
  },

  getQuickReplies: async (emailId: string) => {
    const response = await api.post(`/api/emails/${emailId}/quick-replies`);
    return response.data;
  },
};

// Digest API
export const digestAPI = {
  getDailyDigest: async (date?: string): Promise<DailyDigest> => {
    const params = date ? { digest_date: date } : {};
    const response: AxiosResponse<DailyDigest> = await api.get('/api/digest/daily', { params });
    return response.data;
  },

  generateDigest: async (date?: string) => {
    const response = await api.post('/api/digest/generate', { digest_date: date });
    return response.data;
  },

  getRecentDigests: async (days: number = 7) => {
    const response = await api.get('/api/digest/recent', { params: { days } });
    return response.data;
  },

  getWeeklySummary: async (weekStart?: string) => {
    const params = weekStart ? { week_start: weekStart } : {};
    const response = await api.get('/api/digest/weekly', { params });
    return response.data;
  },
};

// Analytics API
export const analyticsAPI = {
  getStats: async (days: number = 7): Promise<EmailStats> => {
    const response: AxiosResponse<EmailStats> = await api.get('/api/analytics/stats', {
      params: { days },
    });
    return response.data;
  },

  getDashboardData: async (): Promise<DashboardData> => {
    const response: AxiosResponse<DashboardData> = await api.get('/api/analytics/dashboard');
    return response.data;
  },
};

// Health check
export const healthAPI = {
  check: async () => {
    const response = await api.get('/health');
    return response.data;
  },
};

export default api;