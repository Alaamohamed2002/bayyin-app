import { HashRouter, Route, Routes } from 'react-router-dom';
import { MarketPage } from './pages/MarketPage';
import { ProductPage } from './pages/ProductPage';
import { CartPage } from './pages/CartPage';
import { CheckoutPage } from './pages/CheckoutPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { OrderPage } from './pages/OrderPage';
import { OrdersPage } from './pages/OrdersPage';
import { StorePage } from './pages/StorePage';
import { StoresPage } from './pages/StoresPage';
import { AccountPage } from './pages/AccountPage';
import { SellerStartPage } from './pages/seller/SellerStartPage';
import { SellerDashboardPage } from './pages/seller/SellerDashboardPage';
import { SellerProductsPage } from './pages/seller/SellerProductsPage';
import { SellerProductFormPage } from './pages/seller/SellerProductFormPage';
import { SellerOrdersPage } from './pages/seller/SellerOrdersPage';
import { SellerStorePage } from './pages/seller/SellerStorePage';
import { BottomNav } from './components/BottomNav';
import { AuthProvider } from './state/AuthContext';
import { CartProvider } from './state/CartContext';
import { ToastProvider } from './state/ToastContext';

export default function App() {
  return (
    <AuthProvider>
      <CartProvider>
        <ToastProvider>
          <HashRouter>
            <div className="app">
              <Routes>
                <Route path="/" element={<MarketPage />} />
                <Route path="/product/:id" element={<ProductPage />} />
                <Route path="/stores" element={<StoresPage />} />
                <Route path="/store/:slug" element={<StorePage />} />
                <Route path="/cart" element={<CartPage />} />
                <Route path="/checkout" element={<CheckoutPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/orders" element={<OrdersPage />} />
                <Route path="/order/:code" element={<OrderPage />} />
                <Route path="/account" element={<AccountPage />} />
                <Route path="/seller" element={<SellerDashboardPage />} />
                <Route path="/seller/start" element={<SellerStartPage />} />
                <Route path="/seller/orders" element={<SellerOrdersPage />} />
                <Route path="/seller/products" element={<SellerProductsPage />} />
                <Route path="/seller/products/new" element={<SellerProductFormPage />} />
                <Route path="/seller/products/:id" element={<SellerProductFormPage />} />
                <Route path="/seller/store" element={<SellerStorePage />} />
              </Routes>
              <footer className="footer">
                <div className="shell">بيّن © 2026 — السعر واضح من الأول</div>
              </footer>
              <BottomNav />
            </div>
          </HashRouter>
        </ToastProvider>
      </CartProvider>
    </AuthProvider>
  );
}
