import { Link } from 'react-router-dom';
import { api, formatDateTime, formatPrice } from '../../api/client';
import { useApi } from '../../hooks/useApi';
import { orderCount, pieceCount, productCount } from '../../lib/arabic';
import { StatusChip } from '../../components/OrderStatus';
import { ErrorState } from '../../components/States';
import { SellerPage } from './SellerPage';

export function SellerDashboardPage() {
  const { data, loading, error, reload } = useApi((signal) => api.sellerSummary(signal), []);

  return (
    <SellerPage title="لوحة التحكم">
      {loading && <div className="skeleton" style={{ height: 260 }} />}
      {error && <ErrorState message={error} onRetry={reload} />}

      {data && (
        <div className="seller">
          <section className="panel">
            <h2 className="panel__title">الفلوس</h2>
            <div className="kpis kpis--money">
              <div className="kpi">
                <span className="kpi__label">اتسلّم واتحصّل</span>
                <b className="kpi__value">{formatPrice(data.money.sales_total)} ج.م</b>
              </div>
              <div className="kpi">
                <span className="kpi__label">الشهر ده</span>
                <b className="kpi__value">{formatPrice(data.money.month_sales_total)} ج.م</b>
              </div>
              <div className="kpi">
                <span className="kpi__label">متوقع من طلبات شغّالة</span>
                <b className="kpi__value">{formatPrice(data.money.pending_total)} ج.م</b>
              </div>
            </div>
            <p className="fine-print">{data.money.note}</p>
          </section>

          <section className="panel">
            <h2 className="panel__title">الطلبات</h2>
            <div className="kpis">
              <div className="kpi kpi--accent">
                <span className="kpi__label">مستنية تأكيدك</span>
                <b className="kpi__value">{data.orders.new}</b>
              </div>
              <div className="kpi">
                <span className="kpi__label">شغّالة دلوقتي</span>
                <b className="kpi__value">{data.orders.in_progress}</b>
              </div>
              <div className="kpi">
                <span className="kpi__label">اتسلّمت</span>
                <b className="kpi__value">{data.orders.delivered}</b>
              </div>
              <div className="kpi">
                <span className="kpi__label">الشهر ده</span>
                <b className="kpi__value">{data.orders.month_total}</b>
              </div>
            </div>

            <div className="bars">
              {data.orders.by_status.map((row) => (
                <div className="bar" key={row.value}>
                  <span className="bar__label">{row.label}</span>
                  <span className="bar__track">
                    <span
                      className={`bar__fill bar__fill--${row.value}`}
                      style={{ width: `${data.orders.total ? Math.round((row.count / data.orders.total) * 100) : 0}%` }}
                    />
                  </span>
                  <b className="bar__count">{row.count}</b>
                </div>
              ))}
            </div>
            <p className="fine-print">{orderCount(data.orders.total)} إجمالي من أول ما فتحت المتجر.</p>
          </section>

          <section className="panel">
            <h2 className="panel__title">أحدث الطلبات</h2>
            {data.recent_orders.length === 0 ? (
              <p className="fine-print">لسه مفيش طلبات. أول ما حد يطلب، هيظهر هنا.</p>
            ) : (
              <div className="rowlist">
                {data.recent_orders.map((order) => (
                  <Link key={order.code} to="/seller/orders" className="rowitem">
                    <div className="rowitem__body">
                      <b>{order.code}</b>
                      <span className="rowitem__meta">
                        {order.customer_name} · {pieceCount(order.items_count)} · {formatDateTime(order.created_at)}
                      </span>
                    </div>
                    <div className="rowitem__side">
                      <StatusChip status={order.status} label={order.status_label} />
                      <b>{formatPrice(order.total)} ج.م</b>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </section>

          <section className="panel">
            <h2 className="panel__title">المخزون</h2>
            <div className="kpis">
              <div className="kpi">
                <span className="kpi__label">منتجات ظاهرة</span>
                <b className="kpi__value">{productCount(data.products.total)}</b>
              </div>
              <div className="kpi">
                <span className="kpi__label">خلصوا من المخزن</span>
                <b className="kpi__value">{data.products.out_of_stock}</b>
              </div>
            </div>
            {data.products.low_stock.length > 0 && (
              <>
                <h3 className="panel__sub">قربوا يخلصوا</h3>
                <div className="rowlist">
                  {data.products.low_stock.map((product) => (
                    <Link key={product.id} to={`/seller/products/${product.id}`} className="rowitem">
                      <span className="rowitem__thumb">
                        {product.thumb_url ? <img src={product.thumb_url} alt="" loading="lazy" /> : 'ب'}
                      </span>
                      <div className="rowitem__body">
                        <b>{product.name}</b>
                        <span className="rowitem__meta">فاضل {pieceCount(product.stock)} بس</span>
                      </div>
                    </Link>
                  ))}
                </div>
              </>
            )}
          </section>
        </div>
      )}
    </SellerPage>
  );
}
