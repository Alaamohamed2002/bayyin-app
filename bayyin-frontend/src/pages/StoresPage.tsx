import { Link } from 'react-router-dom';
import { api, formatPrice } from '../api/client';
import { useApi } from '../hooks/useApi';
import { AppHeader } from '../components/AppHeader';
import { EmptyState, ErrorState } from '../components/States';
import { productCount, storeCount } from '../lib/arabic';

export function StoresPage() {
  const stores = useApi((signal) => api.stores(signal), []);

  return (
    <>
      <AppHeader />
      <main className="shell">
        <div className="page-head">
          <h1>المتاجر</h1>
          {stores.data && <span className="count">{storeCount(stores.data.count)}</span>}
        </div>

        {stores.loading && <div className="skeleton" style={{ height: 220 }} />}
        {stores.error && !stores.loading && <ErrorState message={stores.error} onRetry={stores.reload} />}

        {!stores.loading && !stores.error && stores.data && (
          stores.data.results.length === 0 ? (
            <EmptyState title="مفيش متاجر لسه" text="أول ما تفتح متاجر هتلاقيها هنا." />
          ) : (
            <div className="stores-grid">
              {stores.data.results.map((store) => (
                <Link key={store.id} to={`/store/${store.slug}`} className="store-card">
                  <span className="store-card__logo">
                    {store.logo_url ? (
                      <img src={store.logo_url} alt="" loading="lazy" />
                    ) : (
                      store.name.trim().charAt(0)
                    )}
                  </span>
                  <div className="store-card__body">
                    <b>{store.name}</b>
                    <span className="store-card__meta">
                      {store.seller_type_label} · {store.city_label}
                    </span>
                    <span className="store-card__meta">
                      {productCount(store.products_count)}
                      {store.min_final_price && store.max_final_price
                        ? store.min_final_price === store.max_final_price
                          ? ` · ${formatPrice(store.min_final_price)} ج.م`
                          : ` · من ${formatPrice(store.min_final_price)} لـ ${formatPrice(store.max_final_price)} ج.م`
                        : ''}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )
        )}
      </main>
    </>
  );
}
