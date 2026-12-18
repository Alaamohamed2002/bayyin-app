import { useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { ApiError } from '../api/client';
import { AppHeader } from '../components/AppHeader';
import { Field, FormError, TextInput } from '../components/Form';
import { useAuth } from '../state/AuthContext';
import { useCartContext } from '../state/CartContext';

export function LoginPage() {
  const [params] = useSearchParams();
  const next = params.get('next') ?? '';
  const { user, login } = useAuth();
  const { count } = useCartContext();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const fallback = count > 0 ? '/cart' : '/';

  if (user) return <Navigate to={next || fallback} replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email.trim(), password);
      navigate(next || fallback, { replace: true });
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'حصلت مشكلة. جرّب تاني.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <AppHeader />
      <main className="shell">
        <div className="auth">
          <h1 className="auth__title">ادخل على حسابك</h1>
          <p className="auth__sub">عشان تتابع طلباتك وتعرف هي فين.</p>

          <form className="form" onSubmit={submit} noValidate>
            <FormError message={error} />

            <Field label="الإيميل">
              <TextInput
                type="email"
                inputMode="email"
                autoComplete="email"
                dir="ltr"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </Field>

            <Field label="الباسورد">
              <TextInput
                type="password"
                autoComplete="current-password"
                dir="ltr"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </Field>

            <button type="submit" className="button button--block" disabled={busy}>
              {busy ? 'بندخل...' : 'دخول'}
            </button>
          </form>

          <p className="auth__switch">
            لسه معندكش حساب؟{' '}
            <Link to={`/register${next ? `?next=${encodeURIComponent(next)}` : ''}`}>اعمل حساب جديد</Link>
          </p>
        </div>
      </main>
    </>
  );
}
