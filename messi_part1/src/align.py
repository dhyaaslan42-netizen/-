import json, numpy as np, scipy.io.wavfile as wf
words = json.load(open('work/words_large.json'))
# final verified text, token-by-token replacement of the whisper tokens (same count/order as the audio)
final = """وهو بعمر الـ١١ سنة، قالوا لأهله: ابنكم مش رح يطوّل… وحلمه بالكورة انتهى.
هالولد اليوم أعظم لاعب بالتاريخ… بس اللي صار معه بالبداية ما حدا بيعرفه.
بروساريو بالأرجنتين، كان فيه ولد صغير اسمه ليو، أصغر واحد بالفريق بس أشطرهم.
الأطباء اكتشفوا عنده نقص بهرمون النمو. طيب، والعلاج؟ إبرة كل ليلة بإجره، وسعرها حوالي ألف دولار بالشهر.
أبوه كان عامل بمصنع، فما بيقدر يأمّن ثمن العلاج.
بس القصة هون صارت أصعب…
نادي نيولز أولد بويز وقف عن دفع العلاج. ريفر بليت أعجب بميسي، بس ما قبل يدفع. كل الأبواب تسكّرت… لحد ما وصلت مكالمة من إسبانيا.
مين اللي اتصل؟ وشو اللي انكتب على المنديل غيّر كل إشي؟ تابعني عشان تعرف القصة بالجزء الثاني.""".split()
# whisper large tokens: 'بعمر','١١' -> 'الـ١١' was merged into one displayed token; whisper large had no الـ token
assert len(final) == len(words), (len(final), len(words))
sr, x = wf.read('work/vo_proc.wav'); x = x.astype(np.float32) / 32768
hop = int(0.005 * sr); n = len(x) // hop
rms = np.sqrt(np.convolve((x[:n*hop].reshape(n, hop) ** 2).mean(1), np.ones(4) / 4, 'same'))
db = 20 * np.log10(rms + 1e-9)
voiced = db > (np.percentile(db, 95) - 32)
def onset_after(t, lim):
    i = int(t / 0.005); j = int(lim / 0.005)
    while i < j and i < n and not voiced[i]: i += 1
    return i * 0.005
def offset_before(t, lim):
    i = int(t / 0.005); j = int(lim / 0.005)
    while i > j and i > 0 and not voiced[i]: i -= 1
    return i * 0.005
out = []
for k, (w, f) in enumerate(zip(words, final)):
    s, e = w['s'], w['e']
    s2 = onset_after(s, e - 0.04)
    e2 = offset_before(e, s2 + 0.04)
    out.append(dict(w=f, raw=w['w'], s=round(s2, 3), e=round(e2, 3), ws=w['s'], we=w['e']))
for o in out: print(f"{o['ws']:6.2f}->{o['s']:6.2f}  {o['we']:6.2f}->{o['e']:6.2f}  {o['raw']:>12} | {o['w']}")
json.dump(out, open('work/words_final.json', 'w'), ensure_ascii=False, indent=1)
