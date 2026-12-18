import { Link, useNavigate } from 'react-router-dom';
import { formatPrice } from '../api/client';
import { groupLines, lineTotal } from '../hooks/useCart';
import { AppHeader } from '../components/AppHeader';
import { useCartContext } from '../state/CartContext';
import { useAuth } from '../state/AuthContext';
import { pieceCount } from '../lib/arabic';

export function CartPage() {
  const { lines, count, subtotal, shippingTotal, total, setQuantity, remove } = useCartContext();
  const { user } = useAuth();
  const navigate = useNavigate();
  const groups = groupLines(lines);

  return (
    <>
      <AppHeader />
      <main className="shell">
        <div className="page-head">
          <h1>السلة</h1>
          {count > 0 && <span className="count">{pieceCount(count)}</span>}
        </div>

        {lines.length === 0 ? (
          <div className="state">
            <h3>السلة فاضية</h3>
            <p>لسه محطتش حاجة. اتفرج على السوق وابدأ من عروض النهاردة.</p>
            <Link to="/" className="button">
              اتفرج على السوق
            </Link>
          </div>
        ) : (
          <div className="cart">
            <div className="cart__main">
              {groups.map((group) => (
                <section key={group.key} className="cart-group">
                  <header className="cart-group__head">
                    {group.storeSlug ? (
                      <Link to={`/store/${group.storeSlug}`}>{group.storeName}</Link>
                    ) : (
                      <span>{group.storeName}</span>
                    )}
                    <span className="cart-group__note">بيتشحن من المتجر</span>
                  </header>

                  {group.lines.map((line) => (
                    <article key={`${line.productId}-${line.color}`} className="line">
                      <Link to={`/product/${line.productId}`} className="line__media">
                        {line.image ? <img src={line.image} alt="" loading="lazy" /> : <span>لسه مفيش صورة</span>}
                      </Link>

                      <div className="line__body">
                        <Link to={`/product/${line.productId}`} className="line__name">
                          {line.name}
                        </Link>
                        {line.color && <span className="line__meta">اللون: {line.color}</span>}
                        <span className="line__meta">
                          {formatPrice(line.price)} ج.م للقطعة
                          {line.shipping > 0
                            ? ` + شحن ${formatPrice(line.shipping)} ج.م`
                            : ' + شحن مجاني'}
                        </span>

                        <div className="line__actions">
                          <div className="stepper">
                            <button
                              type="button"
                              onClick={() => setQuantity(line.productId, line.color, line.quantity - 1)}
                              disabled={line.quantity <= 1}
                              aria-label="تقليل الكمية"
                            >
                              −
                            </button>
                            <span aria-live="polite">{line.quantity}</span>
                            <button
                              type="button"
                              onClick={() => setQuantity(line.productId, line.color, line.quantity + 1)}
                              disabled={line.quantity >= 50}
                              aria-label="زيادة الكمية"
                            >
                              +
                            </button>
                          </div>
                          <button
                            type="button"
                            className="link-button"
                            onClick={() => remove(line.productId, line.color)}
                          >
                            شيل من السلة
                          </button>
                        </div>
                      </div>

                      <div className="line__total">
                        <b>{formatPrice(lineTotal(line))}</b>
                        <span>ج.م</span>
                      </div>
                    </article>
                  ))}
                </section>
              ))}
            </div>

            <aside className="cart__aside">
              <div className="price-block">
                <div className="price-row">
                  <span>إجمالي المنتجات</span>
                  <b>{formatPrice(subtotal)} ج.م</b>
                </div>
                <div className="price-row">
                  <span>الشحن</span>
                  <b>{formatPrice(shippingTotal)} ج.م</b>
                </div>
                <div className="price-row price-row--total">
                  <span>الإجمالي النهائي</span>
                  <b>{formatPrice(total)} ج.م</b>
                </div>
              </div>

              <p className="fine-print">الشحن بيتحسب مرة واحدة لكل منتج، مش لكل قطعة. الدفع عند الاستلام.</p>
              {groups.length > 1 && (
                <p className="fine-print">
                  السلة فيها حاجات من {groups.length} متاجر، فهيتعمل {groups.length} طلبات، وكل متجر بيشحن حاجته لوحده.
                </p>
              )}

              <button type="button" className="button button--block" onClick={() => navigate(user ? '/checkout' : '/login?next=/checkout')}>
                إتمام الطلب
              </button>
              {!user && <p className="fine-print">هنسألك تدخل بحسابك أو تعمله في الخطوة الجاية، عشان تقدر تتابع الطلب.</p>}
            </aside>
          </div>
        )}
      </main>
    </>
  );
}
