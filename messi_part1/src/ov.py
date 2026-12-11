import requests, sys, time, json
S = requests.Session(); S.headers['User-Agent'] = 'DocReelResearch/1.0'
out = json.load(open(sys.argv[2])) if len(sys.argv) > 2 and __import__('os').path.exists(sys.argv[2]) else {}
for q in open(sys.argv[1]).read().strip().split('\n'):
    kind = 'images'
    if q.startswith('V:'): kind = 'audio'; q = q[2:]
    import re
    for i in range(6):
        r = S.get(f'https://api.openverse.org/v1/{kind}/', params=dict(q=q, page_size=20))
        if r.status_code == 429:
            m = re.search(r'in (\d+) sec', r.text); time.sleep(int(m.group(1)) + 2 if m else 30); continue
        break
    if r.status_code != 200: print('ERR', q, r.status_code, r.text[:200]); continue
    res = r.json()['results']
    out[q] = res
    print('==', q, r.json()['result_count'], flush=True)
    for x in res: print('   ', x['source'], x.get('width'), x.get('height'), x['license'], x['license_version'], '|', (x['title'] or '')[:70], '|', x['url'][:110], flush=True)
    json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
    time.sleep(1.5)
