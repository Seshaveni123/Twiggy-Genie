import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, Clock } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { OrderPreview } from '../types';

export function CheckoutPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [preview, setPreview] = useState<OrderPreview | null>(null);
  const [address, setAddress] = useState(user?.address || '');
  const [confirmed, setConfirmed] = useState(false);
  const [extraConfirmed, setExtraConfirmed] = useState(false);
  const [loading, setLoading] = useState(true);
  const [placing, setPlacing] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .previewOrder()
      .then(setPreview)
      .catch((err: any) => setError(err.message || 'Could not preview order'))
      .finally(() => setLoading(false));
  }, []);

  const canPlace = preview && confirmed && (!preview.requires_extra_confirm || extraConfirmed);

  const handlePlace = async () => {
    if (!preview || !canPlace) return;
    setPlacing(true);
    setError('');
    try {
      await api.placeOrder(preview.confirmation_id, true, address);
      navigate('/orders');
    } catch (err: any) {
      setError(err.message || 'Failed to place order');
    } finally {
      setPlacing(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-10">
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-bold text-slate-900">Order Preview & Confirmation</h1>

      {error && <div className="mb-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>}

      {preview && (
        <div className="space-y-5 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span className="font-mono font-semibold text-slate-700">ID: {preview.confirmation_id}</span>
            <span className="inline-flex items-center gap-1 font-medium text-emerald-700">
              <Clock className="h-3.5 w-3.5" /> ETA ~{preview.estimated_minutes} mins
            </span>
          </div>

          <div className="divide-y divide-slate-100 border-y border-slate-100 py-2">
            {preview.items.map((item) => (
              <div key={item.dish_id} className="flex justify-between py-2 text-sm">
                <span>
                  {item.dish_name} × {item.quantity}
                </span>
                <span className="font-semibold">₹{item.subtotal}</span>
              </div>
            ))}
          </div>

          <div className="flex items-center justify-between text-lg font-bold text-slate-900">
            <span>Total</span>
            <span>₹{preview.total_amount}</span>
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Delivery address</label>
            <input
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-orange-500"
            />
          </div>

          {preview.requires_extra_confirm && (
            <div className="rounded-2xl border border-amber-300 bg-amber-50 p-4">
              <div className="flex items-center gap-2 text-sm font-semibold text-amber-800">
                <AlertTriangle className="h-4 w-4" /> High-value order (above ₹2,000)
              </div>
              <label className="mt-2 flex cursor-pointer items-center gap-2 text-sm text-amber-900">
                <input
                  type="checkbox"
                  checked={extraConfirmed}
                  onChange={(e) => setExtraConfirmed(e.target.checked)}
                  className="h-4 w-4 accent-amber-600"
                />
                I explicitly confirm this high-value order total of ₹{preview.total_amount}.
              </label>
            </div>
          )}

          <label className="flex cursor-pointer items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => setConfirmed(e.target.checked)}
              className="h-4 w-4 accent-orange-500"
            />
            I have reviewed the items and total and confirm placing this order.
          </label>

          <button
            onClick={handlePlace}
            disabled={!canPlace || placing}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-orange-500 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-orange-600 disabled:bg-slate-300"
          >
            <CheckCircle2 className="h-4 w-4" />
            {placing ? 'Placing order...' : `Place Order (₹${preview.total_amount})`}
          </button>
        </div>
      )}
    </div>
  );
}
