import type {
  Category,
  Governorate,
  Order,
  OrderInput,
  Paginated,
  PlacedOrders,
  Product,
  ProductImage,
  ProductInput,
  ProductQuery,
  SellerProduct,
  SellerSummary,
  Store,
  StoreInput,
  User,
} from './types';

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000/api').replace(/\/$/, '');
const TOKEN_KEY = 'bayyin-token';

export class ApiError extends Error {
  status: number;
  fields: Record<string, string>;
  constructor(message: string, status: number, fields: Record<string, string> = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

export const getToken = () => {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
};

export const setToken = (token: string | null) => {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* المتصفح مانع التخزين: بنكمل من غير توكن */
  }
};

type Options = {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE';
  body?: unknown;
  params?: Record<string, string | undefined>;
  signal?: AbortSignal;
  headers?: Record<string, string>;
};

function readError(payload: unknown): { message: string; fields: Record<string, string> } {
  const fields: Record<string, string> = {};
  let message = '';
  if (payload && typeof payload === 'object') {
    for (const [key, value] of Object.entries(payload as Record<string, unknown>)) {
      const text = Array.isArray(value) ? value.map(String).join(' ') : String(value);
      if (key === 'detail' || key === 'non_field_errors') message = message || text;
      else {
        fields[key] = text;
        message = message || text;
      }
    }
  } else if (typeof payload === 'string' && payload.trim()) {
    message = payload;
  }
  return { message: message || 'حصلت مشكلة. جرّب تاني.', fields };
}

async function request<T>(path: string, options: Options = {}): Promise<T> {
  const url = new URL(`${BASE_URL}${path}`);
  Object.entries(options.params ?? {}).forEach(([key, value]) => {
    if (value) url.searchParams.set(key, value);
  });

  const headers: Record<string, string> = { Accept: 'application/json', ...options.headers };
  const token = getToken();
  if (token) headers.Authorization = `Token ${token}`;

  let body: string | undefined;
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(options.body);
  }

  let response: Response;
  try {
    response = await fetch(url.toString(), {
      method: options.method ?? 'GET',
      headers,
      body,
      signal: options.signal,
    });
  } catch (error) {
    if ((error as Error).name === 'AbortError') throw error;
    throw new ApiError('مش قادرين نوصل للسيرفر. اتأكد من الاتصال وجرّب تاني.', 0);
  }

  if (response.status === 204) return undefined as T;

  const text = await response.text();
  let payload: unknown = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = text;
    }
  }

  if (!response.ok) {
    const { message, fields } = readError(payload);
    throw new ApiError(message, response.status, fields);
  }
  return payload as T;
}

async function requestForm<T>(path: string, form: FormData): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  const token = getToken();
  if (token) headers.Authorization = `Token ${token}`;

  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, { method: 'POST', headers, body: form });
  } catch {
    throw new ApiError('مش قادرين نوصل للسيرفر. اتأكد من الاتصال وجرّب تاني.', 0);
  }

  const text = await response.text();
  let payload: unknown = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = text;
    }
  }
  if (!response.ok) {
    const { message, fields } = readError(payload);
    throw new ApiError(message, response.status, fields);
  }
  return payload as T;
}

export const api = {
  categories: (signal?: AbortSignal) => request<Category[]>('/categories/', { signal }),

  products: (query: ProductQuery, signal?: AbortSignal) =>
    request<Paginated<Product>>('/products/', {
      signal,
      params: {
        search: query.search ?? '',
        category: query.category ?? '',
        sort: query.sort ?? 'featured',
        in_stock: query.in_stock ? '1' : '',
      },
    }),

  product: (id: string | number, signal?: AbortSignal) => request<Product>(`/products/${id}/`, { signal }),

  stores: (signal?: AbortSignal) => request<Paginated<Store>>('/stores/', { signal }),

  store: (slug: string, signal?: AbortSignal) => request<Store>(`/stores/${slug}/`, { signal }),

  storeProducts: (slug: string, sort: string, signal?: AbortSignal) =>
    request<Paginated<Product>>(`/stores/${slug}/products/`, { signal, params: { sort } }),

  governorates: (signal?: AbortSignal) => request<Governorate[]>('/geo/governorates/', { signal }),

  register: (body: { full_name: string; email: string; phone?: string; password: string; role?: 'customer' | 'seller' }) =>
    request<{ token: string; user: User }>('/auth/register/', { method: 'POST', body }),

  login: (body: { email: string; password: string }) =>
    request<{ token: string; user: User }>('/auth/login/', { method: 'POST', body }),

  logout: () => request<void>('/auth/logout/', { method: 'POST' }),

  me: (signal?: AbortSignal) => request<User>('/auth/me/', { signal }),

  placeOrder: (body: OrderInput, idempotencyKey: string) =>
    request<PlacedOrders>('/orders/place/', {
      method: 'POST',
      body,
      headers: { 'Idempotency-Key': idempotencyKey },
    }),

  orders: (signal?: AbortSignal) => request<Paginated<Order>>('/orders/', { signal }),

  order: (code: string, signal?: AbortSignal) => request<Order>(`/orders/${code}/`, { signal }),

  cancelOrder: (code: string) => request<Order>(`/orders/${code}/cancel/`, { method: 'POST' }),

  // ---------- البائع ----------
  myStore: (signal?: AbortSignal) => request<Store>('/seller/store/', { signal }),

  createStore: (body: StoreInput) => request<Store>('/seller/store/', { method: 'POST', body }),

  updateStore: (body: Partial<StoreInput>) => request<Store>('/seller/store/', { method: 'PATCH', body }),

  uploadStoreLogo: (file: File) => {
    const form = new FormData();
    form.append('logo', file);
    return requestForm<Store>('/seller/store/logo/', form);
  },

  deleteStoreLogo: () => request<Store>('/seller/store/logo/', { method: 'DELETE' }),

  sellerProducts: (signal?: AbortSignal) => request<Paginated<SellerProduct>>('/seller/products/', { signal }),

  sellerProduct: (id: string | number, signal?: AbortSignal) =>
    request<SellerProduct>(`/seller/products/${id}/`, { signal }),

  createProduct: (body: ProductInput) =>
    request<SellerProduct>('/seller/products/', { method: 'POST', body }),

  updateProduct: (id: string | number, body: Partial<ProductInput>) =>
    request<SellerProduct>(`/seller/products/${id}/`, { method: 'PATCH', body }),

  hideProduct: (id: string | number) => request<void>(`/seller/products/${id}/`, { method: 'DELETE' }),

  uploadProductImage: (id: string | number, file: File, isPrimary = false) => {
    const form = new FormData();
    form.append('image', file);
    if (isPrimary) form.append('is_primary', 'true');
    return requestForm<ProductImage>(`/seller/products/${id}/images/`, form);
  },

  setPrimaryImage: (productId: string | number, imageId: number) =>
    request<ProductImage>(`/seller/products/${productId}/images/${imageId}/`, {
      method: 'PATCH',
      body: { is_primary: true },
    }),

  deleteProductImage: (productId: string | number, imageId: number) =>
    request<void>(`/seller/products/${productId}/images/${imageId}/`, { method: 'DELETE' }),

  sellerOrders: (status: string, signal?: AbortSignal) =>
    request<Paginated<Order>>('/seller/orders/', { signal, params: { status } }),

  sellerSetStatus: (code: string, status: string) =>
    request<Order>(`/seller/orders/${code}/status/`, { method: 'POST', body: { status } }),

  sellerSummary: (signal?: AbortSignal) => request<SellerSummary>('/seller/summary/', { signal }),
};

export const formatPrice = (value: string | number) =>
  new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 }).format(Number(value));

const dateTimeFormat = new Intl.DateTimeFormat('ar-EG-u-nu-latn', {
  day: 'numeric',
  month: 'long',
  hour: '2-digit',
  minute: '2-digit',
});

const dateFormat = new Intl.DateTimeFormat('ar-EG-u-nu-latn', { day: 'numeric', month: 'long', year: 'numeric' });

export const formatDateTime = (value: string) => dateTimeFormat.format(new Date(value));
export const formatDate = (value: string) => dateFormat.format(new Date(value));
