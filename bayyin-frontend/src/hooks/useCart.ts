import { useCallback, useEffect, useMemo, useState } from 'react';

export type CartLine = {
  productId: number;
  name: string;
  price: number;
  shipping: number;
  image: string | null;
  storeName: string;
  storeSlug?: string;
  color: string;
  quantity: number;
};

const STORAGE_KEY = 'bayyin-cart-v1';

function readCart(): CartLine[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as CartLine[]) : [];
  } catch {
    return [];
  }
}

export const lineTotal = (line: CartLine) => line.price * line.quantity + line.shipping;

export function groupLines(lines: CartLine[]) {
  const groups: { key: string; storeName: string; storeSlug?: string; lines: CartLine[] }[] = [];
  for (const line of lines) {
    const key = line.storeSlug ?? line.storeName;
    const found = groups.find((group) => group.key === key);
    if (found) found.lines.push(line);
    else groups.push({ key, storeName: line.storeName, storeSlug: line.storeSlug, lines: [line] });
  }
  return groups;
}

export function useCart() {
  const [lines, setLines] = useState<CartLine[]>(readCart);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(lines));
    } catch {
      /* التخزين ممتلئ أو ممنوع: السلة تفضل في الذاكرة */
    }
  }, [lines]);

  const add = useCallback((line: CartLine) => {
    setLines((current) => {
      const index = current.findIndex(
        (item) => item.productId === line.productId && item.color === line.color,
      );
      if (index === -1) return [...current, line];
      const next = [...current];
      next[index] = { ...next[index], quantity: next[index].quantity + line.quantity };
      return next;
    });
  }, []);

  const setQuantity = useCallback((productId: number, color: string, quantity: number) => {
    setLines((current) =>
      current.map((line) =>
        line.productId === productId && line.color === color
          ? { ...line, quantity: Math.max(1, Math.min(50, quantity)) }
          : line,
      ),
    );
  }, []);

  const remove = useCallback((productId: number, color: string) => {
    setLines((current) =>
      current.filter((line) => !(line.productId === productId && line.color === color)),
    );
  }, []);

  const clear = useCallback(() => setLines([]), []);

  const count = useMemo(() => lines.reduce((total, line) => total + line.quantity, 0), [lines]);
  const subtotal = useMemo(
    () => lines.reduce((total, line) => total + line.price * line.quantity, 0),
    [lines],
  );
  const shippingTotal = useMemo(() => lines.reduce((total, line) => total + line.shipping, 0), [lines]);

  return {
    lines,
    count,
    subtotal,
    shippingTotal,
    total: subtotal + shippingTotal,
    add,
    setQuantity,
    remove,
    clear,
  };
}
