import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, formatPrice } from '../api/client';
import type { ProductQuery } from '../api/types';
import { useApi } from '../hooks/useApi';
import { AppHeader } from '../components/AppHeader';
import { ProductCard } from '../components/ProductCard';
import { EmptyState, ErrorState, SkeletonGrid } from '../components/States';
import { BackIcon } from '../components/Icons';
import { productCount } from '../lib/arabic';

const SORTS: { value: NonNullable<ProductQuery['sort']>; label: string }[] = [
  { value: 'newest', label: 'الأحدث' },
  { value: 'price_low', label: 'السعر: من الأقل' },
  { value: 'price_high', label: 'السعر: من الأعلى' },
];

export function StorePage() {
  const { slug = '' } = useParams<{ slug: string }>();
  const [sort, setSort] = useState<NonNullable<ProductQuery['sort']>>('newest');

  const store = useApi((signal) => api.store(slug, signal), [slug]);
  const products = useApi((signal) => api.storeProducts(slug, sort, signal), [slug, sort]);

  const data = store.data;

  return (
    <>
      <AppHeader />
      <main className="shell">
        <nav className="crumbs" aria-label="مسار التصفح">
          <Link to="/stores" aria-label="رجوع للمتاجر">
            <BackIcon />
          </Link>
          <Link to="/">السوق</Link>
          <span>/</span>
          <span>{data?.name ?? 'المتجر'}</span>
        </nav>

        {store.loading && <div className="skeleton" style={{ height: 150, marginTop: 12 }} />}

        {store.error && !store.loading && <ErrorState message={store.error} onRetry={store.reload} />}

        {data && (
          <>
            <section className="store-head">
              <div className="store-head__logo">
                {data.logo_url ? (
                  <img src={data.logo_url} alt={`لوجو ${data.name}`} />
                ) : (
                  <span>{data.name.trim().charAt(0)}</span>
                )}
              </div>
              <div className="store-head__body">
                <h1>{data.name}</h1>
                <p className="store-head__meta">
                  {data.seller_type_label} · {data.city_label}
                  {data.rating_count > 0 && ` · ${data.rating_average} من 5 (${data.rating_count} تقييم)`}
                </p>
                {data.description && <p className="store-head__desc">{data.description}</p>}
                <div className="store-head__stats">
                  <span>{productCount(data.products_count)}</span>
                  {data.min_final_price && data.max_final_price && (
                    <span>
                      {data.min_final_price === data.max_final_price
                        ? `${formatPrice(data.min_final_price)} ج.م`
                        : `من ${formatPrice(data.min_final_price)} لـ ${formatPrice(data.max_final_price)} ج.م`}
                    </span>
                  )}
                </div>
              </div>
            </section>

            <div className="section-head">
              <h2>منتجات المتجر</h2>
              <select
                className="sort-select"
                value={sort}
                onChange={(event) => setSort(event.target.value as NonNullable<ProductQuery['sort']>)}
                aria-label="ترتيب منتجات المتجر"
              >
                {SORTS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>

            {products.loading && <SkeletonGrid count={4} />}
            {products.error && !products.loading && (
              <ErrorState message={products.error} onRetry={products.reload} />
            )}
            {!products.loading && !products.error && products.data && (
              products.data.results.length === 0 ? (
                <EmptyState title="المتجر لسه مفيش فيه منتجات" text="جرّب متجر تاني من صفحة المتاجر." />
              ) : (
                <div className="grid">
                  {products.data.results.map((product) => (
                    <ProductCard key={product.id} product={product} />
                  ))}
                </div>
              )
            )}
          </>
        )}
      </main>
    </>
  );
}
