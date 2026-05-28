/* global React */
(function() {
const { useState, useEffect, useRef, useMemo } = React;

// =============== Routing helpers ===============
function parseHash() {
  const h = (window.location.hash || '#/').replace(/^#/, '');
  const [path, qs] = h.split('?');
  const params = new URLSearchParams(qs || '');
  return { path: path || '/', params };
}
function navigate(to) {
  window.location.hash = '#' + to;
}
function useRoute() {
  const [route, setRoute] = useState(parseHash());
  useEffect(() => {
    const onHash = () => {
      setRoute(parseHash());
      window.scrollTo({ top: 0, behavior: 'instant' });
    };
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);
  return route;
}

// =============== Toasts ===============
const ToastCtx = React.createContext(() => {});
function ToastHost({ children }) {
  const [toasts, setToasts] = useState([]);
  const push = (msg) => {
    const id = Math.random().toString(36).slice(2);
    setToasts((t) => [...t, { id, msg }]);
    setTimeout(() => setToasts((t) => t.filter(x => x.id !== id)), 2400);
  };
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toast-region">
        {toasts.map(t => (
          <div className="toast" key={t.id}>
            <span className="check">✓</span> {t.msg}
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}
function useToast() { return React.useContext(ToastCtx); }

// =============== Icons ===============
function Icon({ name, size = 14 }) {
  const props = { width: size, height: size, viewBox: '0 0 16 16', fill: 'none', stroke: 'currentColor', strokeWidth: 1.5, strokeLinecap: 'round', strokeLinejoin: 'round' };
  switch (name) {
    case 'search': return <svg {...props}><circle cx="7" cy="7" r="4.5"/><path d="m10.5 10.5 3 3"/></svg>;
    case 'sparkle': return <svg {...props}><path d="M8 2v3M8 11v3M2 8h3M11 8h3M4.5 4.5l2 2M9.5 9.5l2 2M11.5 4.5l-2 2M6.5 9.5l-2 2"/></svg>;
    case 'arrow': return <svg {...props}><path d="M3 8h10M9 4l4 4-4 4"/></svg>;
    case 'github': return <svg {...props} fill="currentColor" stroke="none"><path d="M8 .5C3.85.5.5 3.85.5 8c0 3.3 2.14 6.1 5.1 7.09.37.07.51-.16.51-.36 0-.18-.01-.65-.01-1.28-2.08.45-2.52-1-2.52-1-.34-.86-.83-1.09-.83-1.09-.68-.46.05-.45.05-.45.75.05 1.15.77 1.15.77.67 1.14 1.75.81 2.18.62.07-.48.26-.81.48-1-1.66-.19-3.41-.83-3.41-3.7 0-.82.29-1.49.77-2.01-.08-.19-.33-.95.07-1.99 0 0 .63-.2 2.06.77.6-.17 1.24-.25 1.87-.25.64 0 1.27.08 1.87.25 1.43-.97 2.06-.77 2.06-.77.41 1.04.15 1.8.07 1.99.48.52.77 1.19.77 2.01 0 2.88-1.75 3.51-3.42 3.69.27.23.51.69.51 1.39 0 1-.01 1.81-.01 2.06 0 .2.14.43.51.36C13.36 14.1 15.5 11.3 15.5 8c0-4.15-3.35-7.5-7.5-7.5z"/></svg>;
    case 'copy': return <svg {...props}><rect x="5" y="5" width="9" height="9" rx="1"/><path d="M3 11V3a1 1 0 0 1 1-1h7"/></svg>;
    case 'check': return <svg {...props}><path d="M3 8.5l3 3 7-7"/></svg>;
    case 'close': return <svg {...props}><path d="M3 3l10 10M13 3 3 13"/></svg>;
    case 'share': return <svg {...props}><circle cx="3.5" cy="8" r="1.5"/><circle cx="12.5" cy="3.5" r="1.5"/><circle cx="12.5" cy="12.5" r="1.5"/><path d="M5 7l6-3M5 9l6 3"/></svg>;
    case 'down': return <svg {...props}><path d="M4 6l4 4 4-4"/></svg>;
    case 'grid': return <svg {...props}><rect x="2" y="2" width="5" height="5"/><rect x="9" y="2" width="5" height="5"/><rect x="2" y="9" width="5" height="5"/><rect x="9" y="9" width="5" height="5"/></svg>;
    case 'list': return <svg {...props}><path d="M3 4h10M3 8h10M3 12h10"/></svg>;
    case 'trend': return <svg {...props}><path d="M2 11l4-4 3 3 5-6M9 4h4v4"/></svg>;
    case 'x': return <svg {...props} width={size * 0.85} height={size * 0.85}><path d="M3.5 3.5l9 9M12.5 3.5l-9 9"/></svg>;
    default: return null;
  }
}

// =============== Header ===============
function Header({ route }) {
  const inputRef = useRef(null);
  const onSubmit = (e) => {
    e.preventDefault();
    const q = inputRef.current.value.trim();
    navigate('/catalog' + (q ? `?q=${encodeURIComponent(q)}` : ''));
  };
  const isActive = (p) => route.path === p || (p === '/catalog' && route.path.startsWith('/catalog'));
  return (
    <header className="site-header">
      <div className="container row">
        <a href="#/" className="wordmark" aria-label="CATO Registry">
          <span className="mark">C</span>
          <span className="name">Registry</span>
          <span className="sub">CATO · INTERNAL</span>
        </a>
        <div className="header-mid" style={{display:'flex', alignItems:'center', gap:24}}>
          <nav className="nav-links">
            <a href="#/catalog" className={isActive('/catalog') ? 'active' : ''}>Browse</a>
            <a href="#/publish" className={isActive('/publish') ? 'active' : ''}>Publish</a>
            <a href="#/dashboard" className={isActive('/dashboard') ? 'active' : ''}>Dashboard</a>
          </nav>
          <form className="header-search" onSubmit={onSubmit}>
            <span className="mag"><Icon name="search" size={14}/></span>
            <input
              ref={inputRef}
              placeholder="Search the registry…"
              defaultValue={route.params.get('q') || ''}
            />
            <span className="spark" title="Semantic search — Phase 2"><Icon name="sparkle" size={12}/></span>
          </form>
        </div>
        <div className="header-right">
          <button className="signin-btn">Sign in</button>
        </div>
      </div>
    </header>
  );
}

// =============== Footer ===============
function Footer() {
  return (
    <footer className="site-footer">
      <div className="container">
        <div className="row">
          <div>
            <p className="tag-line">An internal record of everything the institute is building.</p>
            <p className="muted" style={{maxWidth:'42ch'}}>Browse skills, agents, MCP servers, scripts, libraries, and prompts shipped by CATO staff — and the install command for each.</p>
          </div>
          <div>
            <h5>The registry</h5>
            <a href="#/">About</a>
            <a href="#/publish">How to publish</a>
            <a href="#/style-guide">Style guide</a>
            <a href="#/">Report an issue</a>
          </div>
          <div>
            <h5>For leadership</h5>
            <a href="#/dashboard">Dashboard</a>
            <a href="#/admin">Admin</a>
            <a href="#/">Coverage gaps</a>
          </div>
          <div>
            <h5>Get involved</h5>
            <a href="#/publish">Publish an asset</a>
            <a href="#/">Suggest a tag</a>
            <a href="#/">Office hours</a>
          </div>
        </div>
        <div className="meta">
          <span>CATO Asset Registry · build v0.7.3 · deployed 2026-05-26 14:22 UTC</span>
          <span>Internal use only · ✦ AI summaries reviewed quarterly</span>
        </div>
      </div>
    </footer>
  );
}

// =============== Type Monogram ===============
function TypeMono({ type, size = 'md' }) {
  const t = window.TYPES[type];
  if (!t) return null;
  const cls = size === 'sm' ? 'type-mono sm' : size === 'lg' ? 'type-mono lg' : 'type-mono';
  return <span className={cls} style={{ '--accent': t.accent, background: 'var(--ink-2)' }}>{t.mono}</span>;
}

// =============== Asset Card ===============
function AssetCard({ asset }) {
  const t = window.TYPES[asset.type];
  const go = (e) => { if (!e.target.closest('a,button')) navigate(`/asset/${asset.slug}`); };
  return (
    <a href={`#/asset/${asset.slug}`} className="asset-card" style={{'--accent': t.accent}} onClick={go}>
      <div className="ac-top">
        <div className="ac-type-row">
          <TypeMono type={asset.type} size="sm"/>
          <span className="chip">{t.label}</span>
        </div>
        <span className="muted-2" style={{fontFamily:'var(--mono)', fontSize:10, color:'rgba(250,250,247,0.4)', letterSpacing:'0.04em'}}>v{asset.version}</span>
      </div>
      <div>
        <h3 className="ac-title">{asset.title}</h3>
        <p className="ac-summary">{asset.summary}</p>
      </div>
      <div className="ac-tags">
        {asset.tags.slice(0,3).map(tg => <span className="ac-tag" key={tg}>#{tg}</span>)}
        {asset.tags.length > 3 && <span className="ac-tag">+{asset.tags.length - 3}</span>}
      </div>
      <div className="ac-foot">
        <span className="author">
          <span className="av" style={{background: t.accent, color: 'var(--paper)'}}>{asset.author.av}</span>
          {asset.author.handle}
        </span>
        <span className="installs">
          {asset.installs30.toLocaleString()} installs · {asset.updated}
        </span>
      </div>
    </a>
  );
}

// =============== Asset Row (list view) ===============
function AssetRow({ asset }) {
  return (
    <div className="asset-row" onClick={() => navigate(`/asset/${asset.slug}`)}>
      <TypeMono type={asset.type} />
      <div className="ar-name">
        <strong>{asset.title}</strong>
        <span className="sum">{asset.summary}</span>
      </div>
      <span className="ar-meta">{window.TYPES[asset.type].label}</span>
      <span className="ar-meta">{asset.installs30.toLocaleString()} installs</span>
      <span className="ar-meta">{asset.updated}</span>
    </div>
  );
}

// =============== Command block ===============
function Cmd({ cmd, block, lang }) {
  const [copied, setCopied] = useState(false);
  const push = useToast();
  const onCopy = (e) => {
    e.stopPropagation();
    navigator.clipboard.writeText(cmd).catch(()=>{});
    setCopied(true);
    push('Copied install command');
    setTimeout(() => setCopied(false), 1500);
  };
  if (block) {
    return (
      <div className="cmd-block">
        <button className={`copy ${copied ? 'copied' : ''}`} onClick={onCopy}>{copied ? 'Copied' : 'Copy'}</button>
        <code dangerouslySetInnerHTML={{ __html: highlightJson(cmd) }} />
      </div>
    );
  }
  return (
    <div className="cmd">
      <code>{cmd}</code>
      <button className={`copy ${copied ? 'copied' : ''}`} onClick={onCopy}>{copied ? '✓ Copied' : 'Copy'}</button>
    </div>
  );
}

function highlightJson(s) {
  if (!s) return '';
  return s
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/("[^"]+")(\s*:)/g, '<span class="json-key">$1</span>$2')
    .replace(/:\s*("(?:[^"\\]|\\.)*")/g, ': <span class="json-str">$1</span>')
    .replace(/:\s*(\d+(?:\.\d+)?)/g, ': <span class="json-num">$1</span>');
}

// Tiny markdown renderer (good enough for sample README content)
function renderMd(md) {
  if (!md) return '';
  let s = md;
  // code fences first
  s = s.replace(/```(\w+)?\n([\s\S]*?)```/g, (_, lang, code) => {
    return `<pre><code>${code.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}</code></pre>`;
  });
  // headings
  s = s.replace(/^### (.+)$/gm, '<h3>$1</h3>');
  s = s.replace(/^## (.+)$/gm, '<h2>$1</h2>');
  s = s.replace(/^# (.+)$/gm, '<h1>$1</h1>');
  // blockquotes
  s = s.replace(/^> (.+)$/gm, '<blockquote>$1</blockquote>');
  // bold/italic/inline code
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/\*([^*]+)\*/g, '<em>$1</em>');
  s = s.replace(/`([^`]+)`/g, '<code>$1</code>');
  // lists
  s = s.replace(/(?:^|\n)((?:- .+\n?)+)/g, (m, block) => {
    const items = block.trim().split('\n').map(l => l.replace(/^- /, '')).map(li => `<li>${li}</li>`).join('');
    return `\n<ul>${items}</ul>\n`;
  });
  s = s.replace(/(?:^|\n)((?:\d+\. .+\n?)+)/g, (m, block) => {
    const items = block.trim().split('\n').map(l => l.replace(/^\d+\. /, '')).map(li => `<li>${li}</li>`).join('');
    return `\n<ol>${items}</ol>\n`;
  });
  // paragraphs — wrap top-level non-block lines
  s = s.split(/\n{2,}/).map(blk => {
    if (/^\s*<(h\d|ul|ol|pre|blockquote)/.test(blk)) return blk;
    if (!blk.trim()) return '';
    return `<p>${blk.replace(/\n/g, '<br>')}</p>`;
  }).join('\n');
  return s;
}

window.CatoUI = {
  useRoute, navigate, useToast, ToastHost,
  Header, Footer, Icon, TypeMono,
  AssetCard, AssetRow, Cmd, highlightJson, renderMd,
};
})();
