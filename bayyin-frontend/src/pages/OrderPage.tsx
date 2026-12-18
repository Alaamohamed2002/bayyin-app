import { useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { ApiError, api, formatDateTime, formatPrice } from '../api/client';
import { useApi } from '../hooks/useApi';
import { AppHeader } from '../components/AppHeader';
import { StatusChip, StatusTimeline } from '../components/OrderStatus';
import { ErrorState } from '../components/States';
import { useToast } from '../state/ToastContext';

export function OrderPage() {
  const { code = '' } = useParams<{ code: string }>();
  const [params] = useSearchParams();
  const isNew = params.get('new') === '1';
  const { data: order, loading, error, reload } = useApi((signal) => api.order(code, signal), [code]);
  const { show } = useToast();
  const [cancelling, setCancelling] = useState(false);

  const cancel = async () => {
    if (!order) return;
    if (!window.confirm('متأكد إنك عايز تلغي الطلب ده؟')) return;
    setCancelling(true);
    try {
      await api.cancelOrder(order.code);
      show('اتلغى الطلب');
      reload();
    } catch (caught) {
      show(caught instanceof ApiError ? caught.message : 'مش قادرين نلغي الطلب دلوقتي.');
    } finally {
      setCancelling(false);
    }
  };

  if (loading) {
    return (
      <>
        <AppHeader />
        <main className="shell">
          <div className="skeleton" style={{ height: 300, marginTop: 16 }} />
        </main>
      </>
    );
  }

  if (error || !order) {
    return (
      <>
        <AppHeader />
        <main className="shell">
          <ErrorState message={error ?? 'مفيش طلب بالرقم ده.'} onRetry={reload} />
        </main>
      </>
    );
  }

  const canCancel = order.next_statuses.some((item) => item.value === 'cancelled');

  return (
    <>
      <AppHeader />
      <main className="shell">
        {isNew && (
          <div className="banner" role="status">
            <b>تم استلام طلبك</b>
            <span>
              رقم الطلب {order.code}. المتجر هيكلمك على {order.shipping_phone} قبل ما يشحن.
            </span>
          </div>
        )}

        <div className="page-head">
          <h1>طلب {order.code}</h1>
          <StatusChip status={order.status} label={order.status_label} />
        </div>
        <p className="fine-print" style={{ marginTop: -6 }}>
          اتعمل في {formatDateTime(order.created_at)} · {order.store.name}
        </p>

        <div className="order">
          <div className="order__main">
            <section className="panel">
              <h2 className="panel__title">الطلب فين؟</h2>
              <StatusTimeline order={order} />
              {order.history.length > 0 && (
                <p className="fine-print">
                  آخر تحديث: {formatDateTime(order.history[order.history.length - 1].created_at)}
                </p>
              )}
            </section>

            <section className="panel">
              <h2 className="panel__title">الطلب فيه</h2>
              {order.items.map((item) => (
                <div key={item.id} className="summary-line">
                  <span>
                    {item.product_name}
                    {item.color ? ` · ${item.color}` : ''} × {item.quantity}
                  </span>
                  <b>{formatPrice(item.line_total)} ج.م</b>
                </div>
              ))}

              <div className="price-block price-block--flat">
                <div className="price-row">
                  <span>إجمالي المنتجات</span>
                  <b>{formatPrice(order.items_subtotal)} ج.م</b>
                </div>
                <div className="price-row">
                  <span>الشحن</span>
                  <b>{formatPrice(order.shipping_total)} ج.م</b>
                </div>
                <div className="price-row price-row--total">
                  <span>الإجمالي النهائي</span>
                  <b>{formatPrice(order.total)} ج.م</b>
                </div>
              </div>
              <p className="fine-print">{order.payment_method_label}.</p>
            </section>
          </div>

          <aside className="order__aside">
            <section className="panel">
              <h2 className="panel__title">بيتسلم على</h2>
              <p className="address">
                <b>{order.shipping_name}</b>
                <span dir="ltr">{order.shipping_phone}</span>
                <span>
                  {order.address}، {order.city_label}
                </span>
                {order.notes && <span className="fine-print">ملاحظات: {order.notes}</span>}
              </p>
            </section>

            <section className="panel">
              <h2 className="panel__title">المتجر</h2>
              <p className="address">
                <Link to={`/store/${order.store.slug}`} className="strong-link">
                  {order.store.name}
                </Link>
                <span>{order.store.city_label}</span>
              </p>
            </section>

            {canCancel && (
              <button type="button" className="button button--ghost button--block" onClick={cancel} disabled={cancelling}>
                {cancelling ? 'بنلغي...' : 'الغي الطلب'}
              </button>
            )}

            <Link to="/orders" className="button button--ghost button--block">
              كل طلباتي
            </Link>
          </aside>
        </div>
      </main>
    </>
  );
}
