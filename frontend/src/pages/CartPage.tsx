import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Minus, Plus, ShoppingBag, Trash2 } from 'lucide-react';
import { api } from '../api/client';
import type { Cart } from '../types';

export function CartPage() {
  const navigate = useNavigate();
  const [cart, setCart] = useState<Cart | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      setCart(await api.getCart());
    } catch (err: any) {
      setError(err.message || 'Failed to load cart');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const updateQty = async (dishId: string, quantity: number) => {
    try {
      if (quantity <= 0) setCart(await api.removeCartItem(dishId));
      else setCart(await api.updateCartItem(dishId, quantity));
    } catch (err: any) {
      setError(err.message);
    }
  };

  const clear = async () => {
    try {
      setCart(await api.clearCart());
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-10">
        <div className="h-40 animate-pulse rounded-2xl bg-slate-200" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">Your Cart</h1>
        {cart && cart.items.length > 0 && (
          <button onClick={clear} className="text-sm font-medium text-red-600 hover:underline">
            Clear cart
          </button>
        )}
      </div>

      {error && <div className="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      {!cart || cart.items.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-12 text-center shadow-sm">
          <ShoppingBag className="mx-auto mb-3 h-10 w-10 text-slate-300" />
          <p className="font-semibold text-slate-800">Your cart is empty</p>
          <p className="mt-1 text-sm text-slate-500">Explore restaurants or ask Genie AI for recommendations.</p>
          <Link to="/" className="mt-5 inline-block rounded-xl bg-orange-500 px-5 py-2.5 text-sm font-semibold text-white hover:bg-orange-600">
            Browse Restaurants
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="divide-y divide-slate-100 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            {cart.items.map((item) => (
              <div key={item.dish_id} className="flex items-center justify-between gap-4 py-3 first:pt-0 last:pb-0">
                <div>
                  <h3 className="font-semibold text-slate-900">{item.dish_name}</h3>
                  <p className="text-xs text-slate-500">₹{item.unit_price} each</p>
                </div>
                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-2 rounded-xl border border-slate-200 px-2 py-1">
                    <button onClick={() => updateQty(item.dish_id, item.quantity - 1)} className="p-1 text-slate-600 hover:text-orange-600">
                      <Minus className="h-3.5 w-3.5" />
                    </button>
                    <span className="w-5 text-center text-sm font-semibold">{item.quantity}</span>
                    <button onClick={() => updateQty(item.dish_id, item.quantity + 1)} className="p-1 text-slate-600 hover:text-orange-600">
                      <Plus className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <span className="w-16 text-right text-sm font-bold text-slate-900">₹{item.subtotal}</span>
                  <button onClick={() => updateQty(item.dish_id, 0)} className="p-1 text-slate-400 hover:text-red-600">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between text-base font-bold text-slate-900">
              <span>Total ({cart.item_count} items)</span>
              <span>₹{cart.total_amount}</span>
            </div>
            <button
              onClick={() => navigate('/checkout')}
              className="mt-4 w-full rounded-xl bg-orange-500 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-orange-600"
            >
              Proceed to Preview & Checkout
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
