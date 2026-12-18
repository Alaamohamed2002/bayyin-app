import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { ProductQuery } from '../api/types';
import { useApi } from '../hooks/useApi';
import { AppHeader } from '../components/AppHeader';
import { ProductCard } from '../components/ProductCard';
import { EmptyState, ErrorState, SkeletonGrid } from '../components/States';
import { productCount } from '../lib/arabic';

const SORTS: { value: NonNullable<ProductQuery['sort']>; label: string }[] = [
  { value: 'featured', label: 'الأبرز' },
  { value: 'price_low', label: 'السعر: من الأقل' },
  { value: 'price_high', label: 'السعر: من الأعلى' },
  { value: 'newest', label: 'الأحدث' },
];

export function MarketPage() {
  const [search, setSearch] = useState('');
  const [term, setTerm] = useState('');
  const [category, setCategory] = useState('');
  const [sort, setSort] = useState<NonNullable<ProductQuery['sort']>>('featured');

  useEffect(() => {
    const timer = setTimeout(() => setTerm(search.trim()), 350);
    return () => clearTimeout(timer);
  }, [search]);

  const categories = useApi((signal) => api.categories(signal), []);
  const products = useApi((signal) => api.products({ search: term, category, sort }, signal), [term, category, sort]);

  const total = products.data?.count ?? 0;

  return (
    <>
      <AppHeader search={{ value: search, onChange: setSearch }} />

      <main className="shell">
        <section className="hero">
          <h1>
            كل منتج بسعره النهائي،
            <br />
            من غير «السعر على الخاص»
          </h1>
          <p>السعر اللي شايفه هو اللي هتدفعه، شامل الشحن.</p>
          <span className="promise">✓ الدفع عند الاستلام</span>
        </section>

        <div className="chips" role="group" aria-label="التصنيفات">
          <button
            type="button"
            className="chip"
            aria-pressed={category === ''}
            onClick={() => setCategory('')}
          >
            الكل
          </button>
          {categories.data?.map((item) => (
            <button
              key={item.id}
              type="button"
              className="chip"
              aria-pressed={category === item.slug}
              onClick={() => setCategory(item.slug)}
            >
              {item.name}
            </button>
          ))}
        </div>

        <div className="section-head">
          <h2>عروض اليوم</h2>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            {products.data && <span className="count">{productCount(total)}</span>}
            <select
              className="sort-select"
              value={sort}
              onChange={(event) => setSort(event.target.value as NonNullable<ProductQuery['sort']>)}
              aria-label="ترتيب المنتجات"
            >
              {SORTS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {products.loading && <SkeletonGrid />}

        {products.error && !products.loading && (
          <ErrorState message={products.error} onRetry={products.reload} />
        )}

        {!products.loading && !products.error && products.data && (
          products.data.results.length === 0 ? (
            <EmptyState
              title="مفيش منتجات مطابقة"
              text={term ? `مفيش نتيجة لـ «${term}». جرّب كلمة تانية أو شيل الفلتر.` : 'مفيش منتجات في القسم ده دلوقتي.'}
            />
          ) : (
            <div className="grid">
              {products.data.results.map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
          )
        )}
      </main>
    </>
  );
}
