import { Link, NavLink } from 'react-router-dom';
import { CartIcon, SearchIcon, UserIcon } from './Icons';
import { useCartContext } from '../state/CartContext';
import { useAuth } from '../state/AuthContext';

type Props = {
  search?: { value: string; onChange: (value: string) => void };
};

export function AppHeader({ search }: Props) {
  const { count } = useCartContext();
  const { user } = useAuth();

  return (
    <header className="header">
      <div className="shell">
        <div className="header__row">
          <Link to="/" className="brand" aria-label="بيّن، الصفحة الرئيسية">
            <span className="brand__mark">ب✓</span>
            <span>
              <span className="brand__name">بيّن</span>
              <span className="brand__tag">السعر واضح من الأول</span>
            </span>
          </Link>

          <nav className="desktop-nav" aria-label="أقسام الموقع" style={{ marginInlineStart: 24 }}>
            <NavLink to="/" end>
              الرئيسية
            </NavLink>
            <NavLink to="/stores">المتاجر</NavLink>
            <NavLink to="/seller">بيع على بيّن</NavLink>
          </nav>

          <span className="header__spacer" />

          <Link
            to={user ? '/account' : '/login'}
            className="icon-button"
            aria-label={user ? 'حسابي' : 'دخول'}
          >
            <UserIcon />
          </Link>

          <Link to="/cart" className="icon-button" aria-label={`السلة، ${count} قطعة`}>
            <CartIcon />
            {count > 0 && <span className="icon-button__badge">{count}</span>}
          </Link>
        </div>

        {search && (
          <div className="search">
            <SearchIcon />
            <input
              type="search"
              value={search.value}
              onChange={(event) => search.onChange(event.target.value)}
              placeholder="ابحث عن منتج أو متجر..."
              aria-label="ابحث عن منتج أو متجر"
            />
          </div>
        )}
      </div>
    </header>
  );
}
