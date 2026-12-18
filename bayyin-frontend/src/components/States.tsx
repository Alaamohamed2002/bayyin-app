export function SkeletonGrid({ count = 8 }: { count?: number }) {
  return (
    <div className="grid" aria-hidden="true">
      {Array.from({ length: count }).map((_, index) => (
        <div key={index} className="skeleton skeleton--card" />
      ))}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="state" role="alert">
      <h3>مش عارفين نحمّل السوق دلوقتي</h3>
      <p>{message}</p>
      <button type="button" className="button" onClick={onRetry}>
        جرّب تاني
      </button>
    </div>
  );
}

export function EmptyState({ title, text }: { title: string; text: string }) {
  return (
    <div className="state">
      <h3>{title}</h3>
      <p>{text}</p>
    </div>
  );
}
