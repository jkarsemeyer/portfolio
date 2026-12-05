"""Adapt The Cube artifact's index.html for hosting at jacobkarsemeijer.com/cube/.

Usage: python3 tools/cube_patch.py <artifact index.html> public/cube/index.html

1. Card images: the artifact's dt/ and gl/ sheets sit behind Claude sign-in,
   so full-size card art is loaded from Scryfall by card id instead.
2. Clean URLs: /cube/, /cube/collection, /cube/update, /cube/card/<card-name>
   instead of #collection / #card-123. Old # links still work.
   public/_redirects serves these paths from /cube/index.html.
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf8').read()

def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit(f'patch anchor not found {c}x (expected {n}): {a[:70]!r}')
    s = s.replace(a, b)

def fnrepl(name, body):
    global s
    a = s.index('function ' + name + '('); i = s.index('{', a); depth = 0
    for j in range(i, len(s)):
        if s[j] == '{': depth += 1
        elif s[j] == '}':
            depth -= 1
            if depth == 0: break
    s = s[:a] + body + s[j + 1:]

# 1. Scryfall images
fnrepl('prefetchDetail', "function prefetchDetail(c){ if(!c||!c.disp||prefetched.has(c.disp)) return; prefetched.add(c.disp); const im=new Image(); im.src=scry(c.disp,'f'); }")
fnrepl('detailBg', "function detailBg(c,key){ if(!c.dt||!key||c.dt[3][key]==null) return null; const [id,face]=key.split(':'); return `background-image:url(${scry(id,face)});background-size:100% 100%;background-position:center`; }")
fnrepl('galBg', "function galBg(look){ return `background-image:url(${scry(look.rep,'f')});background-size:100% 100%;background-position:center`; }")
a = s.index('const prefetched')
s = s[:a] + "const scry=(id,face,size)=>`https://cards.scryfall.io/${size||'normal'}/${face==='b'?'back':'front'}/${id[0]}/${id[1]}/${id}.jpg`;\n" + s[a:]

# 2. Clean URLs
rep('<head>', '<head><base href="/cube/">')
CU = r"""const CU={
  slug:n=>n.split(' // ')[0].toLowerCase().replace(/['’]/g,'').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,''),
  view:v=>v==='cube'?'/cube/':'/cube/'+v,
  card:i=>{ const c=byI[i]; return c?'/cube/card/'+CU.slug(c.n):'/cube/'; },
  cur(){ const h=location.hash.slice(1); if(h) return h;
    const p=decodeURIComponent(location.pathname.replace(/^\/cube\/?/,'').replace(/\/$/,''));
    if(!p) return 'cube';
    const m=/^card\/(.+)$/.exec(p);
    if(m){ const c=Object.values(byI).find(c=>c&&CU.slug(c.n)===m[1]); return c?'card-'+c.i:'cube'; }
    return p; }
};
"""
rep('const VIEWS=', CU + 'const VIEWS=')
rep("if(push&&location.hash.slice(1)!==v){ try{history.replaceState(null,'','#'+v)}catch(e){location.hash=v} }",
    "if(push&&(location.pathname!==CU.view(v)||location.hash)){ try{history.replaceState(null,'',CU.view(v))}catch(e){} }")
rep("history.replaceState(null,'','#card-'+i)", "history.replaceState(null,'',CU.card(i))")
rep("history.replaceState(null,'','#card-'+n.i)", "history.replaceState(null,'',CU.card(n.i))")
rep("history.replaceState(null,'','#'+view)", "history.replaceState(null,'',CU.view(view))")
rep("function route(){ const h=location.hash.slice(1);", "function route(){ const h=CU.cur();")
rep("const h=location.hash.slice(1);\n  setView(VIEWS.includes(h)?h:store.get('view','cube'),false);\n  route();",
    "const h=CU.cur();   setView(VIEWS.includes(h)?h:'cube',false);   route();   if(location.hash&&openIdx==null){ try{history.replaceState(null,'',CU.view(view))}catch(e){} }")
rep("addEventListener('hashchange',()=>route());", "addEventListener('hashchange',()=>route()); addEventListener('popstate',()=>route());")

if s.count('dt/d') or s.count('gl/g'):
    sys.exit('artifact image sheet paths left over')
open(dst, 'w', encoding='utf8').write(s)
print('patched OK')
