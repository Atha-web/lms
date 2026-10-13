/** Animated page loader: a spinning sky-blue ring around the logo, with bouncing dots. */
export default function Loader({ label }: { label?: string }) {
  return (
    <div className="loader" role="status" aria-live="polite">
      <div className="loader-ring">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
          <path d="M22 9 12 4 2 9l10 5z M6 11v5c0 1.500 2.700 3 6 3s6-1.500 6-3v-5 M22 9v6" />
        </svg>
      </div>
      <div className="loader-dots" aria-hidden><i /><i /><i /></div>
      <span className="sr-only">{label ?? "Loading"}</span>
    </div>
  );
}
