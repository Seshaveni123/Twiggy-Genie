import type {
  AgentChatResponse,
  Cart,
  ConversationDetail,
  ConversationSummary,
  Diet,
  Order,
  OrderPreview,
  PaginatedResponse,
  ReorderResponse,
  Restaurant,
  RestaurantMenu,
  TokenResponse,
  UserProfile,
} from '../types';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const TOKEN_KEY = 'twiggy_genie_token';

export function getStoredToken(): string | null {
  return sessionStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) sessionStorage.setItem(TOKEN_KEY, token);
  else sessionStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401) {
    setStoredToken(null);
  }

  let body: any = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }

  if (!res.ok) {
    const detail = body?.detail || body?.error || `Request failed (${res.status})`;
    throw new ApiError(String(detail), res.status);
  }
  return body as T;
}

export const api = {
  signup: (payload: {
    email: string;
    password: string;
    name: string;
    address: string;
    city: string;
    diet: Diet;
    allergens: string[];
    default_budget: number;
  }) => request<TokenResponse>('/api/auth/signup', { method: 'POST', body: JSON.stringify(payload) }),

  login: (email: string, password: string) =>
    request<TokenResponse>('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),

  logout: () => request<{ status: string }>('/api/auth/logout', { method: 'POST' }),

  getProfile: () => request<UserProfile>('/api/auth/me'),

  updateProfile: (payload: Partial<Pick<UserProfile, 'name' | 'address' | 'city' | 'diet' | 'allergens' | 'default_budget'>>) =>
    request<UserProfile>('/api/auth/me', { method: 'PUT', body: JSON.stringify(payload) }),

  listRestaurants: (params: Record<string, string | number | boolean | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') qs.set(k, String(v));
    });
    return request<PaginatedResponse<Restaurant>>(`/api/restaurants?${qs.toString()}`);
  },

  getRestaurantMenu: (restaurantId: string) =>
    request<RestaurantMenu>(`/api/restaurants/${encodeURIComponent(restaurantId)}/menu`),

  getCart: () => request<Cart>('/api/cart'),

  addToCart: (dish_id: string, quantity = 1) =>
    request<Cart>('/api/cart/items', { method: 'POST', body: JSON.stringify({ dish_id, quantity }) }),

  updateCartItem: (dish_id: string, quantity: number) =>
    request<Cart>(`/api/cart/items/${encodeURIComponent(dish_id)}`, {
      method: 'PATCH',
      body: JSON.stringify({ quantity }),
    }),

  removeCartItem: (dish_id: string) =>
    request<Cart>(`/api/cart/items/${encodeURIComponent(dish_id)}`, { method: 'DELETE' }),

  clearCart: () => request<Cart>('/api/cart', { method: 'DELETE' }),

  previewOrder: () => request<OrderPreview>('/api/orders/preview', { method: 'POST' }),

  placeOrder: (confirmation_id: string, confirmed: boolean, delivery_address?: string) =>
    request<Order>('/api/orders', {
      method: 'POST',
      body: JSON.stringify({ confirmation_id, confirmed, delivery_address }),
    }),

  listOrders: () => request<Order[]>('/api/orders'),

  trackOrder: (orderId: string) => request<Order>(`/api/orders/${encodeURIComponent(orderId)}`),

  cancelOrder: (orderId: string, reason?: string) =>
    request<Order>(`/api/orders/${encodeURIComponent(orderId)}/cancel`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),

  reorder: (orderId: string) =>
    request<ReorderResponse>(`/api/orders/${encodeURIComponent(orderId)}/reorder`, { method: 'POST' }),

  listConversations: () => request<ConversationSummary[]>('/api/agent/conversations'),

  createConversation: () => request<ConversationSummary>('/api/agent/conversations', { method: 'POST' }),

  getConversation: (id: string) =>
    request<ConversationDetail>(`/api/agent/conversations/${encodeURIComponent(id)}`),

  renameConversation: (id: string, title: string) =>
    request<ConversationSummary>(`/api/agent/conversations/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    }),

  deleteConversation: (id: string) =>
    request<{ status: string; id: string }>(`/api/agent/conversations/${encodeURIComponent(id)}`, {
      method: 'DELETE',
    }),

  chatWithGenie: (
    message: string,
    conversation_id?: string | null,
    history: Array<{ role: 'user' | 'assistant'; content: string }> = [],
  ) =>
    request<AgentChatResponse>('/api/agent/chat', {
      method: 'POST',
      body: JSON.stringify({ message, conversation_id: conversation_id || undefined, history }),
    }),
};
