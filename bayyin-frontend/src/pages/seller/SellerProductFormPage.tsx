import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api, ApiError, formatPrice } from '../../api/client';
import { Field, FormError, TextArea, TextInput } from '../../components/Form';
import { useApi } from '../../hooks/useApi';
import { useToast } from '../../state/ToastContext';
import { SellerPage } from './SellerPage';

export function SellerProductFormPage() {
  const { id } = useParams();
  const isNew = !id;
  const navigate = useNavigate();
  const { show } = useToast();

  const { data: categories } = useApi((signal) => api.categories(signal), []);
  const { data: product, error: loadError, reload } = useApi(
    (signal) => (isNew ? Promise.resolve(null) : api.sellerProduct(id!, signal)),
    [id],
  );

  const [name, setName] = useState('');
  const [category, setCategory] = useState('');
  const [description, setDescription] = useState('');
  const [price, setPrice] = useState('');
  const [shipping, setShipping] = useState('45');
  const [stock, setStock] = useState('10');
  const [colors, setColors] = useState('');
  const [active, setActive] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [fields, setFields] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!product) return;
    setName(product.name);
    setCategory(String(product.category));
    setDescription(product.description);
    setPrice(product.price);
    setShipping(product.shipping_price);
    setStock(String(product.stock));
    setColors(product.color_names.join('، '));
    setActive(product.is_active);
  }, [product]);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setFields({});
    const body = {
      name: name.trim(),
      category: Number(category),
      description: description.trim(),
      price,
      shipping_price: shipping,
      stock: Number(stock),
      is_active: active,
      colors: colors
        .split(/[,،\n]/)
        .map((item) => item.trim())
        .filter(Boolean),
    };
    try {
      if (isNew) {
        const created = await api.createProduct(body);
        show('المنتج اتضاف. ضيف صورته دلوقتي.');
        navigate(`/seller/products/${created.id}`, { replace: true });
      } else {
        await api.updateProduct(id!, body);
        show('التعديلات اتحفظت');
        reload();
      }
    } catch (caught) {
      if (caught instanceof ApiError) {
        setError(caught.message);
        setFields(caught.fields);
      } else {
        setError('حصلت مشكلة. جرّب تاني.');
      }
    } finally {
      setBusy(false);
    }
  };

  const upload = async (file: File) => {
    if (!product) return;
    setUploading(true);
    try {
      await api.uploadProductImage(product.id, file, product.images.length === 0);
      show('الصورة اترفعت');
      reload();
    } catch (caught) {
      show((caught as Error).message);
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const makePrimary = async (imageId: number) => {
    if (!product) return;
    try {
      await api.setPrimaryImage(product.id, imageId);
      show('الصورة بقت الأساسية');
      reload();
    } catch (caught) {
      show((caught as Error).message);
    }
  };

  const removeImage = async (imageId: number) => {
    if (!product) return;
    try {
      await api.deleteProductImage(product.id, imageId);
      show('الصورة اتمسحت');
      reload();
    } catch (caught) {
      show((caught as Error).message);
    }
  };

  const hide = async () => {
    if (!product) return;
    try {
      await api.hideProduct(product.id);
      show('المنتج اتخبى من السوق');
      navigate('/seller/products', { replace: true });
    } catch (caught) {
      show((caught as Error).message);
    }
  };

  return (
    <SellerPage
      title={isNew ? 'منتج جديد' : 'تعديل المنتج'}
      action={
        <Link to="/seller/products" className="link-button">
          رجوع للمنتجات
        </Link>
      }
    >
      {loadError && <p className="form-error">{loadError}</p>}

      <form className="form" onSubmit={submit} noValidate>
        <FormError message={error} />

        <Field label="اسم المنتج" error={fields.name}>
          <TextInput value={name} onChange={(event) => setName(event.target.value)} invalid={Boolean(fields.name)} required />
        </Field>

        <Field label="القسم" error={fields.category}>
          <select
            className={`input${fields.category ? ' input--invalid' : ''}`}
            value={category}
            onChange={(event) => setCategory(event.target.value)}
            required
          >
            <option value="">اختار القسم</option>
            {(categories ?? []).map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </Field>

        <Field label="الوصف" hint="اختياري، بس بيساعد العميل يقرر." error={fields.description}>
          <TextArea rows={3} value={description} onChange={(event) => setDescription(event.target.value)} />
        </Field>

        <div className="form-grid">
          <Field label="السعر (ج.م)" error={fields.price}>
            <TextInput
              type="number"
              inputMode="decimal"
              min="1"
              step="1"
              dir="ltr"
              value={price}
              onChange={(event) => setPrice(event.target.value)}
              invalid={Boolean(fields.price)}
              required
            />
          </Field>
          <Field label="الشحن (ج.م)" hint="بيتحسب مرة واحدة للطلب." error={fields.shipping_price}>
            <TextInput
              type="number"
              inputMode="decimal"
              min="0"
              step="1"
              dir="ltr"
              value={shipping}
              onChange={(event) => setShipping(event.target.value)}
              invalid={Boolean(fields.shipping_price)}
              required
            />
          </Field>
        </div>

        <div className="form-grid">
          <Field label="المخزون" error={fields.stock}>
            <TextInput
              type="number"
              inputMode="numeric"
              min="0"
              step="1"
              dir="ltr"
              value={stock}
              onChange={(event) => setStock(event.target.value)}
              invalid={Boolean(fields.stock)}
              required
            />
          </Field>
          <Field label="الألوان" hint="افصل بينهم بفاصلة." error={fields.colors}>
            <TextInput value={colors} onChange={(event) => setColors(event.target.value)} placeholder="أسود، بيج" />
          </Field>
        </div>

        <label className="check-row">
          <input type="checkbox" checked={active} onChange={(event) => setActive(event.target.checked)} />
          <span>ظاهر في السوق</span>
        </label>

        {price && (
          <p className="fine-print">
            العميل هيشوف {formatPrice(Number(price) + Number(shipping || 0))} ج.م — السعر {formatPrice(price)} والشحن{' '}
            {formatPrice(shipping || 0)}.
          </p>
        )}

        <button type="submit" className="button button--block" disabled={busy}>
          {busy ? 'بنحفظ...' : isNew ? 'ضيف المنتج' : 'احفظ التعديلات'}
        </button>
      </form>

      {!isNew && product && (
        <section className="panel" style={{ marginTop: 14 }}>
          <h2 className="panel__title">الصور</h2>
          <p className="fine-print">6 صور بالكتير. أول صورة بتبقى الأساسية أوتوماتيك.</p>

          {product.images.length > 0 && (
            <div className="imgs">
              {product.images.map((image) => (
                <div className={`imgcell${image.is_primary ? ' imgcell--primary' : ''}`} key={image.id}>
                  <img src={image.thumb_url} alt={image.alt_text} />
                  <div className="imgcell__actions">
                    {image.is_primary ? (
                      <span className="imgcell__badge">الأساسية</span>
                    ) : (
                      <button type="button" className="link-button" onClick={() => makePrimary(image.id)}>
                        خليها الأساسية
                      </button>
                    )}
                    <button type="button" className="link-button link-button--danger" onClick={() => removeImage(image.id)}>
                      امسح
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            hidden
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void upload(file);
            }}
          />
          <button
            type="button"
            className="button button--ghost button--block"
            disabled={uploading || product.images.length >= 6}
            onClick={() => fileRef.current?.click()}
          >
            {uploading ? 'بنرفع الصورة...' : product.images.length >= 6 ? 'الحد الأقصى 6 صور' : 'ارفع صورة'}
          </button>
        </section>
      )}

      {!isNew && product && (
        <div className="seller-danger">
          <button type="button" className="link-button link-button--danger" onClick={hide}>
            اخفي المنتج من السوق
          </button>
          <p className="fine-print">المنتج مش بيتمسح من الداتابيز، الطلبات القديمة بتفضل شايفاه.</p>
        </div>
      )}
    </SellerPage>
  );
}
