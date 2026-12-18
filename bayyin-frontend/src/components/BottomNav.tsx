import { NavLink } from 'react-router-dom';
import { HomeIcon, StoreIcon, CartIcon, GridIcon, UserIcon } from './Icons';
import { useCartContext } from '../state/CartContext';

export function BottomNav() {
  const { count } = useCartContext();

  return (
    <nav className="bottom-nav" aria-label="التنقل السريع">
      <NavLink to="/" end className="bottom-nav__item">
        <HomeIcon />
        الرئيسية
      </NavLink>
      <NavLink to="/stores" className="bottom-nav__item">
        <StoreIcon />
        المتاجر
      </NavLink>
      <NavLink to="/cart" className="bottom-nav__item">
        <CartIcon size={19} />
        السلة{count > 0 ? ` (${count})` : ''}
      </NavLink>
      <NavLink to="/seller" className="bottom-nav__item">
        <GridIcon />
        متجري
      </NavLink>
      <NavLink to="/account" className="bottom-nav__item">
        <UserIcon />
        حسابي
      </NavLink>
    </nav>
  );
}
