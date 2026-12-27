import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Clock,
  Mic,
  ShieldCheck,
  Sparkles,
  Star,
  Users,
  UtensilsCrossed,
} from 'lucide-react';
import { getCuisineImage, getDishImage } from '../data/dishImages';

const CRAVINGS = [
  { name: 'South Indian', tag: 'Crispy & Savoury' },
  { name: 'North Indian', tag: 'Rich & Creamy' },
  { name: 'Biryani', tag: 'Aromatic & Spiced' },
  { name: 'Chinese', tag: 'Wok-Tossed Heat' },
  { name: 'Desserts', tag: 'Sweet Indulgence' },
  { name: 'Street Food', tag: 'Bold & Tangy' },
];

const TRENDING_DISHES = [
  { name: 'Masala Dosa', price: 180, rating: 4.6, restaurant: 'Chaat Hub 1', prep: '20 min' },
  { name: 'Paneer Butter Masala', price: 290, rating: 4.7, restaurant: 'Royal Corner 4', prep: '22 min' },
  { name: 'Veg Dum Biryani', price: 240, rating: 4.5, restaurant: 'Biryani Corner 118', prep: '25 min' },
  { name: 'Gulab Jamun', price: 120, rating: 4.8, restaurant: 'Sweet Co 111', prep: '10 min' },
];

const FEATURES = [
  { icon: Sparkles, title: 'Smart AI Recommendations', desc: 'Suggestions tuned to time of day, city, and live weather.' },
  { icon: Mic, title: 'Voice Ordering', desc: 'Speak naturally in English or Hinglish with instant editable transcripts.' },
  { icon: Users, title: 'Group Ordering', desc: 'Share a secure link so friends add their own dishes to one cart.' },
  { icon: ShieldCheck, title: 'Dietary Preferences', desc: 'Strict Veg, Jain, Eggetarian, and allergen exclusions enforced in code.' },
  { icon: Clock, title: 'Real-time Order Tracking', desc: 'Follow PLACED → DELIVERED with a 15-minute cancellation window.' },
];

export function LandingPage() {
  return (
    <div className="bg-slate-950 text-white">
      {/* Cinematic Full-Screen Hero */}
      <section className="relative flex min-h-[92vh] items-center overflow-hidden">
        <video
          autoPlay
          muted
          loop
          playsInline
          poster={getDishImage('Hyderabadi Chicken Biryani')}
          className="absolute inset-0 h-full w-full scale-105 object-cover"
        >
          <source
            src="https://videos.pexels.com/video-files/3196001/3196001-hd_1920_1080_25fps.mp4"
            type="video/mp4"
          />
          <source
            src="https://assets.mixkit.co/videos/43934/43934-720.mp4"
            type="video/mp4"
          />
        </video>
        <div className="absolute inset-0 bg-gradient-to-r from-black/80 via-black/60 to-black/35" />

        <div className="relative z-10 mx-auto w-full max-w-7xl px-4 py-16 sm:px-6">
          <div className="max-w-2xl text-left">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-orange-400/40 bg-orange-500/20 px-4 py-1.5 text-xs font-semibold text-orange-200 backdrop-blur">
              <Sparkles className="h-3.5 w-3.5" /> AI-Powered Food Delivery · 6 Cities
            </span>
            <h1 className="mt-5 text-4xl font-extrabold leading-tight tracking-tight text-white sm:text-6xl lg:text-7xl">
              Good Food. Great Mood. <span className="text-orange-400">Delivered.</span>
            </h1>
            <p className="mt-5 max-w-2xl text-base text-slate-200 sm:text-lg">
              Discover incredible restaurants, explore delicious dishes and let your AI food genie find your next favourite meal.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <a
                href="#trending"
                className="rounded-full bg-orange-500 px-8 py-3.5 text-sm font-semibold text-white shadow-lg shadow-orange-500/30 transition hover:-translate-y-0.5 hover:bg-orange-600"
              >
                Explore Delicious Food
              </a>
              <Link
                to="/signup"
                className="inline-flex items-center gap-2 rounded-full border border-white/30 bg-white/10 px-8 py-3.5 text-sm font-semibold text-white backdrop-blur transition hover:-translate-y-0.5 hover:bg-white/20"
              >
                Meet Your AI Genie <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Section A: Explore Your Cravings */}
      <section className="bg-[#fffaf5] py-20 text-slate-900">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="mb-10 text-center">
            <h2 className="text-3xl font-extrabold sm:text-4xl">Explore Your Cravings</h2>
            <p className="mt-2 text-sm text-slate-500">120 curated restaurants across 6 vibrant food cities</p>
          </div>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {CRAVINGS.map((c) => (
              <div
                key={c.name}
                className="group relative h-56 overflow-hidden rounded-3xl shadow-md transition hover:-translate-y-1 hover:shadow-xl"
              >
                <img
                  src={getCuisineImage(c.name)}
                  alt={c.name}
                  loading="lazy"
                  className="h-full w-full object-cover transition duration-500 group-hover:scale-110"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/25 to-transparent" />
                <div className="absolute bottom-5 left-5 text-white">
                  <p className="text-xs font-medium text-orange-300">{c.tag}</p>
                  <h3 className="text-xl font-bold">{c.name}</h3>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section B: Trending Dishes */}
      <section id="trending" className="bg-white py-20 text-slate-900">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 className="text-3xl font-extrabold sm:text-4xl">Trending Dishes</h2>
              <p className="mt-1 text-sm text-slate-500">Authentic flavours with matched photography</p>
            </div>
            <Link to="/signup" className="inline-flex items-center gap-1 text-sm font-semibold text-orange-600 hover:underline">
              Sign up to order <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {TRENDING_DISHES.map((d) => (
              <div
                key={d.name}
                className="group overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
              >
                <div className="h-48 overflow-hidden">
                  <img
                    src={getDishImage(d.name)}
                    alt={d.name}
                    loading="lazy"
                    className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
                  />
                </div>
                <div className="p-4">
                  <h3 className="text-base font-bold text-slate-900">{d.name}</h3>
                  <p className="mt-1 text-lg font-extrabold text-orange-600">₹{d.price}</p>
                  <div className="mt-2 flex items-center gap-2 text-xs text-slate-600">
                    <span className="inline-flex items-center gap-1 font-semibold">
                      <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" /> {d.rating}
                    </span>
                    <span>·</span>
                    <span>{d.restaurant}</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-400">{d.prep}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section C: How Twiggy Genie Works */}
      <section id="how-it-works" className="bg-[#fffaf5] py-20 text-slate-900">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <h2 className="text-center text-3xl font-extrabold sm:text-4xl">How Twiggy Genie Works</h2>
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {[
              { step: '01', title: 'Tell Genie what you’re craving', desc: 'Type or speak in English or Hinglish with your budget and mood.' },
              { step: '02', title: 'Personalized safe recommendations', desc: 'Diet, allergens, and closed restaurants are filtered automatically.' },
              { step: '03', title: 'Confirm and enjoy your order', desc: 'Review your cart and ETA, confirm explicitly, and track live.' },
            ].map((s) => (
              <div key={s.step} className="rounded-3xl border border-orange-100 bg-white p-8 shadow-sm transition hover:-translate-y-1 hover:shadow-md">
                <span className="text-4xl font-extrabold text-orange-200">{s.step}</span>
                <h3 className="mt-3 text-lg font-bold text-slate-900">{s.title}</h3>
                <p className="mt-2 text-sm text-slate-600">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section D: Meet Your AI Food Genie */}
      <section className="bg-slate-900 py-20 text-white">
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-4 sm:px-6 lg:grid-cols-2">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-orange-500/20 px-3.5 py-1 text-xs font-semibold text-orange-300">
              <Sparkles className="h-3.5 w-3.5" /> Powered by Gemini AI + MCP
            </span>
            <h2 className="mt-4 text-3xl font-extrabold sm:text-4xl">Meet Your AI Food Genie</h2>
            <p className="mt-4 text-slate-300">
              Order by typing or speaking in English &amp; Hinglish. Genie remembers your conversations, respects every dietary rule, and never places an order without your explicit approval.
            </p>
            <Link
              to="/signup"
              className="mt-7 inline-flex items-center gap-2 rounded-full bg-orange-500 px-7 py-3.5 text-sm font-semibold text-white shadow-lg transition hover:bg-orange-600"
            >
              Chat With Your Genie <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="rounded-3xl border border-white/10 bg-white/5 p-6 backdrop-blur">
            <div className="space-y-3 text-sm">
              <div className="ml-auto max-w-[85%] rounded-2xl bg-orange-500 px-4 py-2.5 text-white">
                &ldquo;Mujhe kuch spicy veg order karna hai under ₹300, no peanuts.&rdquo;
              </div>
              <div className="max-w-[90%] rounded-2xl bg-white/10 px-4 py-3 text-slate-100">
                &ldquo;Bilkul! I found 2 peanut-free spicy veg dishes at Chaat Hub 1. Would you like to preview your cart before confirming?&rdquo;
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Section E: Why Choose Twiggy Genie? */}
      <section className="bg-white py-20 text-slate-900">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <h2 className="text-center text-3xl font-extrabold sm:text-4xl">Why Choose Twiggy Genie?</h2>
          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-5">
            {FEATURES.map(({ icon: Icon, title, desc }) => (
              <div key={title} className="rounded-2xl border border-orange-100 bg-[#fffaf5] p-5 transition hover:-translate-y-0.5 hover:shadow-md">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-orange-500 text-white">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-3 text-sm font-bold text-slate-900">{title}</h3>
                <p className="mt-1.5 text-xs text-slate-600">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section F: Food Experience Banner */}
      <section className="relative overflow-hidden py-24 text-center text-white">
        <img
          src={getDishImage('Veg Thali (Coastal)')}
          alt="Food experience banner"
          className="absolute inset-0 h-full w-full object-cover"
        />
        <div className="absolute inset-0 bg-black/70" />
        <div className="relative z-10 mx-auto max-w-3xl px-4">
          <h2 className="text-3xl font-extrabold sm:text-4xl">
            Your Next Favourite Meal Is Just One Conversation Away.
          </h2>
          <Link
            to="/signup"
            className="mt-7 inline-flex items-center gap-2 rounded-full bg-orange-500 px-8 py-3.5 text-sm font-semibold text-white shadow-lg transition hover:bg-orange-600"
          >
            Get Started Free <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      {/* Section G: Footer */}
      <footer className="border-t border-slate-800 bg-slate-950 py-10 text-slate-400">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-sm sm:px-6">
          <div className="flex items-center gap-2 font-bold text-white">
            <UtensilsCrossed className="h-4 w-4 text-orange-400" /> Twiggy Genie
          </div>
          <div className="flex flex-wrap gap-6">
            <a href="#trending" className="hover:text-orange-400">Explore Food</a>
            <a href="#how-it-works" className="hover:text-orange-400">About</a>
            <Link to="/login" className="hover:text-orange-400">Log In</Link>
            <Link to="/signup" className="hover:text-orange-400">Sign Up</Link>
          </div>
          <p className="text-xs">© 2026 Twiggy Genie. All rights reserved.</p>
        </div>
      </footer>
    </div>
  );
}
