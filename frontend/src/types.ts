export type Diet = 'veg' | 'jain' | 'eggetarian' | 'nonveg';

export interface Restaurant {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  description: string;
  lat: number;
  lng: number;
  rating: number;
  open_hours: string;
  is_open: boolean;
  price_band: number;
}

export interface Dish {
  id: string;
  restaurant_id: string;
  name: string;
  veg_type: 'veg' | 'egg' | 'nonveg';
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  price: number;
  prep_minutes: number;
  rating: number;
}

export interface PaginatedResponse<T> {
  total: number;
  limit: number;
  offset: number;
  items: T[];
}

export interface RestaurantMenu {
  restaurant_id: string;
  restaurant_name: string;
  is_open: boolean;
  dish_count: number;
  dishes: Dish[];
}

export interface UserProfile {
  id: string;
  email: string;
  name: string;
  address: string;
  city: string;
  diet: Diet;
  allergens: string[];
  default_budget: number;
}

export interface TokenResponse {
  token: string;
  token_type: string;
  user: UserProfile;
}

export interface CartItem {
  dish_id: string;
  restaurant_id: string;
  dish_name: string;
  unit_price: number;
  quantity: number;
  subtotal: number;
  veg_type: string;
  jain_friendly: boolean;
  allergens: string[];
}

export interface Cart {
  restaurant_id: string | null;
  item_count: number;
  total_amount: number;
  items: CartItem[];
}

export interface OrderPreview {
  confirmation_id: string;
  restaurant_id: string;
  item_count: number;
  total_amount: number;
  estimated_minutes: number;
  expires_at: string;
  requires_extra_confirm: boolean;
  items: CartItem[];
}

export interface OrderItem {
  dish_id: string;
  dish_name: string;
  quantity: number;
  unit_price: number;
}

export interface Order {
  id: string;
  user_id: string;
  restaurant_id: string;
  restaurant_name?: string;
  status: 'PLACED' | 'ACCEPTED' | 'PREPARING' | 'OUT_FOR_DELIVERY' | 'DELIVERED' | 'CANCELLED';
  total_amount: number;
  delivery_address: string;
  estimated_minutes: number;
  confirmation_id: string;
  created_at?: string;
  cancelled_at?: string | null;
  cancel_reason?: string | null;
  can_cancel?: boolean;
  cancel_seconds_remaining?: number;
  items: OrderItem[];
}

export interface ReorderResponse {
  restaurant_id: string;
  restaurant_name: string;
  added_count: number;
  skipped_items: string[];
  cart: Cart;
}

export interface ConversationSummary {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ConversationMessageOut {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  tool_calls: ToolTraceItem[];
  created_at: string;
}

export interface ConversationDetail {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: ConversationMessageOut[];
}

export interface ToolTraceItem {
  tool: string;
  arguments: Record<string, unknown>;
  result: Record<string, unknown>;
}

export interface AgentChatResponse {
  reply: string;
  conversation_id: string;
  tool_calls: ToolTraceItem[];
  used_llm: boolean;
}
