import { createContext, useContext, type ReactNode } from 'react';
import { useCart, type CartLine } from '../hooks/useCart';

type CartValue = {
  lines: CartLine[];
  count: number;
  subtotal: number;
  shippingTotal: number;
  total: number;
  add: (line: CartLine) => void;
  setQuantity: (productId: number, color: string, quantity: number) => void;
  remove: (productId: number, color: string) => void;
  clear: () => void;
};

const CartContext = createContext<CartValue | null>(null);

export function CartProvider({ children }: { children: ReactNode }) {
  const cart = useCart();
  return <CartContext.Provider value={cart}>{children}</CartContext.Provider>;
}

export function useCartContext() {
  const value = useContext(CartContext);
  if (!value) throw new Error('useCartContext must be used inside CartProvider');
  return value;
}
