import { useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { api, ApiError } from '../../api/client';
import { Field, FormError, TextArea, TextInput } from '../../components/Form';
import { SellerCustomerOnly, SellerShell } from './SellerPage';
import { useApi } from '../../hooks/useApi';
import { useAuth } from '../../state/AuthContext';
import { useToast } from '../../state/ToastContext';

export function SellerStartPage() {
  const { user, loading, refresh } = useAuth();
  const { show } = useToast();
  const navigate = useNavigate();
  const { data: governorates } = useApi((signal) => api.governorates(signal), []);

  const [name, setName] = useState('');
  const [sellerType, setSellerType] = useState<'individual' | 'shop'>('individual');
  const [city, setCity] = useState('');
  const [phone, setPhone] = useState('');
  const [description, setDescription] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [fields, setFields] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  if (loading) {
    return (
      <SellerShell>
        <div className="skeleton" style={{ height: 200, marginTop: 16 }} />
      </SellerShell>
    );
  }
  if (!user) return <Navigate to="/login?next=/seller/start" replace />;
  if (user.role !== 'seller') return <SellerCustomerOnly />;
  if (user.has_store) return <Navigate to="/seller" replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setFields({});
    try {
      await api.createStore({ name: name.trim(), seller_type: sellerType, city, description: description.trim(), phone: phone.trim() });
      await refresh();
      show('متجرك اتفتح');
      navigate('/seller', { replace: true });
    } catch (caught) {
      if (caught instanceof ApiError) {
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
    <SellerShell>
      <div className="page-head">
        <h1>افتح متجرك</h1>
      </div>

      <div className="banner" role="status">
        <b>خطوة واحدة وبتبيع</b>
        <span>اسم المتجر ونوعه ومحافظتك. تقدر تعدّل كل ده بعدين من صفحة المتجر.</span>
      </div>

      <form className="form" onSubmit={submit} noValidate>
        <FormError message={error} />

        <Field label="اسم المتجر" hint="ده اللي العميل هيشوفه في السوق." error={fields.name}>
          <TextInput
            value={name}
            onChange={(event) => setName(event.target.value)}
            invalid={Boolean(fields.name)}
            placeholder="مثال: بيتنا ديكور"
            required
          />
        </Field>

        <Field label="بتبيع كإيه؟" error={fields.seller_type}>
          <div className="segment" role="radiogroup" aria-label="نوع البائع">
            {[
              { value: 'individual', label: 'فرد', hint: 'بتبيع من البيت' },
              { value: 'shop', label: 'محل', hint: 'عندك مكان' },
            ].map((option) => (
              <button
                key={option.value}
                type="button"
                role="radio"
                aria-checked={sellerType === option.value}
                className={`segment__opt${sellerType === option.value ? ' segment__opt--on' : ''}`}
                onClick={() => setSellerType(option.value as 'individual' | 'shop')}
              >
                <b>{option.label}</b>
                <span>{option.hint}</span>
              </button>
            ))}
          </div>
        </Field>

        <Field label="المحافظة" error={fields.city}>
          <select
            className={`input${fields.city ? ' input--invalid' : ''}`}
            value={city}
            onChange={(event) => setCity(event.target.value)}
            required
          >
            <option value="">اختار المحافظة</option>
            {(governorates ?? []).map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </Field>

        <Field label="رقم التواصل" hint="اختياري، بس بيسهّل على العميل يكلمك." error={fields.phone}>
          <TextInput
            type="tel"
            inputMode="tel"
            dir="ltr"
            placeholder="01xxxxxxxxx"
            value={phone}
            onChange={(event) => setPhone(event.target.value)}
            invalid={Boolean(fields.phone)}
          />
        </Field>

        <Field label="نبذة عن المتجر" hint="اختياري. سطرين بيوضحوا بتبيع إيه." error={fields.description}>
          <TextArea
            rows={3}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            invalid={Boolean(fields.description)}
          />
        </Field>

        <button type="submit" className="button button--block" disabled={busy}>
          {busy ? 'بنفتح المتجر...' : 'افتح المتجر'}
        </button>
      </form>

      <p className="fine-print">
        بعد ما تفتح المتجر تقدر تضيف اللوجو والمنتجات. <Link to="/">رجع للسوق</Link>
      </p>
    </SellerShell>
  );
}
