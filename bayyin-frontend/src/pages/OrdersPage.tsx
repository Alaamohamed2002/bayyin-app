import { Link, useSearchParams } from 'react-router-dom';
import { api, formatDateTime, formatPrice } from '../api/client';
import { useApi } from '../hooks/useApi';
import { AppHeader } from '../components/AppHeader';
import { StatusChip } from '../components/OrderStatus';
import { EmptyState, ErrorState } from '../components/States';
import { useAuth } from '../state/AuthContext';
import { orderCount } from '../lib/arabic';

export function OrdersPage() {
  const { user, loading: authLoading } = useAuth();
  const [params] = useSearchParams();
  const justPlaced = params.get('new') === '1';
  const { data, loading, error, reload } = useApi((signal) => api.orders(signal), [user?.id]);

  return (
    <>
      <AppHeader />
      <main className="shell">
        <div className="page-head">
          <h1>طلباتي</h1>
          {data && <span className="count">{orderCount(data.count)}</span>}
        </div>

        {justPlaced && (
          <div className="banner" role="status">
            <b>تم استلام طلباتك</b>
            <span>السلة كان فيها حاجات من أكتر من متجر، فعملنا طلب لكل متجر. كل واحد ليه رقمه وحالته.</span>
          </div>
        )}

        {authLoading || loading ? (
          <div className="skeleton" style={{ height: 200 }} />
        ) : !user ? (
          <div className="state">
            <h3>محتاج تدخل الأول</h3>
            <p>طلباتك مرتبطة بحسابك.</p>
            <Link to="/login?next=/orders" className="button">
              دخول
            </Link>
          </div>
        ) : error ? (
          <ErrorState message={error} onRetry={reload} />
        ) : !data || data.results.length === 0 ? (
          <EmptyState title="مفيش طلبات لسه" text="أول ما تطلب حاجة، هتلاقيها هنا بحالتها." />
        ) : (
          <div className="orders-list">
            {data.results.map((order) => (
              <Link key={order.code} to={`/order/${order.code}`} className="order-card">
                <div className="order-card__head">
                  <b>{order.code}</b>
                  <StatusChip status={order.status} label={order.status_label} />
                </div>
                <span className="order-card__meta">
                  {order.store.name} · {order.items_count === 1 ? 'قطعة واحدة' : `${order.items_count} قطع`} · {formatDateTime(order.created_at)}
                </span>
                <span className="order-card__total">{formatPrice(order.total)} ج.م</span>
              </Link>
            ))}
          </div>
        )}
      </main>
    </>
  );
}
