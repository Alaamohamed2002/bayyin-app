import type { ReactNode } from 'react';
import { Link, Navigate, NavLink } from 'react-router-dom';
import { AppHeader } from '../../components/AppHeader';
import { useAuth } from '../../state/AuthContext';

const TABS = [
  { to: '/seller', label: 'لوحة التحكم', end: true },
  { to: '/seller/orders', label: 'الطلبات', end: false },
  { to: '/seller/products', label: 'منتجاتي', end: false },
  { to: '/seller/store', label: 'المتجر', end: false },
];

function Shell({ children }: { children: ReactNode }) {
  return (
    <>
      <AppHeader />
      <main className="shell">{children}</main>
    </>
  );
}

function CustomerOnly() {
  return (
    <Shell>
      <div className="state" style={{ marginTop: 16 }}>
        <h3>الحساب ده حساب عميل</h3>
        <p>عشان تفتح متجر على بيّن، لازم حساب بائع. البائع بيضيف منتجاته ويستقبل الطلبات ويغيّر حالتها.</p>
        <Link to="/register?role=seller" className="button">
          اعمل حساب بائع
        </Link>
      </div>
    </Shell>
  );
}

export function SellerPage({
  title,
  children,
  action,
}: {
  title: string;
  children: ReactNode;
  action?: ReactNode;
}) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <Shell>
        <div className="skeleton" style={{ height: 200, marginTop: 16 }} />
      </Shell>
    );
  }
  if (!user) return <Navigate to="/login?next=/seller" replace />;
  if (user.role !== 'seller') return <CustomerOnly />;
  if (!user.has_store) return <Navigate to="/seller/start" replace />;

  return (
    <Shell>
      <nav className="seller-tabs" aria-label="أقسام البائع">
        {TABS.map((tab) => (
          <NavLink key={tab.to} to={tab.to} end={tab.end} className="seller-tabs__item">
            {tab.label}
          </NavLink>
        ))}
      </nav>
      <div className="page-head">
        <h1>{title}</h1>
        {action}
      </div>
      {children}
    </Shell>
  );
}

export { Shell as SellerShell, CustomerOnly as SellerCustomerOnly };
