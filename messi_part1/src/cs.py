import requests, sys, json
S = requests.Session(); S.headers['User-Agent'] = 'DocReelResearch/1.0 (educational edit)'
def search(q, n=25):
    r = S.get('https://commons.wikimedia.org/w/api.php', params=dict(action='query', format='json', generator='search', gsrsearch=q, gsrnamespace=6, gsrlimit=n, prop='imageinfo', iiprop='url|size|extmetadata|mime', iiurlwidth=1600)).json()
    res = []
    for p in (r.get('query', {}).get('pages', {}) or {}).values():
        ii = p['imageinfo'][0]; md = ii.get('extmetadata', {})
        res.append((p['title'], ii['width'], ii['height'], md.get('LicenseShortName', {}).get('value'), md.get('DateTimeOriginal', {}).get('value', '')[:40]))
    return res
for q in sys.argv[1:]:
    print('==', q)
    for x in search(q): print('  ', x)
