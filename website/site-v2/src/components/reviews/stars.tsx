export function Stars({ n, label, className = "" }: { n: number; label: string; className?: string }) {
  const on = Math.max(0, Math.min(5, Math.round(n)));
  return (
    <span className={`review-stars ${className}`} role="img" aria-label={label}>
      <span aria-hidden="true">{"★".repeat(on)}</span>
      <span aria-hidden="true" className="review-stars-off">{"★".repeat(5 - on)}</span>
    </span>
  );
}

/** Stars filled to the exact average: 4.6 fills four and 60 % of the fifth. */
export function AverageStars({ value, label }: { value: number; label: string }) {
  return (
    <span className="review-stars review-stars-average" role="img" aria-label={label}>
      {[0, 1, 2, 3, 4].map((i) => {
        const fill = Math.max(0, Math.min(1, value - i));
        return (
          <span key={i} aria-hidden="true" className="review-star">
            <span className="review-stars-off">★</span>
            <span className="review-star-fill" style={{ width: `${Math.round(fill * 100)}%` }}>★</span>
          </span>
        );
      })}
    </span>
  );
}
