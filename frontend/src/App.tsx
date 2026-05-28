import { lazy, Suspense, useEffect } from "react";
import { Link, Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { Footer } from "./components/Footer";
import { Header } from "./components/Header";
import { LoadingState } from "./components/LoadingState";
import { ToastHost } from "./components/Toast";

const Home = lazy(() => import("./pages/Home").then((m) => ({ default: m.Home })));
const Catalog = lazy(() => import("./pages/Catalog").then((m) => ({ default: m.Catalog })));
const AssetDetail = lazy(() => import("./pages/AssetDetail").then((m) => ({ default: m.AssetDetail })));
const Login = lazy(() => import("./pages/Login").then((m) => ({ default: m.Login })));
const Publish = lazy(() => import("./pages/Publish").then((m) => ({ default: m.Publish })));
const MyAssets = lazy(() => import("./pages/MyAssets").then((m) => ({ default: m.MyAssets })));
const Dashboard = lazy(() => import("./pages/Dashboard").then((m) => ({ default: m.Dashboard })));

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  }, [pathname]);
  return null;
}

function TagRedirect() {
  const { tag = "" } = useParams<{ tag: string }>();
  return <Navigate to={`/catalog?tag=${encodeURIComponent(tag)}`} replace />;
}

function ComingNext() {
  const { pathname } = useLocation();
  return (
    <div className="container" style={{ padding: "120px 0", textAlign: "center" }}>
      <div className="eyebrow" style={{ marginBottom: 8 }}>
        Coming in this prototype
      </div>
      <h1 style={{ fontSize: 44, marginBottom: 12 }}>{pathname}</h1>
      <p className="muted" style={{ maxWidth: "48ch", margin: "0 auto 24px" }}>
        This prototype focuses on Home, Catalog, and Asset Detail with a working Install drawer.
        The other surfaces in the spec (Publish, My assets, Dashboard, Profile, Login) come next.
      </p>
      <Link className="btn btn-primary" to="/">
        Back to home
      </Link>
    </div>
  );
}

export default function App() {
  return (
    <ToastHost>
      <ScrollToTop />
      <Header />
      <main>
        <Suspense fallback={<LoadingState label="Loading page…" />}>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/catalog" element={<Catalog />} />
            <Route path="/asset/:slug" element={<AssetDetail />} />
            <Route path="/tag/:tag" element={<TagRedirect />} />
            <Route path="/login" element={<Login />} />
            <Route path="/publish" element={<Publish />} />
            <Route path="/my-assets" element={<MyAssets />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="*" element={<ComingNext />} />
          </Routes>
        </Suspense>
      </main>
      <Footer />
    </ToastHost>
  );
}
