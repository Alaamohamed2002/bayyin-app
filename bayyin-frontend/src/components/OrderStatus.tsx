import { formatDateTime } from '../api/client';
import type { Order, OrderStatus } from '../api/types';
import { CheckIcon } from './Icons';

const CHIP_LABEL: Record<OrderStatus, string> = {
  new: 'تم استلام الطلب',
  confirmed: 'التاجر أكد الطلب',
  preparing: 'اتجهز للشحن',
  shipped: 'في الطريق إليك',
  delivered: 'اتسلم',
  cancelled: 'اتلغى',
};

export function StatusChip({ status, label }: { status: OrderStatus; label?: string }) {
  return <span className={`status-chip status-chip--${status}`}>{label ?? CHIP_LABEL[status]}</span>;
}

const STEPS: { value: OrderStatus; label: string }[] = [
  { value: 'new', label: 'تم استلام الطلب' },
  { value: 'confirmed', label: 'التاجر أكد الطلب' },
  { value: 'preparing', label: 'اتجهز للشحن' },
  { value: 'shipped', label: 'في الطريق إليك' },
  { value: 'delivered', label: 'اتسلم' },
];

export function StatusTimeline({ order }: { order: Order }) {
  const reached = new Map<string, string>();
  for (const entry of order.history) {
    if (!reached.has(entry.to_status)) reached.set(entry.to_status, entry.created_at);
  }

  if (order.status === 'cancelled') {
    const entry = order.history.filter((item) => item.to_status === 'cancelled').at(-1);
    return (
      <div className="timeline timeline--cancelled">
        <div className="timeline__step timeline__step--done timeline__step--cancel">
          <span className="timeline__dot">
            <CheckIcon size={11} />
          </span>
          <div>
            <b>اتلغى الطلب</b>
            <span className="timeline__time">{entry ? formatDateTime(entry.created_at) : ''}</span>
            {entry?.note && <span className="timeline__note">{entry.note}</span>}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="timeline">
      {STEPS.map((step) => {
        const at = reached.get(step.value);
        return (
          <div
            key={step.value}
            className={`timeline__step${at ? ' timeline__step--done' : ''}`}
            aria-current={order.status === step.value ? 'step' : undefined}
          >
            <span className="timeline__dot">{at ? <CheckIcon size={11} /> : null}</span>
            <div>
              <b>{step.label}</b>
              <span className="timeline__time">{at ? formatDateTime(at) : 'لسه'}</span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
