import React, { useEffect, useMemo, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { TEMPLATES_BASE, getDefaultJsonHeaders } from './config';

const catalog = {
  fashion: [
    { id: 'fashion-hero', name: 'Fashion Hero + Grid', img: '/images/templates/fashion-hero.jpg', features: ['Hero banner', 'Product grid', 'Lookbook section'], price: 299 },
    { id: 'fashion-minimal', name: 'Minimal Apparel', img: '/images/templates/fashion-minimal.jpg', features: ['Minimal nav', 'Collections', 'Newsletter'], price: 249 },
  ],
  electronics: [
    { id: 'electronics-pro', name: 'Electronics Pro', img: '/images/templates/electronics-pro.jpg', features: ['Specs table', 'Accessory bundles', 'Support FAQ'], price: 349 },
    { id: 'electronics-minimal', name: 'Gadget Minimal', img: '/images/templates/electronics-minimal.jpg', features: ['Card grid', 'Promo banners', 'Store locator'], price: 299 },
  ],
  blog: [
    { id: 'blog-clean', name: 'Clean Blog', img: '/images/templates/blog-clean.jpg', features: ['Article list', 'Tags', 'RSS'], price: 199 },
    { id: 'blog-magazine', name: 'Magazine Style', img: '/images/templates/blog-mag.jpg', features: ['Featured posts', 'Category sections', 'Newsletter'], price: 219 },
  ],
  government: [
    { id: 'gov-portal', name: 'Gov Portal', img: '/images/templates/gov-portal.jpg', features: ['Service directory', 'Announcements', 'Forms'], price: 499 },
    { id: 'gov-accessible', name: 'Accessible Info', img: '/images/templates/gov-accessible.jpg', features: ['WCAG focus', 'High contrast', 'Search'], price: 549 },
  ],
  'food-store': [
    { id: 'food-restaurant', name: 'Restaurant Classic', img: '/images/templates/food-restaurant.jpg', features: ['Menu pages', 'Reservations', 'Gallery'], price: 279 },
    { id: 'food-grocery', name: 'Grocery Grid', img: '/images/templates/food-grocery.jpg', features: ['Category filters', 'Promo banners', 'Store locator'], price: 299 },
    { id: 'food-bakery', name: 'Bakery Delight', img: '/images/templates/food-bakery.jpg', features: ['Product showcase', 'Order form', 'Instagram feed'], price: 259 },
  ],
  'furniture-store': [
    { id: 'furn-showroom', name: 'Showroom Catalog', img: '/images/templates/furniture-showroom.jpg', features: ['Collection pages', 'Room sets', 'Specs table'], price: 329 },
    { id: 'furn-minimal', name: 'Minimal Decor', img: '/images/templates/furniture-minimal.jpg', features: ['Clean grid', 'Lookbook', 'Wishlist'], price: 299 },
    { id: 'furn-luxe', name: 'Luxe Furnishings', img: '/images/templates/furniture-luxe.jpg', features: ['Hero carousel', 'Featured sets', 'Contact'], price: 379 },
  ],
};

function CategoryTemplates() {
  const { category } = useParams();
  const navigate = useNavigate();
  const [previewItem, setPreviewItem] = useState(null);
  const [remoteItems, setRemoteItems] = useState(null); // null: not loaded; []: loaded empty
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Templates API base from env via src/config.js (optional)

  useEffect(() => {
    async function fetchTemplates() {
      if (!TEMPLATES_BASE) {
        setRemoteItems(null);
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const res = await fetch(`${TEMPLATES_BASE}/catalog?category=${encodeURIComponent(category)}`, {
          headers: getDefaultJsonHeaders(),
        });
        const text = await res.text();
        let data;
        try {
          data = JSON.parse(text);
        } catch (e) {
          setError('Failed to parse templates response');
          setRemoteItems([]);
          return;
        }
        let itemsPayload = Array.isArray(data.items) ? data.items : undefined;
        if (!itemsPayload && data.body) {
          try {
            const inner = typeof data.body === 'string' ? JSON.parse(data.body) : data.body;
            if (Array.isArray(inner.items)) itemsPayload = inner.items;
          } catch {}
        }
        if (!itemsPayload) {
          setError('Templates not found in response');
          setRemoteItems([]);
          return;
        }
        const normalized = itemsPayload.map((it) => ({
          id: String(it.id ?? it.templateId ?? `${category}-${Math.random().toString(36).slice(2)}`),
          name: String(it.name ?? it.title ?? 'Template'),
          features: Array.isArray(it.features) ? it.features : [],
          img: it.image || it.img || `/images/templates/${category}.jpg`,
          price: Number(it.price ?? 0),
        }));
        setRemoteItems(normalized);
      } catch (err) {
        console.error('Fetch templates failed:', err);
        setError('Failed to load templates');
        setRemoteItems([]);
      } finally {
        setLoading(false);
      }
    }
    fetchTemplates();
  }, [category]);

  const list = useMemo(() => {
    if (Array.isArray(remoteItems)) return remoteItems;
    return catalog[category] || [];
  }, [remoteItems, category]);

  const addToCart = (item) => {
    const cart = JSON.parse(localStorage.getItem('shoppingCart') || '[]');
    const existingIndex = cart.findIndex((c) => c.id === item.id);
    if (existingIndex >= 0) {
      cart[existingIndex].quantity = (cart[existingIndex].quantity || 1) + 1;
    } else {
      cart.push({
        id: item.id,
        name: `${item.name} (${category})`,
        price: item.price,
        image: item.img,
        quantity: 1,
        type: 'template',
      });
    }
    localStorage.setItem('shoppingCart', JSON.stringify(cart));
    const subtotal = cart.reduce((sum, it) => sum + (it.price || 0) * (it.quantity || 1), 0);
    localStorage.setItem('totalAmount', String(subtotal));
    navigate('/cart', { state: { cart } });
  };

  return (
    <div style={{ maxWidth: '1000px', margin: '0 auto', padding: '24px' }}>
      <h1 style={{ textTransform: 'capitalize' }}>{category} Templates</h1>
      {loading && (<p style={{ color: '#6c757d' }}>Loading templates...</p>)}
      {error && (<p style={{ color: 'crimson' }}>{error}</p>)}
      {list.length === 0 ? (
        <p style={{ color: '#6c757d' }}>No templates found for this category.</p>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 16 }}>
          {list.map(item => (
            <div key={item.id} style={{ border: '1px solid #e9ecef', borderRadius: 10, overflow: 'hidden', boxShadow: '0 2px 8px rgba(0,0,0,0.06)' }}>
              <div style={{ height: 160, background: `url(${item.img}) center/cover, #dee2e6` }} />
              <div style={{ padding: 12 }}>
                <h3 style={{ margin: '0 0 6px 0' }}>{item.name}</h3>
                <ul style={{ margin: 0, paddingLeft: 18, color: '#495057' }}>
                  {item.features.map((f, i) => (<li key={i}>{f}</li>))}
                </ul>
                <div style={{ marginTop: 8, fontWeight: 600 }}>${item.price}</div>
                <div style={{ marginTop: 10 }}>
                  <button style={{ background: '#6f42c1', color: '#fff', border: 'none', borderRadius: 6, padding: '8px 12px', cursor: 'pointer' }} onClick={() => setPreviewItem(item)}>Preview</button>
                  <button style={{ marginLeft: 8, background: '#0d6efd', color: '#fff', border: 'none', borderRadius: 6, padding: '8px 12px', cursor: 'pointer' }} onClick={() => addToCart(item)}>Add to Cart</button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
      <p style={{ marginTop: 16, color: '#6c757d' }}>Replace images by adding files under `/public/images/templates/` with the same names.</p>
      <div style={{ marginTop: 12 }}>
        <Link to="/templates">← Back to Categories</Link>
      </div>

      {previewItem && (
        <div
          role="dialog"
          aria-modal="true"
          style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }}
          onClick={() => setPreviewItem(null)}
        >
          <div
            style={{ width: 'min(90vw, 900px)', background: '#fff', borderRadius: 12, overflow: 'hidden', boxShadow: '0 8px 24px rgba(0,0,0,0.2)' }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', gap: 16, padding: 16 }}>
              <div style={{ flex: 2, background: '#f7f7f7', display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: 360 }}>
                <img src={previewItem.img} alt={previewItem.name} style={{ maxWidth: '100%', maxHeight: '100%' }} />
              </div>
              <div style={{ flex: 1 }}>
                <h3 style={{ marginTop: 0 }}>{previewItem.name}</h3>
                <div style={{ margin: '8px 0', fontWeight: 600 }}>${previewItem.price}</div>
                <p style={{ color: '#555' }}>Features:</p>
                <ul style={{ paddingLeft: 18, margin: '8px 0', color: '#555' }}>
                  {previewItem.features.map((f, i) => (<li key={i}>{f}</li>))}
                </ul>
                <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
                  <button style={{ padding: '8px 12px' }} onClick={() => addToCart(previewItem)}>Add to Cart</button>
                  <button style={{ padding: '8px 12px' }} onClick={() => setPreviewItem(null)}>Close</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default CategoryTemplates;
