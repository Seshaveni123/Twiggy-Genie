import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, Package, ShoppingBag, Sparkles, User as UserIcon, UtensilsCrossed } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  const linkClass = (active: boolean) =>
    `flex items-center gap-1.5 rounded-full px-3.5 py-2 text-sm font-medium transition ${
      active
        ? 'bg-orange-500 text-white shadow-sm'
        : 'text-slate-600 hover:bg-orange-50 hover:text-orange-600'
    }`;

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link to={user ? '/home' : '/'} className="flex items-center gap-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-orange-500 to-amber-500 text-white shadow">
            <Sparkles className="h-5 w-5" />
          </span>
          <span className="text-lg font-bold tracking-tight text-slate-900">
            Twiggy <span className="text-orange-500">Genie</span>
          </span>
        </Link>

        {user ? (
          <nav className="flex items-center gap-1 sm:gap-2">
            <Link to="/home" className={linkClass(pathname === '/home')}>
              <UtensilsCrossed className="h-4 w-4" />
              <span className="hidden sm:inline">Explore</span>
            </Link>
            <Link to="/genie" className={linkClass(pathname === '/genie')}>
              <Sparkles className="h-4 w-4" />
              <span className="hidden sm:inline">Genie AI</span>
            </Link>
            <Link to="/cart" className={linkClass(pathname === '/cart' || pathname === '/checkout')}>
              <ShoppingBag className="h-4 w-4" />
              <span className="hidden sm:inline">Cart</span>
            </Link>
            <Link to="/orders" className={linkClass(pathname === '/orders')}>
              <Package className="h-4 w-4" />
              <span className="hidden sm:inline">Orders</span>
            </Link>
            <Link to="/profile" className={linkClass(pathname === '/profile')}>
              <UserIcon className="h-4 w-4" />
              <span className="hidden md:inline">{user.name.split(' ')[0]}</span>
            </Link>
            <button
              onClick={handleLogout}
              title="Log out"
              className="ml-1 flex items-center gap-1 rounded-full p-2 text-slate-500 transition hover:bg-red-50 hover:text-red-600"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </nav>
        ) : (
          <div className="flex items-center gap-1 sm:gap-2">
            <a href="/#how-it-works" className="hidden rounded-full px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 sm:inline">
              How It Works
            </a>
            <Link to="/login" className="rounded-full px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100">
              Log In
            </Link>
            <Link
              to="/signup"
              className="rounded-full bg-orange-500 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-orange-600"
            >
              Sign Up
            </Link>
          </div>
        )}
      </div>
    </header>
  );
}
