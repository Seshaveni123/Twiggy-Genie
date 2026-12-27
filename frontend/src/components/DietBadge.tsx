export function DietBadge({ vegType, jainFriendly }: { vegType: string; jainFriendly?: boolean }) {
  const map: Record<string, { label: string; color: string; dot: string }> = {
    veg: { label: 'Veg', color: 'border-emerald-600 text-emerald-700 bg-emerald-50', dot: 'bg-emerald-600' },
    egg: { label: 'Egg', color: 'border-amber-600 text-amber-700 bg-amber-50', dot: 'bg-amber-600' },
    nonveg: { label: 'Non-Veg', color: 'border-red-600 text-red-700 bg-red-50', dot: 'bg-red-600' },
  };
  const info = map[vegType] || map.veg;

  return (
    <div className="inline-flex items-center gap-1.5">
      <span className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-semibold ${info.color}`}>
        <span className={`h-1.5 w-1.5 rounded-full ${info.dot}`} />
        {info.label}
      </span>
      {jainFriendly && (
        <span className="rounded-md border border-teal-600/30 bg-teal-50 px-2 py-0.5 text-xs font-semibold text-teal-700">
          Jain
        </span>
      )}
    </div>
  );
}
