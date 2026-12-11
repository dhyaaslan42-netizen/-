# slow, polite download queue: reads work/dlq.txt lines "name|url", one request per ~25s, long backoff on 429
import requests, time, os, urllib.parse
S = requests.Session(); S.headers['User-Agent'] = 'DocReelResearch/1.0 (educational documentary edit)'
done = set()
while True:
    lines = [l.strip() for l in open('work/dlq.txt') if l.strip()] if os.path.exists('work/dlq.txt') else []
    todo = [l for l in lines if l.split('|')[0] not in done and not os.path.exists('assets/raw/' + l.split('|')[0])]
    if not todo:
        if os.path.exists('work/dlq.stop'): break
        time.sleep(10); continue
    name, url = todo[0].split('|', 1)
    back = 90
    while True:
        try: r = S.get(url, timeout=90)
        except Exception as e: print('ERR', name, str(e)[:120], flush=True); break
        print(r.status_code, len(r.content), name, flush=True)
        if r.status_code == 200 and r.headers.get('content-type', '').startswith(('image', 'video', 'application/octet', 'audio')):
            open('assets/raw/' + name, 'wb').write(r.content); break
        if r.status_code in (404, 400, 403): break
        time.sleep(back); back = min(back * 1.6, 600)
    done.add(name); time.sleep(25)
