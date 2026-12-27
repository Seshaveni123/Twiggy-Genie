import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Clock, MapPin, Search, ShieldCheck, Sparkles, Star, UtensilsCrossed } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { getCuisineImage } from '../data/dishImages';
import { formatOpenHours, formatPriceBand, isOpenNowIST, sanitizeDescription } from '../utils/sanitize';
import type { Restaurant } from '../types';

const CITIES = ['', 'Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune'];
const CUISINE_CARDS = [
  { name: 'South Indian', emoji: '🥘' },
  { name: 'North Indian', emoji: '🍛' },
  { name: 'Biryani', emoji: '🍚' },
  { name: 'Chinese', emoji: '🍜' },
  { name: 'Desserts', emoji: '🍰' },
  { name: 'Healthy', emoji: '🥗' },
  { name: 'Seafood', emoji: '🦐' },
  { name: 'Street Food', emoji: '🌮' },
];

export function HomePage() {
  const { user } = useAuth();
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [city, setCity] = useState(user?.city || '');
  const [cuisine, setCuisine] = useState('');
  const [openOnly, setOpenOnly] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .listRestaurants({
        city: city || undefined,
        cuisine: cuisine || undefined,
        is_open: openOnly ? true : undefined,
        limit: 60,
      })
      .then((res) => {
        if (active) {
          setRestaurants(res.items);
          setTotal(res.total);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [city, cuisine, openOnly]);

  const filtered = restaurants.filter(
    (r) =>
      r.name.toLowerCase().includes(search.toLowerCase()) ||
      r.cuisine.toLowerCase().includes(search.toLowerCase()) ||
      r.city.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <div className="bg-[#fffaf5]">
      {/* Hero */}
      <section className="mx-auto max-w-7xl px-4 pb-12 pt-10 sm:px-6 lg:pt-14">
        <div className="grid items-center gap-10 lg:grid-cols-2">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-orange-100 px-3.5 py-1 text-xs font-semibold text-orange-700">
              <Sparkles className="h-3.5 w-3.5" /> AI-Powered Safe Ordering · 6 Cities
            </span>
            <h1 className="mt-4 text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl">
              Your Cravings, <span className="text-orange-500">Our Command.</span>
            </h1>
            <p className="mt-4 max-w-lg text-base text-slate-600 sm:text-lg">
              Tell Twiggy Genie what you feel like eating. It enforces your{' '}
              <span className="font-semibold capitalize text-slate-900">{user?.diet || 'dietary'}</span> preferences,
              excludes allergens, and previews every order before you confirm.
            </p>

            {/* Search bar */}
            <div className="mt-6 flex flex-col gap-2 rounded-2xl border border-orange-200 bg-white p-2 shadow-sm sm:flex-row">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search restaurants or cuisines..."
                  className="w-full rounded-xl py-2.5 pl-9 pr-3 text-sm outline-none"
                />
              </div>
              <select
                value={city}
                onChange={(e) => setCity(e.target.value)}
                className="rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-orange-500"
              >
                {CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c || 'All cities'}
                  </option>
                ))}
              </select>
              <a
                href="#restaurants"
                className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-orange-500 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-orange-600"
              >
                Find Food <ArrowRight className="h-4 w-4" />
              </a>
            </div>

            <div className="mt-6 flex flex-wrap items-center gap-3">
              <a
                href="#restaurants"
                className="rounded-full bg-slate-900 px-6 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
              >
                Explore Restaurants
              </a>
              <Link
                to="/genie"
                className="inline-flex items-center gap-2 rounded-full border border-orange-300 bg-white px-6 py-3 text-sm font-semibold text-orange-600 transition hover:bg-orange-50"
              >
                <Sparkles className="h-4 w-4" /> Meet Your AI Genie
              </Link>
            </div>
          </div>

          <div className="relative">
            <img
              src="https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?auto=format&fit=crop&w=900&q=80"
              alt="Delicious meal showcase"
              className="h-80 w-full rounded-[2rem] object-cover shadow-xl sm:h-[420px]"
            />
            <div className="absolute -left-3 top-6 rounded-2xl bg-white px-4 py-2.5 shadow-lg">
              <p className="text-xs text-slate-500">Avg delivery</p>
              <p className="text-sm font-bold text-slate-900">25–30 mins</p>
            </div>
            <div className="absolute -bottom-4 right-4 flex items-center gap-2 rounded-2xl bg-white px-4 py-2.5 shadow-lg">
              <Star className="h-5 w-5 fill-amber-400 text-amber-400" />
              <div>
                <p className="text-sm font-bold text-slate-900">4.7 Avg</p>
                <p className="text-[11px] text-slate-500">120 Restaurants</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Categories */}
      <section className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
        <div className="mb-5 flex items-center justify-between">
          <h2 className="text-2xl font-bold text-slate-900">Explore Categories</h2>
          {cuisine && (
            <button onClick={() => setCuisine('')} className="text-sm font-semibold text-orange-600 hover:underline">
              Clear filter
            </button>
          )}
        </div>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8">
          {CUISINE_CARDS.map((c) => {
            const active = cuisine === c.name;
            return (
              <button
                key={c.name}
                onClick={() => setCuisine(active ? '' : c.name)}
                className={`flex flex-col items-center rounded-2xl border p-4 text-center transition ${
                  active
                    ? 'border-orange-500 bg-orange-50 shadow-sm'
                    : 'border-orange-100 bg-white hover:-translate-y-0.5 hover:border-orange-300'
                }`}
              >
                <span className="text-2xl">{c.emoji}</span>
                <span className="mt-2 text-xs font-semibold text-slate-800">{c.name}</span>
              </button>
            );
          })}
        </div>
      </section>

      {/* Popular Restaurants */}
      <section id="restaurants" className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">Popular Restaurants</h2>
            <p className="text-sm text-slate-500">
              Showing {filtered.length} of {total} real restaurants from PostgreSQL
            </p>
          </div>
          <label className="flex cursor-pointer items-center gap-2 rounded-full border border-orange-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700">
            <input
              type="checkbox"
              checked={openOnly}
              onChange={(e) => setOpenOnly(e.target.checked)}
              className="h-4 w-4 accent-orange-500"
            />
            Open now only
          </label>
        </div>

        {loading ? (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div key={i} className="h-64 animate-pulse rounded-3xl bg-orange-100/60" />
            ))}
          </div>
        ) : (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map((r) => {
              const openNow = isOpenNowIST(r.open_hours, r.is_open);
              return (
              <Link
                key={r.id}
                to={`/restaurants/${r.id}`}
                className="group overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
              >
                <div className="relative h-44 overflow-hidden">
                  <img
                    src={getCuisineImage(r.cuisine)}
                    alt={`${r.cuisine} dish illustration`}
                    className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
                  />
                  <span
                    className={`absolute right-3 top-3 rounded-full px-3 py-1 text-xs font-semibold shadow ${
                      openNow ? 'bg-white/95 text-emerald-700' : 'bg-slate-900/80 text-white'
                    }`}
                  >
                    {openNow ? 'Open Now' : 'Closed Now'}
                  </span>
                </div>
                <div className="p-5">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-bold text-slate-900 group-hover:text-orange-600">{r.name}</h3>
                      <p className="text-xs font-medium text-orange-600">{r.cuisine}</p>
                    </div>
                    <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2 py-1 text-xs font-bold text-emerald-700">
                      <Star className="h-3.5 w-3.5 fill-emerald-600 text-emerald-600" />
                      {r.rating.toFixed(1)}
                    </span>
                  </div>
                  <p className="mt-2 line-clamp-2 text-xs text-slate-500">
                    {sanitizeDescription(r.description, r.cuisine, r.city)}
                  </p>
                  <p className="mt-2 inline-flex items-center gap-1 text-xs text-slate-500">
                    <Clock className="h-3.5 w-3.5 text-orange-500" /> Hours: {formatOpenHours(r.open_hours)}
                  </p>
                  <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-500">
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5" /> {r.city} · {formatPriceBand(r.price_band)}
                    </span>
                    <span className="inline-flex items-center gap-1 font-semibold text-orange-600">
                      View Menu <ArrowRight className="h-3.5 w-3.5" />
                    </span>
                  </div>
                </div>
              </Link>
              );
            })}
          </div>
        )}
      </section>

      {/* How It Works */}
      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="rounded-[2rem] bg-gradient-to-r from-orange-500 to-amber-500 p-8 text-white sm:p-12">
          <h2 className="text-2xl font-bold sm:text-3xl">How Twiggy Genie Works</h2>
          <div className="mt-6 grid gap-6 md:grid-cols-3">
            {[
              { icon: Sparkles, title: '1. Tell Genie what you crave', desc: 'Chat naturally with multi-turn memory saved in PostgreSQL.' },
              { icon: ShieldCheck, title: '2. Safe Guardrails in Code', desc: 'Diet, allergens, and closed restaurants are always enforced.' },
              { icon: Clock, title: '3. Preview & Confirm', desc: 'Every order gets an expiring confirmation ID before checkout.' },
            ].map(({ icon: Icon, title, desc }) => (
              <div key={title} className="rounded-2xl bg-white/15 p-5 backdrop-blur">
                <Icon className="h-6 w-6 text-white" />
                <h3 className="mt-3 font-bold">{title}</h3>
                <p className="mt-1 text-sm text-orange-50">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-orange-100 bg-white py-8">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-sm text-slate-500 sm:px-6">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <UtensilsCrossed className="h-4 w-4 text-orange-500" /> Twiggy Genie
          </div>
          <div className="flex gap-5">
            <Link to="/genie" className="hover:text-orange-600">Genie AI</Link>
            <Link to="/orders" className="hover:text-orange-600">My Orders</Link>
            <Link to="/profile" className="hover:text-orange-600">Profile</Link>
          </div>
          <p className="text-xs">AI Food Ordering over MCP · Food photos are visual placeholders.</p>
        </div>
      </footer>
    </div>
  );
}
