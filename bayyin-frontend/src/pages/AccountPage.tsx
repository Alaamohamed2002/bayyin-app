import { Link, Navigate, useNavigate } from 'react-router-dom';
import { formatDate } from '../api/client';
import { AppHeader } from '../components/AppHeader';
import { useAuth } from '../state/AuthContext';
import { useToast } from '../state/ToastContext';

export function AccountPage() {
  const { user, loading, logout } = useAuth();
  const { show } = useToast();
  const navigate = useNavigate();

  if (loading) {
    return (
      <>
        <AppHeader />
        <main className="shell">
          <div className="skeleton" style={{ height: 200, marginTop: 16 }} />
        </main>
      </>
    );
  }

  if (!user) return <Navigate to="/login?next=/account" replace />;

  const signOut = async () => {
    await logout();
    show('خرجت من الحساب');
    navigate('/', { replace: true });
  };

  return (
    <>
      <AppHeader />
      <main className="shell">
        <div className="page-head">
          <h1>حسابي</h1>
        </div>

        <div className="account">
          <section className="panel">
            <h2 className="panel__title">{user.full_name}</h2>
            <div className="price-row">
              <span>الإيميل</span>
              <b dir="ltr">{user.email}</b>
            </div>
            <div className="price-row">
              <span>الموبايل</span>
              <b dir="ltr">{user.phone || 'مش متسجل'}</b>
            </div>
            <div className="price-row">
              <span>معانا من</span>
              <b>{formatDate(user.date_joined)}</b>
            </div>
          </section>

          <Link to="/orders" className="button button--ghost button--block">
            طلباتي
          </Link>
          <Link to="/cart" className="button button--ghost button--block">
            السلة
          </Link>
          <button type="button" className="button button--block" onClick={signOut}>
            خروج
          </button>
        </div>
      </main>
    </>
  );
}
