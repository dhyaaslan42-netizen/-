import json, sys, hashlib, urllib.parse, glob
idx = {}
for f in glob.glob('work/s*.json'):
    for q, res in json.load(open(f)).items():
        for x in res: idx[x['t']] = x
STEPS = [3840, 2560, 1920, 1280, 960, 500, 330, 250]
def thumb(name, w):
    n = name.replace(' ', '_'); h = hashlib.md5(n.encode()).hexdigest(); q = urllib.parse.quote(n)
    for s in STEPS:
        if s < w and s <= 1920:
            return f'https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/{s}px-{q}'
    return f'https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}'
with open('work/dlq.txt', 'a') as f:
    for t in sys.argv[1:]:
        t = t if t.startswith('File:') else 'File:' + t
        x = idx.get(t); w = x['w'] if x else 1000
        f.write(t[5:].replace(' ', '_') + '|' + thumb(t[5:], w) + '\n'); print(t, w)
