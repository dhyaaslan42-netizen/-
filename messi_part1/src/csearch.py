import requests, sys, time, json
S = requests.Session(); S.headers['User-Agent'] = 'DocReelResearch/1.0 (educational edit; python-requests)'
def get(**p):
    for i in range(8):
        r = S.get('https://commons.wikimedia.org/w/api.php', params=dict(format='json', **p))
        if r.status_code == 200 and r.text.startswith('{'): return r.json()
        time.sleep(90 * (i + 1))
    return {}
out = {}
for q in open(sys.argv[1]).read().strip().split('\n'):
    r = get(action='query', generator='search', gsrsearch=q, gsrnamespace=6, gsrlimit=40, prop='imageinfo', iiprop='url|size|extmetadata|mime', iiurlwidth=1920)
    res = []
    for p in (r.get('query', {}).get('pages', {}) or {}).values():
        ii = p['imageinfo'][0]; md = ii.get('extmetadata', {})
        g = lambda k: (md.get(k, {}).get('value') or '')
        res.append(dict(t=p['title'], w=ii['width'], h=ii['height'], mime=ii.get('mime'), lic=g('LicenseShortName'), date=g('DateTimeOriginal')[:60], artist=g('Artist')[:200], url=ii['url'], thumb=ii.get('thumburl'), desc=g('ImageDescription')[:300]))
    out[q] = res
    print('==', q, len(res), flush=True)
    for x in res: print('   ', x['t'], x['w'], x['h'], x['lic'], x['date'][:20], flush=True)
    json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
    time.sleep(60)
