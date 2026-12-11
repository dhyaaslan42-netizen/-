import hashlib, requests, sys, os, time, urllib.parse
S = requests.Session(); S.headers['User-Agent'] = 'DocReelResearch/1.0 (educational edit)'
def url(name, w=None):
    n = name.replace(' ', '_'); h = hashlib.md5(n.encode()).hexdigest()
    q = urllib.parse.quote(n)
    if w: return f'https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/{w}px-{q}'
    return f'https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}'
os.makedirs('assets/raw', exist_ok=True)
for name in sys.argv[1:]:
    out = 'assets/raw/' + name.replace(' ', '_')
    if os.path.exists(out): print('have', out); continue
    u = name if name.startswith('http') else url(name)
    if name.startswith('http'): out = 'assets/raw/' + urllib.parse.unquote(name.split('/')[-1])
    for i in range(8):
        r = S.get(u, timeout=60)
        print(r.status_code, len(r.content), u[:120], flush=True)
        if r.status_code == 200: open(out, 'wb').write(r.content); break
        time.sleep(15 * (i + 1))
    time.sleep(1)
