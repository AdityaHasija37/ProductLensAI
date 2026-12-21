import { useEffect, useRef, useState } from "react";
import { signOut, useSession } from "./auth";
import { ButtonLink, Link, Logo, ToastProvider } from "./components/ui";
import { api, navigate, useLoad, usePath } from "./lib";
import { AboutPage } from "./pages/About";
import { ExamplePage } from "./pages/Example";
import { HomePage } from "./pages/Home";
import { MyResearchPage } from "./pages/MyResearch";
import { NewResearchPage } from "./pages/NewResearch";
import { SavedItemPage } from "./pages/Saved";
import { SharedPage } from "./pages/Shared";
import { AuthConfirmPage, SignInPage } from "./pages/SignIn";

const GITHUB = "https://github.com/AdityaHasija37/ProductLensAI";
const PORTFOLIO = "https://adityahasija.vercel.app/";
const NAV: [string, string][] = [["/", "Home"], ["/new", "New Research"], ["/research", "My Research"], ["/about", "About"]];

function route(path: string) {
  let m: RegExpMatchArray | null;
  if (path === "/") return <HomePage />;
  if (path === "/new") return <NewResearchPage key="new" />;
  if ((m = path.match(/^\/new\/([\w-]+)$/))) return <NewResearchPage key={m[1]} draftId={m[1]} />;
  if (path === "/research") return <MyResearchPage />;
  if ((m = path.match(/^\/research\/([0-9a-f-]{36})$/))) return <SavedItemPage key={m[1]} id={m[1]} />;
  if ((m = path.match(/^\/s\/([A-Za-z0-9_-]{24,64})$/))) return <SharedPage key={m[1]} token={m[1]} />;
  if (path === "/signin") return <SignInPage />;
  if (path === "/auth/confirm") return <AuthConfirmPage />;
  if (path === "/about") return <AboutPage />;
  if ((m = path.match(/^\/examples\/([\w-]+)$/))) return <ExamplePage key={m[1]} id={m[1]} />;
  return <NotFound />;
}

function NotFound() {
  useEffect(() => {
    document.title = "Not found · ProductLens AI";
  }, []);
  return (
    <div className="wrap page read stack">
      <h1 className="h1">Page not found</h1>
      <p className="muted">That address doesn't exist. Try the home page or the example brief.</p>
      <div className="row"><ButtonLink to="/">Home</ButtonLink><ButtonLink to="/examples/saved-cart-reminders" variant="secondary">Example brief</ButtonLink></div>
    </div>
  );
}

function current(path: string, to: string) {
  if (to === "/") return path === "/";
  if (to === "/new") return path.startsWith("/new");
  return path.startsWith(to);
}

function Account() {
  const session = useSession();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const path = usePath();
  useEffect(() => setOpen(false), [path]);
  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === "Escape" : !ref.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);

  if (!session) return <Link to="/signin" aria-current={path === "/signin" ? "page" : undefined}>Sign in</Link>;
  return (
    <div className="account" ref={ref}>
      <button className="btn btn-ghost btn-sm" aria-expanded={open} aria-haspopup="true" onClick={() => setOpen((o) => !o)}>
        Account
      </button>
      {(
        <div className="account-menu" hidden={!open}>
          <div className="who">Signed in as<br /><strong style={{ color: "var(--ink)" }}>{session.user.email}</strong></div>
          <Link to="/research" className="btn btn-ghost btn-sm">My Research</Link>
          <button className="btn btn-ghost btn-sm" onClick={async () => { await signOut(); navigate("/"); }}>Sign out</button>
        </div>
      )}
    </div>
  );
}

export function App() {
  const path = usePath();
  const [menu, setMenu] = useState(false);
  const [config] = useLoad(() => api.config(), []); // also switches sign-in on when the server has accounts
  useEffect(() => {
    setMenu(false);
    if (path === "/") document.title = "ProductLens AI · Validate product ideas with evidence";
    document.getElementById("main")?.focus({ preventScroll: true });
  }, [path]);

  return (
    <ToastProvider>
      <a className="skip" href="#main">Skip to content</a>
      <div className="preview-bar">
        <div className="wrap">
          <span><strong>ProductLens 2.0</strong> · development preview, continued after the course</span>
          <span>Live research is off · <a href="/academic/">The evaluated INFO 7375 version is at /academic/</a></span>
        </div>
      </div>
      <header className="header">
        <div className="wrap" style={{ position: "relative" }}>
          <Link to="/" className="brand" aria-label="ProductLens AI home">
            <Logo /> ProductLens AI <small>2.0 preview</small>
          </Link>
          <button className="btn btn-ghost btn-sm menu-btn" aria-expanded={menu} aria-controls="nav" onClick={() => setMenu((m) => !m)}>
            {menu ? "Close" : "Menu"}
          </button>
          <nav id="nav" className={`nav${menu ? " open" : ""}`} aria-label="Main">
            {NAV.map(([to, label]) => (
              <Link key={to} to={to} aria-current={current(path, to) ? "page" : undefined}>{label}</Link>
            ))}
            {config?.accounts.enabled && <Account />}
          </nav>
        </div>
      </header>
      <main id="main" tabIndex={-1} style={{ outline: "none" }}>{route(path)}</main>
      <footer className="footer">
        <div className="wrap footer-grid">
          <div className="stack-sm">
            <div className="row" style={{ gap: 10, color: "var(--ink)", fontWeight: 650 }}><Logo size={22} /> ProductLens AI</div>
            <p>Built by <a href={PORTFOLIO} target="_blank" rel="noopener noreferrer" style={{ display: "inline", color: "var(--ink)" }}>Aditya Hasija</a>.</p>
            <p className="small">
              ProductLens 2.0 is continued development. The evaluated INFO 7375 submission is preserved unchanged at{" "}
              <a href="/academic/" style={{ display: "inline" }}>/academic/</a> and in the tagged release on GitHub.
            </p>
          </div>
          <div>
            <h4>Product</h4>
            {NAV.map(([to, label]) => <Link key={to} to={to}>{label}</Link>)}
            <Link to="/examples/saved-cart-reminders">Example brief</Link>
          </div>
          <div>
            <h4>Elsewhere</h4>
            <a href={GITHUB} target="_blank" rel="noopener noreferrer">GitHub</a>
            <a href={PORTFOLIO} target="_blank" rel="noopener noreferrer">Portfolio</a>
            <a href="/academic/">Academic version (INFO 7375)</a>
          </div>
        </div>
      </footer>
    </ToastProvider>
  );
}
