import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, formatPrice } from '../api/client';
import { useApi } from '../hooks/useApi';
import { AppHeader } from '../components/AppHeader';
import { BackIcon, CheckIcon } from '../components/Icons';
import { ErrorState } from '../components/States';
import { useCartContext } from '../state/CartContext';
import { useToast } from '../state/ToastContext';

export function ProductPage() {
  const { id } = useParams<{ id: string }>();
  const { add } = useCartContext();
  const { show } = useToast();

  const { data: product, loading, error, reload } = useApi(
    (signal) => api.product(id ?? '', signal),
    [id],
  );

  const [color, setColor] = useState('');
  const [quantity, setQuantity] = useState(1);
  const [imageIndex, setImageIndex] = useState(0);

  useEffect(() => {
    if (!product) return;
    setColor(product.colors[0]?.name ?? '');
    setQuantity(1);
    setImageIndex(0);
  }, [product]);

  if (loading) {
    return (
      <>
        <AppHeader />
        <main className="shell">
          <div className="product">
            <div className="skeleton" style={{ aspectRatio: '1 / 1' }} />
            <div className="skeleton" style={{ height: 320 }} />
          </div>
        </main>
      </>
    );
  }

  if (error || !product) {
    return (
      <>
        <AppHeader />
        <main className="shell">
          <ErrorState message={error ?? 'المنتج مش موجود.'} onRetry={reload} />
        </main>
      </>
    );
  }

  const images = product.images.length > 0 ? product.images : product.primary_image ? [product.primary_image] : [];
  const currentImage = images[imageIndex] ?? images[0];
  const shipping = Number(product.shipping_price);
  const outOfStock = product.stock === 0;

  const handleAdd = () => {
    add({
      productId: product.id,
      name: product.name,
      price: Number(product.price),
      shipping,
      image: currentImage?.thumb_url ?? null,
      storeName: product.store.name,
      storeSlug: product.store.slug,
      color,
      quantity,
    });
    show(`اتضاف «${product.name}» للسلة`);
  };

  return (
    <>
      <AppHeader />
      <main className="shell">
        <nav className="crumbs" aria-label="مسار التصفح">
          <Link to="/" aria-label="رجوع للسوق">
            <BackIcon />
          </Link>
          <span>السوق</span>
          <span>/</span>
          <span>{product.category.name}</span>
        </nav>

        <div className="product">
          <div className="gallery">
            <div className="gallery__main">
              {currentImage ? (
                <img
                  src={currentImage.url}
                  alt={currentImage.alt_text || product.name}
                  width={currentImage.width || undefined}
                  height={currentImage.height || undefined}
                />
              ) : (
                <div className="card__media--empty" style={{ height: '100%' }}>
                  <span>لسه مفيش صورة</span>
                </div>
              )}
            </div>
            {images.length > 1 && (
              <div className="gallery__thumbs">
                {images.map((image, index) => (
                  <button
                    key={image.id}
                    type="button"
                    className="gallery__thumb"
                    aria-pressed={index === imageIndex}
                    onClick={() => setImageIndex(index)}
                    aria-label={`صورة ${index + 1}`}
                  >
                    <img src={image.thumb_url} alt="" loading="lazy" />
                  </button>
                ))}
              </div>
            )}
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div>
              <h1 className="product__title">{product.name}</h1>
              <p className="product__meta">
                {product.store.name} · {product.store.city_label}
              </p>
            </div>

            <div className="price-block">
              <div className="price-row">
                <span>السعر</span>
                <b>{formatPrice(product.price)} ج.م</b>
              </div>
              <div className="price-row">
                <span>الشحن</span>
                {shipping === 0 ? <span className="price-row__free">مجاني</span> : <b>{formatPrice(shipping)} ج.م</b>}
              </div>
              <div className="price-row price-row--total">
                <span>الإجمالي النهائي</span>
                <b>{formatPrice(product.final_price)} ج.م</b>
              </div>
            </div>

            {product.description && <p className="product__desc">{product.description}</p>}

            {product.colors.length > 0 && (
              <div className="option-row">
                <span className="option-row__label">اللون</span>
                {product.colors.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className="swatch"
                    aria-pressed={color === item.name}
                    onClick={() => setColor(item.name)}
                  >
                    {item.name}
                  </button>
                ))}
              </div>
            )}

            <div className="option-row">
              <span className="option-row__label">الكمية</span>
              <div className="stepper">
                <button
                  type="button"
                  onClick={() => setQuantity((value) => Math.max(1, value - 1))}
                  disabled={quantity <= 1}
                  aria-label="تقليل الكمية"
                >
                  −
                </button>
                <span aria-live="polite">{quantity}</span>
                <button
                  type="button"
                  onClick={() => setQuantity((value) => Math.min(product.stock, value + 1))}
                  disabled={quantity >= product.stock}
                  aria-label="زيادة الكمية"
                >
                  +
                </button>
              </div>
              <span className="option-row__label" style={{ fontWeight: 600 }}>
                {outOfStock ? 'نفد من المخزون' : `متاح ${product.stock} قطعة`}
              </span>
            </div>

            <div className="ship-info">
              <div className="price-row">
                <span>التوصيل</span>
                <b>2 إلى 4 أيام</b>
              </div>
              <div className="price-row">
                <span>بيتشحن من</span>
                <b>{product.store.city_label}</b>
              </div>
              <div className="price-row">
                <span>الإرجاع</span>
                <b>خلال 14 يوم</b>
              </div>
            </div>

            <div className="buy-bar">
              <div className="buy-bar__inner">
                <p className="buy-bar__note">
                  <CheckIcon size={13} /> الدفع عند الاستلام
                </p>
                <button type="button" className="button" onClick={handleAdd} disabled={outOfStock}>
                  {outOfStock ? 'نفد من المخزون' : 'أضف إلى السلة'}
                </button>
              </div>
            </div>
          </div>
        </div>
      </main>
    </>
  );
}
