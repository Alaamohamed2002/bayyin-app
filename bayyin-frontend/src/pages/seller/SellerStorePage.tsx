import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { api, ApiError } from '../../api/client';
import { Field, FormError, TextArea, TextInput } from '../../components/Form';
import { useApi } from '../../hooks/useApi';
import { useAuth } from '../../state/AuthContext';
import { useToast } from '../../state/ToastContext';
import { SellerPage } from './SellerPage';

export function SellerStorePage() {
  const { data: store, error: loadError, reload } = useApi((signal) => api.myStore(signal), []);
  const { data: governorates } = useApi((signal) => api.governorates(signal), []);
  const { refresh } = useAuth();
  const { show } = useToast();
  const fileRef = useRef<HTMLInputElement>(null);

  const [name, setName] = useState('');
  const [sellerType, setSellerType] = useState<'individual' | 'shop'>('individual');
  const [city, setCity] = useState('');
  const [phone, setPhone] = useState('');
  const [description, setDescription] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [fields, setFields] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    if (!store) return;
    setName(store.name);
    setSellerType(store.seller_type === 'shop' ? 'shop' : 'individual');
    setCity(store.city);
    setPhone(store.phone);
    setDescription(store.description);
  }, [store]);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setFields({});
    try {
      await api.updateStore({ name: name.trim(), seller_type: sellerType, city, phone: phone.trim(), description: description.trim() });
      show('بيانات المتجر اتحفظت');
      reload();
      void refresh();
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

  const uploadLogo = async (file: File) => {
    setUploading(true);
    try {
      await api.uploadStoreLogo(file);
      show('اللوجو اترفع');
      reload();
    } catch (caught) {
      show((caught as Error).message);
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const removeLogo = async () => {
    try {
      await api.deleteStoreLogo();
      show('اللوجو اتمسح');
      reload();
    } catch (caught) {
      show((caught as Error).message);
    }
  };

  return (
    <SellerPage title="المتجر">
      {loadError && <p className="form-error">{loadError}</p>}

      {store && (
        <>
          <section className="panel">
            <div className="store-logo-row">
              <span className="store-head__logo">
                {store.logo_url ? <img src={store.logo_url} alt="" /> : store.name.slice(0, 1)}
              </span>
              <div>
                <b>{store.name}</b>
                <p className="fine-print" style={{ margin: '2px 0 8px' }}>
                  {store.seller_type_label} · {store.city_label}
                </p>
                <div className="store-logo-actions">
                  <input
                    ref={fileRef}
                    type="file"
                    accept="image/*"
                    hidden
                    onChange={(event) => {
                      const file = event.target.files?.[0];
                      if (file) void uploadLogo(file);
                    }}
                  />
                  <button type="button" className="button button--ghost button--sm" disabled={uploading} onClick={() => fileRef.current?.click()}>
                    {uploading ? 'بنرفع...' : store.logo_url ? 'غيّر اللوجو' : 'ارفع لوجو'}
                  </button>
                  {store.logo_url && (
                    <button type="button" className="link-button link-button--danger" onClick={removeLogo}>
                      امسح
                    </button>
                  )}
                </div>
              </div>
            </div>
            <p className="fine-print">
              صفحتك للعملاء: <Link to={`/store/${store.slug}`}>/store/{store.slug}</Link>
            </p>
          </section>

          <form className="form" onSubmit={submit} noValidate style={{ marginTop: 14 }}>
            <FormError message={error} />

            <Field label="اسم المتجر" error={fields.name}>
              <TextInput value={name} onChange={(event) => setName(event.target.value)} invalid={Boolean(fields.name)} required />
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

            <Field label="رقم التواصل" error={fields.phone}>
              <TextInput type="tel" inputMode="tel" dir="ltr" value={phone} onChange={(event) => setPhone(event.target.value)} />
            </Field>

            <Field label="نبذة عن المتجر" error={fields.description}>
              <TextArea rows={3} value={description} onChange={(event) => setDescription(event.target.value)} />
            </Field>

            <button type="submit" className="button button--block" disabled={busy}>
              {busy ? 'بنحفظ...' : 'احفظ'}
            </button>
          </form>
        </>
      )}
    </SellerPage>
  );
}
