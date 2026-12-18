export type Category = { id: number; name: string; slug: string; position: number };

export type StoreMini = {
  id: number;
  name: string;
  slug: string;
  city: string;
  city_label: string;
  rating_average: string;
  rating_count: number;
};

export type Store = {
  id: number;
  name: string;
  slug: string;
  seller_type: string;
  seller_type_label: string;
  city: string;
  city_label: string;
  description: string;
  phone: string;
  logo_url: string | null;
  owner_name: string;
  rating_average: string;
  rating_count: number;
  products_count: number;
  categories: Category[];
  min_final_price: string | null;
  max_final_price: string | null;
  created_at: string;
};

export type ProductImage = {
  id: number;
  url: string;
  thumb_url: string;
  alt_text: string;
  position: number;
  is_primary: boolean;
  width: number;
  height: number;
};

export type ProductColor = { id: number; name: string; position: number };

export type Product = {
  id: number;
  name: string;
  slug: string;
  description: string;
  price: string;
  shipping_price: string;
  final_price: string;
  stock: number;
  in_stock: boolean;
  low_stock: boolean;
  store: StoreMini;
  category: Category;
  images: ProductImage[];
  colors: ProductColor[];
  primary_image: ProductImage | null;
  images_count: number;
  created_at: string;
};

export type Paginated<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

export type ProductQuery = {
  search?: string;
  category?: string;
  sort?: 'featured' | 'price_low' | 'price_high' | 'newest';
  in_stock?: boolean;
};

export type Governorate = { value: string; label: string };

export type User = {
  id: number;
  email: string;
  full_name: string;
  phone: string;
  role: 'customer' | 'seller';
  has_store: boolean;
  date_joined: string;
};

export type OrderStatus = 'new' | 'confirmed' | 'preparing' | 'shipped' | 'delivered' | 'cancelled';

export type OrderItem = {
  id: number;
  product: number;
  product_slug: string;
  product_name: string;
  color: string;
  unit_price: string;
  shipping_price: string;
  quantity: number;
  line_total: string;
};

export type OrderHistoryEntry = {
  id: number;
  from_status: string;
  from_label: string;
  to_status: OrderStatus;
  to_label: string;
  note: string;
  created_at: string;
};

export type Order = {
  code: string;
  status: OrderStatus;
  status_label: string;
  next_statuses: { value: OrderStatus; label: string }[];
  payment_method: string;
  payment_method_label: string;
  payment_status: string;
  payment_status_label: string;
  store: Store;
  customer: { id: number; full_name: string; phone: string };
  shipping_name: string;
  shipping_phone: string;
  city: string;
  city_label: string;
  address: string;
  notes: string;
  items_subtotal: string;
  shipping_total: string;
  total: string;
  items_count: number;
  items: OrderItem[];
  history: OrderHistoryEntry[];
  created_at: string;
  updated_at: string;
};

export type PlacedOrders = { orders: Order[]; reused: boolean };

export type OrderInput = {
  items: { product_id: number; quantity: number; color: string }[];
  shipping_name: string;
  shipping_phone: string;
  city: string;
  address: string;
  notes: string;
  payment_method: 'cod';
};

export type SellerProduct = {
  id: number;
  name: string;
  category: number;
  category_name: string;
  description: string;
  price: string;
  shipping_price: string;
  final_price: string;
  stock: number;
  in_stock: boolean;
  is_active: boolean;
  color_names: string[];
  images: ProductImage[];
  primary_image: ProductImage | null;
};

export type ProductInput = {
  name: string;
  category: number;
  description: string;
  price: string;
  shipping_price: string;
  stock: number;
  is_active: boolean;
  colors: string[];
};

export type StoreInput = {
  name: string;
  seller_type: 'individual' | 'shop';
  city: string;
  description: string;
  phone: string;
  is_active?: boolean;
};

export type SellerSummary = {
  store: { id: number; name: string; slug: string };
  money: { sales_total: string; month_sales_total: string; pending_total: string; note: string };
  orders: {
    total: number;
    new: number;
    in_progress: number;
    delivered: number;
    cancelled: number;
    month_total: number;
    by_status: { value: OrderStatus; label: string; count: number }[];
  };
  products: {
    total: number;
    out_of_stock: number;
    low_stock: { id: number; name: string; stock: number; thumb_url: string | null }[];
  };
  recent_orders: {
    code: string;
    customer_name: string;
    items_count: number;
    total: string;
    status: OrderStatus;
    status_label: string;
    created_at: string;
  }[];
};
