import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api, formatDateTime, formatPrice } from '../../api/client';
import { useApi } from '../../hooks/useApi';
import { orderCount, pieceCount } from '../../lib/arabic';
import { StatusChip } from '../../components/OrderStatus';
import { ErrorState } from '../../components/States';
import { useToast } from '../../state/ToastContext';
import { SellerPage } from './SellerPage';
import type { OrderStatus } from '../../api/types';

const FILTERS: { value: string; label: string }[] = [
  { value: '', label: 'الكل' },
  { value: 'new', label: 'جديدة' },
  { value: 'confirmed', label: 'اتأكدت' },
  { value: 'preparing', label: 'بتتجهز' },
  { value: 'shipped', label: 'في الطريق' },
  { value: 'delivered', label: 'اتسلّمت' },
  { value: 'cancelled', label: 'اتلغت' },
];

export function SellerOrdersPage() {
  const [params, setParams] = useSearchParams();
  const status = params.get('status') ?? '';
  const { data, loading, error, reload } = useApi((signal) => api.sellerOrders(status, signal), [status]);
  const { show } = useToast();
  const [busyCode, setBusyCode] = useState<string | null>(null);

  const move = async (code: string, next: OrderStatus, label: string) => {
    setBusyCode(code);
    try {
      await api.sellerSetStatus(code, next);
      show(`الطلب ${code} بقى: ${label}`);
      reload();
    } catch (caught) {
      show((caught as Error).message);
    } finally {
      setBusyCode(null);
    }
  };

  return (
    <SellerPage title="الطلبات">
      <div className="chips chips--wrap" role="tablist" aria-label="فلتر الحالة">
        {FILTERS.map((filter) => (
          <button
            key={filter.value}
            type="button"
            role="tab"
            aria-selected={status === filter.value}
            className={`chip${status === filter.value ? ' chip--on' : ''}`}
            onClick={() => setParams(filter.value ? { status: filter.value } : {})}
          >
            {filter.label}
          </button>
        ))}
      </div>

      {loading && <div className="skeleton" style={{ height: 220 }} />}
      {error && <ErrorState message={error} onRetry={reload} />}

      {data && data.results.length === 0 && (
        <div className="state">
          <h3>مفيش طلبات هنا</h3>
          <p>{status ? 'جرّب فلتر تاني.' : 'أول ما عميل يطلب من متجرك، الطلب هيظهر هنا.'}</p>
        </div>
      )}

      {data && data.results.length > 0 && (
        <>
          <p className="fine-print" style={{ marginBottom: 8 }}>
            {orderCount(data.count)}
          </p>
          <div className="seller-orders">
            {data.results.map((order) => (
              <article className="sorder" key={order.code}>
                <header className="sorder__head">
                  <b>{order.code}</b>
                  <StatusChip status={order.status} label={order.status_label} />
                </header>

                <div className="sorder__meta">
                  <span>
                    <b>{order.shipping_name}</b> · <span dir="ltr">{order.shipping_phone}</span>
                  </span>
                  <span>
                    {order.city_label} — {order.address}
                  </span>
                  <span>
                    {pieceCount(order.items_count)} · {formatDateTime(order.created_at)}
                  </span>
                </div>

                <ul className="sorder__items">
                  {order.items.map((item) => (
                    <li key={item.id}>
                      <span>
                        {item.product_name}
                        {item.color ? ` · ${item.color}` : ''} × {item.quantity}
                      </span>
                      <b>{formatPrice(item.line_total)} ج.م</b>
                    </li>
                  ))}
                </ul>

                <div className="sorder__foot">
                  <span className="sorder__total">
                    الإجمالي <b>{formatPrice(order.total)} ج.م</b>
                  </span>
                  <Link to={`/order/${order.code}`} className="link-button">
                    تفاصيل
                  </Link>
                </div>

                {order.next_statuses.length > 0 && (
                  <div className="sorder__actions">
                    {order.next_statuses.map((next) => (
                      <button
                        key={next.value}
                        type="button"
                        className={`button button--sm${next.value === 'cancelled' ? ' button--ghost' : ''}`}
                        disabled={busyCode === order.code}
                        onClick={() => move(order.code, next.value, next.label)}
                      >
                        {next.label}
                      </button>
                    ))}
                  </div>
                )}
              </article>
            ))}
          </div>
        </>
      )}
    </SellerPage>
  );
}
