import { Link } from 'react-router-dom';
import { api, formatPrice } from '../../api/client';
import { useApi } from '../../hooks/useApi';
import { productCount } from '../../lib/arabic';
import { ErrorState } from '../../components/States';
import { useToast } from '../../state/ToastContext';
import { SellerPage } from './SellerPage';
import { useState } from 'react';

export function SellerProductsPage() {
  const { data, loading, error, reload } = useApi((signal) => api.sellerProducts(signal), []);
  const { show } = useToast();
  const [busyId, setBusyId] = useState<number | null>(null);

  const toggle = async (id: number, nextActive: boolean) => {
    setBusyId(id);
    try {
      await api.updateProduct(id, { is_active: nextActive });
      show(nextActive ? 'المنتج رجع ظاهر في السوق' : 'المنتج اتخبى من السوق');
      reload();
    } catch (caught) {
      show((caught as Error).message);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <SellerPage
      title="منتجاتي"
      action={
        <Link to="/seller/products/new" className="button">
          منتج جديد
        </Link>
      }
    >
      {loading && <div className="skeleton" style={{ height: 240 }} />}
      {error && <ErrorState message={error} onRetry={reload} />}

      {data && data.results.length === 0 && (
        <div className="state">
          <h3>لسه مفيش منتجات</h3>
          <p>ضيف أول منتج، وحدد سعره وشحنه عشان يظهر في السوق.</p>
          <Link to="/seller/products/new" className="button">
            ضيف منتج
          </Link>
        </div>
      )}

      {data && data.results.length > 0 && (
        <>
          <p className="fine-print" style={{ marginBottom: 8 }}>
            {productCount(data.count)} في متجرك.
          </p>
          <div className="rowlist">
            {data.results.map((product) => (
              <div className={`rowitem${product.is_active ? '' : ' rowitem--off'}`} key={product.id}>
                <span className="rowitem__thumb">
                  {product.primary_image ? (
                    <img src={product.primary_image.thumb_url} alt="" loading="lazy" />
                  ) : (
                    'ب'
                  )}
                </span>
                <div className="rowitem__body">
                  <Link to={`/seller/products/${product.id}`} className="strong-link">
                    {product.name}
                  </Link>
                  <span className="rowitem__meta">
                    {product.category_name} · {formatPrice(product.price)} + {formatPrice(product.shipping_price)} شحن ·{' '}
                    {product.stock === 0 ? 'خلص من المخزن' : `فاضل ${product.stock}`}
                  </span>
                </div>
                <div className="rowitem__side">
                  <b>{formatPrice(product.final_price)} ج.م</b>
                  <button
                    type="button"
                    className="link-button"
                    disabled={busyId === product.id}
                    onClick={() => toggle(product.id, !product.is_active)}
                  >
                    {product.is_active ? 'اخفيه' : 'رجّعيه'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </SellerPage>
  );
}
