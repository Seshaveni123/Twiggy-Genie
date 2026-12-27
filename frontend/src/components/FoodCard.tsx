import { Clock, Plus, Star } from 'lucide-react';
import { getDishImage } from '../data/dishImages';
import type { Dish } from '../types';
import { DietBadge } from './DietBadge';

interface FoodCardProps {
  dish: Dish;
  restaurantName: string;
  disabled?: boolean;
  adding?: boolean;
  onAdd?: (dish: Dish) => void;
}

/**
 * Exact card layout required:
 * 1. Food picture at the top
 * 2. Dish name directly below the picture
 * 3. Price directly below the dish name
 * 4. Rating | Veg / Egg / Non-Veg / Jain badge
 * 5. Restaurant name
 * 6. Preparation time
 * 7. Add to Cart button
 */
export function FoodCard({ dish, restaurantName, disabled, adding, onAdd }: FoodCardProps) {
  return (
    <div className="group flex h-full flex-col overflow-hidden rounded-3xl border border-orange-100 bg-white shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
      {/* 1. Food picture at the top */}
      <div className="relative h-44 w-full shrink-0 overflow-hidden bg-orange-50">
        <img
          src={getDishImage(dish.name)}
          alt={dish.name}
          loading="lazy"
          className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
        />
      </div>

      <div className="flex flex-1 flex-col p-4">
        {/* 2. Dish name directly below the picture */}
        <h3 className="text-base font-bold leading-snug text-slate-900">{dish.name}</h3>

        {/* 3. Price directly below the dish name */}
        <p className="mt-1 text-lg font-extrabold text-orange-600">₹{dish.price}</p>

        {/* 4. Rating | Veg / Egg / Non-Veg / Jain badge */}
        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
          <span className="inline-flex items-center gap-1 font-semibold text-slate-700">
            <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
            {dish.rating.toFixed(1)}
          </span>
          <span className="text-slate-300">|</span>
          <DietBadge vegType={dish.veg_type} jainFriendly={dish.jain_friendly} />
        </div>

        {/* 5. Restaurant name */}
        <p className="mt-2 text-xs font-medium text-slate-600">{restaurantName}</p>

        {/* 6. Preparation time */}
        <p className="mt-1 inline-flex items-center gap-1 text-xs text-slate-500">
          <Clock className="h-3.5 w-3.5" /> {dish.prep_minutes} min
        </p>

        {dish.allergens && dish.allergens.length > 0 && (
          <p className="mt-1.5 text-[11px] text-red-600">Allergens: {dish.allergens.join(', ')}</p>
        )}

        {/* 7. Add to Cart button */}
        <div className="mt-auto pt-4">
          <button
            type="button"
            onClick={() => onAdd?.(dish)}
            disabled={disabled || adding}
            className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-orange-500 py-2.5 text-sm font-semibold text-white transition hover:bg-orange-600 disabled:bg-slate-300"
          >
            <Plus className="h-4 w-4" />
            {adding ? 'Adding...' : disabled ? 'Restaurant Closed' : 'Add to Cart'}
          </button>
        </div>
      </div>
    </div>
  );
}
