import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { ApiError, api, formatPrice } from '../api/client';
import { useApi } from '../hooks/useApi';
import { groupLines, lineTotal } from '../hooks/useCart';
import { AppHeader } from '../components/AppHeader';
import { Field, FormError, TextArea, TextInput } from '../components/Form';
import { useAuth } from '../state/AuthContext';
import { useCartContext } from '../state/CartContext';
import { storeCount } from '../lib/arabic';

const makeKey = () =>
  typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`;

export function CheckoutPage() {
  const { user, loading } = useAuth();
  const { lines, subtotal, shippingTotal, total, clear } = useCartContext();
  const governorates = useApi((signal) => api.governorates(signal), []);
  const navigate = useNavigate();

  const [form, setForm] = useState({
    shipping_name: '',
    shipping_phone: '',
    city: '',
    address: '',
    notes: '',
  });
  const [error, setError] = useState<string | null>(null);
  const [fields, setFields] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const keyRef = useRef(makeKey());

  useEffect(() => {
    if (!user) return;
    setForm((current) => ({
      ...current,
      shipping_name: current.shipping_name || user.full_name,
      shipping_phone: current.shipping_phone || user.phone,
    }));
  }, [user]);

  if (loading) {
    return (
      <>
        <AppHeader />
        <main className="shell">
          <div className="skeleton" style={{ height: 260, marginTop: 16 }} />
        </main>
      </>
    );
  }

  if (!user) return <Navigate to="/login?next=/checkout" replace />;

  if (lines.length === 0) {
    return (
      <>
        <AppHeader />
        <main className="shell">
          <div className="state">
            <h3>السلة فاضية</h3>
            <p>مفيش حاجة تطلبها دلوقتي.</p>
            <Link to="/" className="button">
              ارجع للسوق
            </Link>
          </div>
        </main>
      </>
    );
  }

  const groups = groupLines(lines);
  const update = (key: keyof typeof form, value: string) => setForm((current) => ({ ...current, [key]: value }));

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(null);
    setFields({});
    try {
      const result = await api.placeOrder(
        {
          items: lines.map((line) => ({
            product_id: line.productId,
            quantity: line.quantity,
            color: line.color,
          })),
          shipping_name: form.shipping_name.trim(),
          shipping_phone: form.shipping_phone.trim(),
          city: form.city,
          address: form.address.trim(),
          notes: form.notes.trim(),
          payment_method: 'cod',
        },
        keyRef.current,
      );
      clear();
      if (result.orders.length > 1) {
        navigate('/orders?new=1', { replace: true });
      } else {
        navigate(`/order/${result.orders[0].code}?new=1`, { replace: true });
      }
    } catch (caught) {
      if (caught instanceof ApiError) {
        if (caught.status === 401) {
          navigate('/login?next=/checkout', { replace: true });
          return;
        }
        setError(caught.message);
        setFields(caught.fields);
      } else {
        setError('حصلت مشكلة. جرّب تاني.');
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <AppHeader />
      <main className="shell">
        <div className="page-head">
          <h1>إتمام الطلب</h1>
          <span className="count">{storeCount(groups.length)}</span>
        </div>

        <form className="checkout" onSubmit={submit} noValidate>
          <div className="checkout__main">
            <FormError message={error} />

            <section className="panel">
              <h2 className="panel__title">بيانات المستلم</h2>

              <Field label="الاسم" error={fields.shipping_name}>
                <TextInput
                  value={form.shipping_name}
                  onChange={(event) => update('shipping_name', event.target.value)}
                  autoComplete="name"
                  invalid={Boolean(fields.shipping_name)}
                  required
                />
              </Field>

              <Field label="الموبايل" hint="المتجر بيتصل بالرقم ده قبل التسليم." error={fields.shipping_phone}>
                <TextInput
                  type="tel"
                  inputMode="tel"
                  autoComplete="tel"
                  dir="ltr"
                  placeholder="01xxxxxxxxx"
                  value={form.shipping_phone}
                  onChange={(event) => update('shipping_phone', event.target.value)}
                  invalid={Boolean(fields.shipping_phone)}
                  required
                />
              </Field>

              <Field label="المحافظة" error={fields.city}>
                <select
                  className={`input${fields.city ? ' input--invalid' : ''}`}
                  value={form.city}
                  onChange={(event) => update('city', event.target.value)}
                  required
                >
                  <option value="">اختار المحافظة</option>
                  {governorates.data?.map((item) => (
                    <option key={item.value} value={item.value}>
                      {item.label}
                    </option>
                  ))}
                </select>
              </Field>

              <Field
                label="العنوان بالتفصيل"
                hint="الشارع ورقم العمارة وأي علامة قريبة تساعد المندوب."
                error={fields.address}
              >
                <TextArea
                  rows={3}
                  value={form.address}
                  onChange={(event) => update('address', event.target.value)}
                  invalid={Boolean(fields.address)}
                  required
                />
              </Field>

              <Field label="ملاحظات" hint="اختياري." error={fields.notes}>
                <TextInput
                  value={form.notes}
                  onChange={(event) => update('notes', event.target.value)}
                  invalid={Boolean(fields.notes)}
                />
              </Field>
            </section>

            <section className="panel">
              <h2 className="panel__title">طريقة الدفع</h2>
              <div className="pay-option pay-option--on">
                <span className="pay-option__radio" aria-hidden="true" />
                <div>
                  <b>الدفع عند الاستلام</b>
                  <span>هتدفع كاش للمندوب لما الطلب يوصلك.</span>
                </div>
              </div>
            </section>
          </div>

          <aside className="checkout__aside">
            <div className="panel">
              <h2 className="panel__title">ملخص الطلب</h2>

              {groups.map((group) => (
                <div key={group.key} className="summary-group">
                  <span className="summary-group__store">{group.storeName}</span>
                  {group.lines.map((line) => (
                    <div key={`${line.productId}-${line.color}`} className="summary-line">
                      <span>
                        {line.name}
                        {line.color ? ` · ${line.color}` : ''} × {line.quantity}
                      </span>
                      <b>{formatPrice(lineTotal(line))} ج.م</b>
                    </div>
                  ))}
                </div>
              ))}

              <div className="price-block price-block--flat">
                <div className="price-row">
                  <span>إجمالي المنتجات</span>
                  <b>{formatPrice(subtotal)} ج.م</b>
                </div>
                <div className="price-row">
                  <span>الشحن</span>
                  <b>{formatPrice(shippingTotal)} ج.م</b>
                </div>
                <div className="price-row price-row--total">
                  <span>الإجمالي النهائي</span>
                  <b>{formatPrice(total)} ج.م</b>
                </div>
              </div>

              <button type="submit" className="button button--block" disabled={busy}>
                {busy ? 'بنأكد الطلب...' : 'أكد الطلب'}
              </button>
              <p className="fine-print">
                {groups.length > 1
                  ? `هيتعمل ${groups.length} طلبات، طلب لكل متجر، وكل متجر بيشحن حاجته.`
                  : 'طلب واحد من متجر واحد.'}
              </p>
            </div>
          </aside>
        </form>
      </main>
    </>
  );
}
