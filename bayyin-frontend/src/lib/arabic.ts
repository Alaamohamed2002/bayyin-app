/** جمع عربي مبني على العدد: 1، 2، 3-10، 11 وأكتر. */
function arabicCount(n: number, forms: { one: string; two: string; few: string; many: string }) {
  if (n === 1) return forms.one;
  if (n === 2) return forms.two;
  if (n >= 3 && n <= 10) return `${n} ${forms.few}`;
  return `${n} ${forms.many}`;
}

export const productCount = (n: number) => arabicCount(n, { one: 'منتج واحد', two: 'منتجان', few: 'منتجات', many: 'منتج' });
export const storeCount = (n: number) => arabicCount(n, { one: 'متجر واحد', two: 'متجرين', few: 'متاجر', many: 'متجر' });
export const orderCount = (n: number) => arabicCount(n, { one: 'طلب واحد', two: 'طلبين', few: 'طلبات', many: 'طلب' });
export const pieceCount = (n: number) => arabicCount(n, { one: 'قطعة واحدة', two: 'قطعتين', few: 'قطع', many: 'قطعة' });
