/* global React, ReactDOM, CatoUI, Home, Catalog, AssetDetail */
(function() {
const { useEffect } = React;
const { useRoute, Header, Footer, ToastHost } = CatoUI;

function App() {
  const route = useRoute();

  // Default to home + redirect /tag/x -> /catalog?tag=x
  useEffect(() => {
    if (!window.location.hash) {
      window.location.hash = '#/';
    }
    if (route.path.startsWith('/tag/')) {
      const tag = decodeURIComponent(route.path.slice('/tag/'.length));
      window.location.hash = `#/catalog?tag=${encodeURIComponent(tag)}`;
    }
  }, [route.path]);

  let page;
  if (route.path === '/' || route.path === '') {
    page = <Home/>;
  } else if (route.path === '/catalog') {
    page = <Catalog/>;
  } else if (route.path.startsWith('/asset/')) {
    const slug = route.path.slice('/asset/'.length);
    page = <AssetDetail slug={slug}/>;
  } else if (route.path.startsWith('/tag/')) {
    page = null;
  } else {
    page = (
      <div className="container" style={{padding:'120px 0', textAlign:'center'}}>
        <div className="eyebrow" style={{marginBottom:8}}>Coming in this prototype</div>
        <h1 style={{fontSize:44, marginBottom:12}}>{route.path}</h1>
        <p className="muted" style={{maxWidth:'48ch', margin:'0 auto 24px'}}>
          This prototype focuses on Home, Catalog, and Asset Detail with a working Install drawer.
          The other surfaces in the spec (Publish, My assets, Dashboard, Profile, Login) come next.
        </p>
        <a className="btn btn-primary" href="#/">Back to home</a>
      </div>
    );
  }

  return (
    <ToastHost>
      <Header route={route}/>
      <main>{page}</main>
      <Footer/>
    </ToastHost>
  );
}

ReactDOM.createRoot(document.getElementById('root')).render(<App/>);
})();
