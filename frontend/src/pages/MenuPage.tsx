import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { api } from '../api/client';
import { FoodCard } from '../components/FoodCard';
import type { Dish, RestaurantMenu } from '../types';

export function MenuPage() {
  const { id } = useParams<{ id: string }>();
  const [menu, setMenu] = useState<RestaurantMenu | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [toast, setToast] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [addingId, setAddingId] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    api
      .getRestaurantMenu(id)
      .then(setMenu)
      .catch((err: any) => setError(err.message || 'Failed to load menu'))
      .finally(() => setLoading(false));
  }, [id]);

  const handleAdd = async (dish: Dish) => {
    setAddingId(dish.id);
    setToast(null);
    try {
      await api.addToCart(dish.id, 1);
      setToast({ type: 'ok', text: `Added ${dish.name} to your cart.` });
    } catch (err: any) {
      setToast({ type: 'err', text: err.message || 'Could not add dish to cart.' });
    } finally {
      setAddingId(null);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10">
        <div className="h-24 animate-pulse rounded-2xl bg-orange-100/60" />
      </div>
    );
  }

  if (error || !menu) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10">
        <div className="rounded-xl bg-red-50 p-4 text-sm text-red-700">{error || 'Menu not found'}</div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <Link to="/" className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-orange-600">
        <ArrowLeft className="h-4 w-4" /> Back to restaurants
      </Link>

      <div className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-orange-100 bg-white p-6 shadow-sm">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{menu.restaurant_name}</h1>
          <p className="mt-1 text-sm text-slate-500">{menu.dish_count} dishes available</p>
        </div>
        <div className="flex items-center gap-3">
          <span
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              menu.is_open ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-700'
            }`}
          >
            {menu.is_open ? 'Open now' : 'Closed (cannot accept orders)'}
          </span>
          <Link to="/cart" className="rounded-xl bg-orange-500 px-4 py-2 text-sm font-semibold text-white hover:bg-orange-600">
            View Cart
          </Link>
        </div>
      </div>

      {toast && (
        <div
          className={`mb-4 rounded-xl border px-4 py-3 text-sm ${
            toast.type === 'ok'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-red-200 bg-red-50 text-red-700'
          }`}
        >
          {toast.text}
        </div>
      )}

      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {menu.dishes.map((dish) => (
          <FoodCard
            key={dish.id}
            dish={dish}
            restaurantName={menu.restaurant_name}
            disabled={!menu.is_open}
            adding={addingId === dish.id}
            onAdd={handleAdd}
          />
        ))}
      </div>
    </div>
  );
}
