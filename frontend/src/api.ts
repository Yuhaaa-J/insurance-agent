import {
  getAuthToken,
  readStoredSession,
  setAuthToken,
  writeStoredSession,
} from './session';
import type {
  AuthSession,
  ChatHistory,
  ChatThread,
  InsuranceCategory,
  InsurancePlan,
  InsurancePlanInput,
  InsurancePlanList,
  PlanInterrupt,
  PremiumQuote,
  PricingAnswers,
  PricingSchema,
  Product,
  Policy,
  PolicyList,
  Claim,
  ClaimGuide,
  ClaimList,
  ClaimStatus,
} from './types';

export const API_BASE = '/api/v1';

function jsonHeaders(extra?: HeadersInit): HeadersInit {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  const token = getAuthToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  return { ...headers, ...(extra as Record<string, string> | undefined) };
}

/* ===== access token 自动续期 =====
 * access token 默认 2 小时，refresh token 放在 HttpOnly cookie 里 7 天。
 * 任何业务请求遇到 401 时，先调 /auth/refresh 换新 token，再重试一次原请求；
 * 只有 refresh 也失败，才让页面走“登录已过期”。
 */
let refreshPromise: Promise<boolean> | null = null;

async function doRefresh(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
    });
    if (!response.ok) return false;

    const data = (await response.json()) as { access_token?: string };
    if (!data.access_token) return false;

    setAuthToken(data.access_token);
    // 同步更新 localStorage 里的会话，刷新页面后仍然有效
    const stored = readStoredSession();
    if (stored) writeStoredSession({ ...stored, accessToken: data.access_token });
    return true;
  } catch {
    return false;
  }
}

function refreshAccessToken(): Promise<boolean> {
  // 并发 401 只触发一次 refresh
  if (!refreshPromise) {
    refreshPromise = doRefresh().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

/** 自动带 token 的 fetch：401 时刷新 token 并重试一次 */
async function fetchWithAuth(
  url: string,
  init?: RequestInit,
  retry = true,
): Promise<Response> {
  const response = await fetch(url, init);
  if (response.status !== 401 || !retry || !getAuthToken()) {
    return response;
  }

  const refreshed = await refreshAccessToken();
  if (!refreshed) return response;

  const headers = new Headers(init?.headers ?? {});
  const token = getAuthToken();
  if (token) headers.set('Authorization', `Bearer ${token}`);
  return fetch(url, { ...init, headers });
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

/**
 * 后端错误体有两种约定：
 * 1. 业务错误：{ code, message }（见保险业务接口文档）
 * 2. FastAPI 默认：{ detail } 或纯文本
 * 统一抽成可展示的字符串，避免前端只剩“请求失败”。
 */
function errorMessage(payload: unknown, fallback: string): string {
  if (typeof payload === 'string' && payload.trim()) return payload;
  if (payload && typeof payload === 'object') {
    const record = payload as Record<string, unknown>;
    if (typeof record.message === 'string' && record.message.trim()) return record.message;
    if (typeof record.detail === 'string' && record.detail.trim()) return record.detail;
    if (typeof record.code === 'string' && record.code.trim()) return record.code;
  }
  return fallback;
}

async function readError(response: Response, fallback: string): Promise<ApiError> {
  const payload = await response.json().catch(() => null);
  return new ApiError(errorMessage(payload, fallback), response.status);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...init?.headers,
    },
  });
  if (!response.ok) {
    throw await readError(response, '请求失败，请稍后重试');
  }
  return response.json() as Promise<T>;
}

async function authorizedBusinessRequest<T>(
  path: string,
  userId: number,
  init?: RequestInit,
): Promise<T> {
  const response = await fetchWithAuth(`${API_BASE}${path}`, {
    ...init,
    credentials: 'include',
    headers: jsonHeaders({
      'x-user-id': String(userId),
      ...(init?.headers as Record<string, string> | undefined),
    }),
  });
  if (!response.ok) {
    throw await readError(response, '请求失败，请稍后重试');
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

async function agentRequest<T>(
  path: string,
  userId: number,
  init?: RequestInit,
): Promise<T> {
  const response = await fetchWithAuth(`${API_BASE}${path}`, {
    ...init,
    headers: jsonHeaders({
      'x-user-id': String(userId),
      ...(init?.headers as Record<string, string> | undefined),
    }),
  });
  if (!response.ok) {
    throw await readError(response, '请求失败，请稍后重试');
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

/* ===== 认证（JWT） ===== */

interface AuthApiResult {
  access_token: string;
  token_type: string;
  user: {
    id: number;
    username: string;
    email: string;
    display_name?: string | null;
  };
}

function toSession(result: AuthApiResult): AuthSession {
  setAuthToken(result.access_token);
  return {
    accessToken: result.access_token,
    user: {
      id: result.user.id,
      username: result.user.username,
      email: result.user.email,
      displayName: result.user.display_name ?? null,
    },
  };
}

async function authRequest(path: string, body: unknown, fallback: string): Promise<AuthSession> {
  const response = await fetch(`${API_BASE}/auth${path}`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw await readError(response, fallback);
  }
  return toSession((await response.json()) as AuthApiResult);
}

export function login(username: string, password: string): Promise<AuthSession> {
  return authRequest('/login', { username, password }, '登录失败，请检查用户名和密码');
}

export function register(
  username: string,
  email: string,
  password: string,
): Promise<AuthSession> {
  return authRequest('/register', { username, email, password }, '注册失败，请检查输入');
}

export async function logout(): Promise<void> {
  setAuthToken(null);
  try {
    await fetch(`${API_BASE}/auth/logout`, { method: 'POST', credentials: 'include' });
  } catch {
    // 退出接口失败不影响前端清理登录态
  }
}

export function listProducts(
  category: InsuranceCategory | 'all',
  signal?: AbortSignal,
): Promise<Product[]> {
  const params = new URLSearchParams();
  if (category !== 'all') {
    params.set('category', category);
  }
  const query = params.toString();
  return request<Product[]>(`/products${query ? `?${query}` : ''}`, { signal });
}

/** 产品保费试算模板（动态表单） */
export function getPricingSchema(productId: number): Promise<PricingSchema> {
  return request<PricingSchema>(`/products/${productId}/pricing-schema`);
}

/** mock 保费试算，返回 quote_id 与年缴保费 */
export function calculatePremium(
  productId: number,
  answers: PricingAnswers,
): Promise<PremiumQuote> {
  return request<PremiumQuote>('/premium/calculate', {
    method: 'POST',
    body: JSON.stringify({ product_id: productId, answers }),
  });
}

export function markPlanItemInsured(
  userId: number,
  planId: string,
  itemId: string,
): Promise<InsurancePlan> {
  return authorizedBusinessRequest<InsurancePlan>(
    `/insurance-plans/${encodeURIComponent(planId)}/items/${encodeURIComponent(itemId)}/insured`,
    userId,
    { method: 'PATCH' },
  );
}

export function getInsurancePlan(userId: number, planId: string): Promise<InsurancePlan> {
  return authorizedBusinessRequest<InsurancePlan>(
    `/insurance-plans/${encodeURIComponent(planId)}`,
    userId,
  );
}

/** 我的方案列表 */
export function listInsurancePlans(userId: number): Promise<InsurancePlanList> {
  return authorizedBusinessRequest<InsurancePlanList>('/insurance-plans', userId);
}

/** 当前方案（最近修改且未全部投保） */
export function getCurrentInsurancePlan(userId: number): Promise<InsurancePlan> {
  return authorizedBusinessRequest<InsurancePlan>('/insurance-plans/current', userId);
}

/** 保存当前方案（创建或更新） */
export function saveCurrentInsurancePlan(
  userId: number,
  input: InsurancePlanInput,
): Promise<InsurancePlan> {
  return authorizedBusinessRequest<InsurancePlan>('/insurance-plans/current', userId, {
    method: 'PUT',
    body: JSON.stringify(input),
  });
}

/* ===== 保单 ===== */

/** 保单列表；status 传 'all' 查全部 */
export function listPolicies(userId: number, status = 'active'): Promise<PolicyList> {
  const query = status && status !== 'all' ? `?status=${encodeURIComponent(status)}` : '?status=all';
  return authorizedBusinessRequest<PolicyList>(`/policies${query}`, userId);
}

/** 保单详情 */
export function getPolicy(userId: number, policyId: string): Promise<Policy> {
  return authorizedBusinessRequest<Policy>(
    `/policies/${encodeURIComponent(policyId)}`,
    userId,
  );
}

/* ===== 理赔 ===== */

/** 理赔记录列表，可按保单/状态筛选 */
export function listClaims(
  userId: number,
  filters: { policyId?: string; status?: ClaimStatus | 'all' } = {},
): Promise<ClaimList> {
  const params = new URLSearchParams();
  if (filters.policyId) params.set('policy_id', filters.policyId);
  if (filters.status && filters.status !== 'all') params.set('status', filters.status);
  const query = params.toString();
  return authorizedBusinessRequest<ClaimList>(`/claims${query ? `?${query}` : ''}`, userId);
}

/** 理赔详情 */
export function getClaim(userId: number, claimId: string): Promise<Claim> {
  return authorizedBusinessRequest<Claim>(
    `/claims/${encodeURIComponent(claimId)}`,
    userId,
  );
}

/** 按保单查询理赔指引 */
export function getClaimGuide(userId: number, policyId: string): Promise<ClaimGuide> {
  return authorizedBusinessRequest<ClaimGuide>(
    `/claim-guides/${encodeURIComponent(policyId)}`,
    userId,
  );
}

export function listChatThreads(userId: number): Promise<ChatThread[]> {
  return agentRequest<ChatThread[]>('/chat-threads', userId);
}

export function createChatThread(userId: number, title = '保险咨询'): Promise<ChatThread> {
  return agentRequest<ChatThread>('/chat-threads', userId, {
    method: 'POST',
    body: JSON.stringify({ title }),
  });
}

export function getChatHistory(userId: number, threadId: string): Promise<ChatHistory> {
  return agentRequest<ChatHistory>(`/chat-threads/${threadId}/messages`, userId);
}

export function renameChatThread(
  userId: number,
  threadId: string,
  title: string,
): Promise<ChatThread> {
  return agentRequest<ChatThread>(`/chat-threads/${threadId}`, userId, {
    method: 'PATCH',
    body: JSON.stringify({ title }),
  });
}

export async function deleteChatThread(userId: number, threadId: string): Promise<void> {
  await agentRequest<void>(`/chat-threads/${threadId}`, userId, {
    method: 'DELETE',
  });
}

export interface StreamHandlers {
  onMessage: (chunk: string) => void;
  onAdditionalInfo?: (info: unknown) => void;
  onInterrupt?: (interrupt: PlanInterrupt) => void;
  onError?: (message: string) => void;
}

export async function streamChat(
  userId: number,
  threadId: string,
  input: { message?: string; decision?: Record<string, unknown> },
  handlers: StreamHandlers,
): Promise<void> {
  const response = await fetchWithAuth(`${API_BASE}/chat`, {
    method: 'POST',
    headers: jsonHeaders({ 'x-user-id': String(userId) }),
    body: JSON.stringify({ thread_id: threadId, ...input }),
  });
  if (!response.ok) {
    throw await readError(response, '消息发送失败，请稍后重试');
  }
  if (!response.body) {
    throw new ApiError('浏览器不支持流式响应', response.status);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split(/\r?\n\r?\n/);
    buffer = parts.pop() ?? '';
    parts.forEach((eventText) => handleSseEvent(eventText, handlers));
  }
  if (buffer.trim()) {
    handleSseEvent(buffer, handlers);
  }
}

function handleSseEvent(
  eventText: string,
  handlers: StreamHandlers,
) {
  const lines = eventText.split(/\r?\n/);
  const event = lines.find((line) => line.startsWith('event:'))?.slice(6).trim();
  const data = lines
    .filter((line) => line.startsWith('data:'))
    .map((line) => line.slice(5).trimStart())
    .join('\n');
  if (!data) return;
  if (event === 'message') {
    handlers.onMessage(parseSseMessage(data));
    return;
  }
  if (event === 'interrupt') {
    const interrupt = parseInterrupt(data);
    if (interrupt) handlers.onInterrupt?.(interrupt);
    return;
  }
  if (event === 'additional_info') {
    handlers.onAdditionalInfo?.(parseJsonLike(data) ?? data);
    return;
  }
  // 后端在流里回的错误事件（比如“当前没有待确认的操作”、工具执行失败）
  if (event === 'error') {
    handlers.onError?.(parseSseMessage(data));
  }
}

function parseSseMessage(data: string): string {
  try {
    const value = JSON.parse(data) as unknown;
    return typeof value === 'string' ? value : JSON.stringify(value);
  } catch {
    return data;
  }
}

function parseInterrupt(data: string): PlanInterrupt | null {
  const parsed = parseJsonLike(data);
  const value = Array.isArray(parsed) ? parsed[0] : parsed;
  if (!value || typeof value !== 'object') return null;
  const candidate = value as Partial<PlanInterrupt>;
  if (!('plan' in candidate) || typeof candidate.confirm_info !== 'string') return null;
  return {
    plan: candidate.plan,
    confirm_info: candidate.confirm_info,
    action: Array.isArray(candidate.action)
      ? candidate.action.filter((item): item is 'approve' | 'reject' =>
          item === 'approve' || item === 'reject',
        )
      : ['approve', 'reject'],
  };
}

function parseJsonLike(data: string): unknown {
  try {
    return JSON.parse(data);
  } catch {
    return null;
  }
}
