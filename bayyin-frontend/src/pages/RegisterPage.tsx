import { useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { ApiError } from '../api/client';
import { AppHeader } from '../components/AppHeader';
import { Field, FormError, TextInput } from '../components/Form';
import { useAuth } from '../state/AuthContext';
import { useCartContext } from '../state/CartContext';

export function RegisterPage() {
  const [params] = useSearchParams();
  const next = params.get('next') ?? '';
  const wantsSeller = params.get('role') === 'seller';
  const { user, register } = useAuth();
  const { count } = useCartContext();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [fields, setFields] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  const fallback = count > 0 ? '/cart' : '/';

  if (user) return <Navigate to={next || (wantsSeller ? '/seller/start' : fallback)} replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setFields({});
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        phone: phone.trim() || undefined,
        password,
        role: wantsSeller ? 'seller' : 'customer',
      });
      navigate(next || (wantsSeller ? '/seller/start' : fallback), { replace: true });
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
    <>
      <AppHeader />
      <main className="shell">
        <div className="auth">
          <h1 className="auth__title">اعمل حساب جديد</h1>
          <p className="auth__sub">
            {wantsSeller
              ? 'حساب بائع: بعد دقيقة تفتح متجرك وتضيف منتجاتك.'
              : 'دقيقة واحدة، وبعدها تقدر تطلب وتتابع طلبك.'}
          </p>

          <form className="form" onSubmit={submit} noValidate>
            <FormError message={error} />

            <Field label="الاسم بالكامل" error={fields.full_name}>
              <TextInput
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                autoComplete="name"
                invalid={Boolean(fields.full_name)}
                required
              />
            </Field>

            <Field label="الإيميل" error={fields.email}>
              <TextInput
                type="email"
                inputMode="email"
                autoComplete="email"
                dir="ltr"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                invalid={Boolean(fields.email)}
                required
              />
            </Field>

            <Field label="الموبايل" hint="اختياري، بس بيسهّل على المتجر يتواصل معاك." error={fields.phone}>
              <TextInput
                type="tel"
                inputMode="tel"
                autoComplete="tel"
                dir="ltr"
                placeholder="01xxxxxxxxx"
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
                invalid={Boolean(fields.phone)}
              />
            </Field>

            <Field label="الباسورد" hint="8 حروف على الأقل." error={fields.password}>
              <TextInput
                type="password"
                autoComplete="new-password"
                dir="ltr"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                invalid={Boolean(fields.password)}
                required
              />
            </Field>

            <button type="submit" className="button button--block" disabled={busy}>
              {busy ? 'بنعمل الحساب...' : 'اعمل الحساب'}
            </button>
          </form>

          <p className="auth__switch">
            عايز تبيع على بيّن؟{' '}
            <Link to={`/register?role=seller${next ? `&next=${encodeURIComponent(next)}` : ''}`}>افتح حساب بائع</Link>
          </p>

          <p className="auth__switch">
            عندك حساب؟{' '}
            <Link to={`/login${next ? `?next=${encodeURIComponent(next)}` : ''}`}>ادخل من هنا</Link>
          </p>
        </div>
      </main>
    </>
  );
}
