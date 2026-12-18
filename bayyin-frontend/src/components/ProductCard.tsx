import { Link } from 'react-router-dom';
import { formatPrice } from '../api/client';
import type { Product } from '../api/types';

export function ProductCard({ product }: { product: Product }) {
  const image = product.primary_image;
  const badge = product.stock === 0 ? 'نفد' : product.low_stock ? `فاضل ${product.stock} قطع` : null;

  return (
    <article className="card">
      <Link to={`/product/${product.id}`} className={`card__media${image ? '' : ' card__media--empty'}`}>
        {image ? (
          <img
            src={image.thumb_url}
            alt={image.alt_text || product.name}
            width={image.width || undefined}
            height={image.height || undefined}
            loading="lazy"
            decoding="async"
          />
        ) : (
          <span>لسه مفيش صورة</span>
        )}
        {badge && <span className={`badge${product.stock === 0 ? ' badge--out' : ''}`}>{badge}</span>}
      </Link>

      <div className="card__body">
        <Link to={`/product/${product.id}`} className="card__name">
          {product.name}
        </Link>
        <span className="card__store">
          {product.store.name} · {product.store.city_label}
        </span>
        <span className="card__price">
          <b>{formatPrice(product.final_price)}</b>
          <span>ج.م</span>
        </span>
        <span className={`card__ship${Number(product.shipping_price) === 0 ? ' card__ship--free' : ''}`}>
          {Number(product.shipping_price) === 0 ? 'شحن مجاني' : `شامل شحن ${formatPrice(product.shipping_price)} ج.م`}
        </span>
      </div>
    </article>
  );
}
