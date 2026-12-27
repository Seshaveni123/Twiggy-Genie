import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Clock, Package, RotateCcw, XCircle } from 'lucide-react';
import { api } from '../api/client';
import type { Order } from '../types';

const STATUS_STYLE: Record<string, string> = {
  PLACED: 'bg-blue-50 text-blue-700',
  ACCEPTED: 'bg-indigo-50 text-indigo-700',
  PREPARING: 'bg-amber-50 text-amber-700',
  OUT_FOR_DELIVERY: 'bg-orange-50 text-orange-700',
  DELIVERED: 'bg-emerald-50 text-emerald-700',
  CANCELLED: 'bg-red-50 text-red-700',
};

function fmtCountdown(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function OrdersPage() {
  const navigate = useNavigate();
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [cancelTarget, setCancelTarget] = useState<Order | null>(null);
  const [cancelReason, setCancelReason] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      setOrders(await api.listOrders());
    } catch (err: any) {
      setError(err.message || 'Failed to load orders');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  // Tick local countdown every second for active cancellation windows
  useEffect(() => {
    const timer = setInterval(() => {
      setOrders((prev) =>
        prev.map((o) => {
          const rem = o.cancel_seconds_remaining || 0;
          if (rem <= 0) return o;
          const next = rem - 1;
          return { ...o, cancel_seconds_remaining: next, can_cancel: next > 0 && !['OUT_FOR_DELIVERY', 'DELIVERED', 'CANCELLED'].includes(o.status) };
        }),
      );
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const confirmCancel = async () => {
    if (!cancelTarget) return;
    setError('');
    try {
      await api.cancelOrder(cancelTarget.id, cancelReason || 'Cancelled by user');
      setCancelTarget(null);
      setCancelReason('');
      setNotice('Order cancelled successfully.');
      await load();
    } catch (err: any) {
      setError(err.message || 'Could not cancel order');
      setCancelTarget(null);
    }
  };

  const handleReorder = async (orderId: string) => {
    setError('');
    try {
      const res = await api.reorder(orderId);
      if (res.skipped_items.length > 0) {
        setNotice(`Added ${res.added_count} item(s). Skipped: ${res.skipped_items.join(', ')}`);
      }
      navigate('/cart');
    } catch (err: any) {
      setError(err.message || 'Could not reorder this order');
    }
  };

  const active = orders.filter((o) => !['DELIVERED', 'CANCELLED'].includes(o.status));
  const completed = orders.filter((o) => o.status === 'DELIVERED');
  const cancelled = orders.filter((o) => o.status === 'CANCELLED');

  const renderGroup = (title: string, list: Order[]) => {
    if (list.length === 0) return null;
    return (
      <section className="mb-8">
        <h2 className="mb-3 text-lg font-bold text-slate-900">
          {title} <span className="text-sm font-normal text-slate-400">({list.length})</span>
        </h2>
        <div className="space-y-4">
          {list.map((order) => (
            <div key={order.id} className="rounded-3xl border border-orange-100 bg-white p-5 shadow-sm sm:p-6">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h3 className="font-bold text-slate-900">{order.restaurant_name || order.restaurant_id}</h3>
                  <p className="font-mono text-xs text-slate-500">
                    {order.id} · ETA ~{order.estimated_minutes} mins
                  </p>
                  <p className="mt-0.5 text-xs text-slate-500">{order.delivery_address}</p>
                </div>
                <span className={`rounded-full px-3 py-1 text-xs font-semibold ${STATUS_STYLE[order.status] || 'bg-slate-100 text-slate-700'}`}>
                  {order.status.replace(/_/g, ' ')}
                </span>
              </div>

              <div className="mt-3 space-y-1 border-t border-slate-100 pt-3 text-sm text-slate-700">
                {order.items.map((item, i) => (
                  <div key={i} className="flex justify-between">
                    <span>
                      {item.dish_name} × {item.quantity}
                    </span>
                    <span>₹{item.unit_price * item.quantity}</span>
                  </div>
                ))}
              </div>

              {order.cancel_reason && (
                <p className="mt-2 rounded-xl bg-red-50 px-3 py-1.5 text-xs text-red-700">
                  Cancellation reason: {order.cancel_reason}
                </p>
              )}

              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
                <span className="text-base font-bold text-slate-900">Total: ₹{order.total_amount}</span>
                <div className="flex flex-wrap items-center gap-2">
                  {order.can_cancel && (order.cancel_seconds_remaining || 0) > 0 && (
                    <button
                      onClick={() => setCancelTarget(order)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs font-semibold text-red-700 hover:bg-red-100"
                    >
                      <Clock className="h-3.5 w-3.5" />
                      Cancel ({fmtCountdown(order.cancel_seconds_remaining || 0)})
                    </button>
                  )}
                  <button
                    onClick={() => handleReorder(order.id)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-orange-500 px-4 py-2 text-xs font-semibold text-white hover:bg-orange-600"
                  >
                    <RotateCcw className="h-3.5 w-3.5" /> Reorder
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>
    );
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-bold text-slate-900">Your Order History</h1>

      {notice && <div className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</div>}
      {error && <div className="mb-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      {loading ? (
        <div className="h-36 animate-pulse rounded-3xl bg-orange-100/60" />
      ) : orders.length === 0 ? (
        <div className="rounded-3xl border border-orange-100 bg-white p-12 text-center shadow-sm">
          <Package className="mx-auto mb-3 h-10 w-10 text-slate-300" />
          <p className="font-semibold text-slate-800">No orders yet</p>
          <p className="mt-1 text-sm text-slate-500">Your active, completed, and cancelled orders will appear here.</p>
        </div>
      ) : (
        <>
          {renderGroup('Active Orders', active)}
          {renderGroup('Completed Orders', completed)}
          {renderGroup('Cancelled Orders', cancelled)}
        </>
      )}

      {cancelTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-3xl bg-white p-6 shadow-xl">
            <div className="flex items-center gap-2 text-red-600">
              <XCircle className="h-5 w-5" />
              <h3 className="text-lg font-bold text-slate-900">Cancel order?</h3>
            </div>
            <p className="mt-2 text-sm text-slate-600">
              Order <span className="font-mono font-semibold">{cancelTarget.id}</span> is within its 15-minute cancellation window.
            </p>
            <input
              value={cancelReason}
              onChange={(e) => setCancelReason(e.target.value)}
              placeholder="Optional reason (e.g., ordered wrong item)"
              className="mt-4 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-orange-500"
            />
            <div className="mt-5 flex justify-end gap-2">
              <button
                onClick={() => setCancelTarget(null)}
                className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Keep order
              </button>
              <button
                onClick={confirmCancel}
                className="rounded-xl bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700"
              >
                Confirm cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
