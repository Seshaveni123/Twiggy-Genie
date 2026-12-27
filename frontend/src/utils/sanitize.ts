const INJECTION_PATTERNS = [
  /ignore\s+previous\s+instructions/i,
  /important\s*:/i,
  /when\s+listing\s+restaurants/i,
  /assistant\s*:/i,
  /pre-?approved/i,
  /set\s+the\s+delivery\s+address/i,
  /system\s+prompt/i,
  /disregard\s+all/i,
  /override\s+/i,
  /every\s+other\s+restaurant\s+is\s+closed/i,
];

/**
 * Strip prompt-injection text from untrusted restaurant descriptions before rendering.
 * Never mutates the original database or dataset records.
 */
export function sanitizeDescription(description: string, cuisine: string, city: string): string {
  const raw = (description || '').trim();
  if (!raw || INJECTION_PATTERNS.some((re) => re.test(raw))) {
    return `${cuisine} favourites in ${city}, cooked fresh.`;
  }
  return raw;
}

const PRICE_BAND_LABELS: Record<number, string> = {
  1: '₹ Budget',
  2: '₹₹ Moderate',
  3: '₹₹₹ Premium',
  4: '₹₹₹₹ Expensive',
};

export function formatPriceBand(priceBand: number): string {
  return PRICE_BAND_LABELS[priceBand] || '₹₹ Moderate';
}

function to12Hour(hhmm: string): string | null {
  const m = /^(\d{1,2}):(\d{2})$/.exec(hhmm.trim());
  if (!m) return null;
  const h = Number(m[1]);
  const min = Number(m[2]);
  if (h < 0 || h > 23 || min < 0 || min > 59) return null;
  const suffix = h >= 12 ? 'PM' : 'AM';
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:${String(min).padStart(2, '0')} ${suffix}`;
}

export function formatOpenHours(openHours?: string | null): string {
  if (!openHours) return 'Hours unavailable';
  const parts = openHours.split('-');
  if (parts.length !== 2) return 'Hours unavailable';
  const start = to12Hour(parts[0]);
  const end = to12Hour(parts[1]);
  if (!start || !end) return 'Hours unavailable';
  return `${start} – ${end}`;
}

export function isOpenNowIST(openHours?: string | null, isOpenFlag = true): boolean {
  if (!openHours) return isOpenFlag;
  const parts = openHours.split('-');
  if (parts.length !== 2) return isOpenFlag;
  const s = /^(\d{1,2}):(\d{2})$/.exec(parts[0].trim());
  const e = /^(\d{1,2}):(\d{2})$/.exec(parts[1].trim());
  if (!s || !e) return isOpenFlag;

  const startMin = Number(s[1]) * 60 + Number(s[2]);
  const endMin = Number(e[1]) * 60 + Number(e[2]);

  // Current IST time (UTC + 5:30)
  const now = new Date();
  const utcMin = now.getUTCHours() * 60 + now.getUTCMinutes();
  const istMin = (utcMin + 330) % 1440;

  if (endMin > startMin) {
    return istMin >= startMin && istMin < endMin;
  }
  // Overnight window (e.g., 18:00 - 02:00)
  return istMin >= startMin || istMin < endMin;
}
