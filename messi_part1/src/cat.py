import requests, sys, time
S = requests.Session(); S.headers['User-Agent'] = 'DocReelResearch/1.0 (educational edit; python-requests)'
def get(**p):
    for i in range(5):
        r = S.get('https://commons.wikimedia.org/w/api.php', params=dict(format='json', **p))
        if r.status_code == 200 and r.text.startswith('{'): return r.json()
        time.sleep(3 * (i + 1))
    raise SystemExit(f'fail {r.status_code} {r.text[:200]}')
for c in sys.argv[1:]:
    print('==', c)
    cont = {}
    while True:
        r = get(action='query', list='categorymembers', cmtitle=c, cmlimit=500, **cont)
        for m in r['query']['categorymembers']: print('  ', m['title'])
        if 'continue' not in r: break
        cont = r['continue']
    time.sleep(1)
