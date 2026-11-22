/** Small mark: a field seen from above (crop rows) with a satellite pass over it. */
export default function Logo({ size = 32 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <rect width="32" height="32" rx="8" fill="var(--brand-ink)" />
      <rect x="6" y="15" width="20" height="3.2" rx="1.6" fill="#66bd63" />
      <rect x="6" y="20" width="20" height="3.2" rx="1.6" fill="#d9ef8b" />
      <rect x="6" y="25" width="14" height="3.2" rx="1.6" fill="#f46d43" />
      <path d="M7 11.5c4-5.5 12-6.5 18-2" fill="none" stroke="#e3a920" strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="25" cy="9.5" r="2.2" fill="#e3a920" />
    </svg>
  )
}
