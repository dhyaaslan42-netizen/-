import json, re, numpy as np, torch, torchaudio
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
MID = "jonatasgrosman/wav2vec2-large-xlsr-53-arabic"
proc = Wav2Vec2Processor.from_pretrained(MID); model = Wav2Vec2ForCTC.from_pretrained(MID).eval()
vocab = proc.tokenizer.get_vocab(); print(sorted(vocab.keys()))
words = json.load(open('work/words_final.json'))
spoken = {'الـ١١': 'الحداعش', 'إبرة': 'ابره'}
def norm(w):
    w = spoken.get(w, w)
    w = re.sub(r'[ً-ْـ]', '', w)  # harakat, shadda, tatweel
    w = re.sub(r'[^ء-ي]', '', w)
    out = ''.join(c for c in w if c in vocab)
    if out != w: print('dropped chars in', w, '->', out)
    return out
toks = [norm(w['w']) for w in words]
a = torch.from_numpy(np.fromfile('work/vo16.f32', np.float32))
with torch.inference_mode():
    lp = torch.log_softmax(model(proc(a.numpy(), sampling_rate=16000, return_tensors='pt').input_values).logits, -1)[0]
T = lp.shape[0]; dur = len(a) / 16000; fr = dur / T
sep = vocab.get('|', None)
ids = []; wid = []
for k, t in enumerate(toks):
    for c in t: ids.append(vocab[c]); wid.append(k)
blank = vocab.get('<pad>', 0)
ali, scores = torchaudio.functional.forced_align(lp[None], torch.tensor([ids]), blank=blank)
ali = ali[0].numpy(); scores = scores[0].exp().numpy()
# map frames to target positions
spans = torchaudio.functional.merge_tokens(torch.tensor(ali), torch.tensor(scores))
assert len(spans) == len(ids)
res = []
for k in range(len(toks)):
    ss = [s for s, w in zip(spans, wid) if w == k]
    st, en = ss[0].start * fr, ss[-1].end * fr
    sc = float(np.mean([s.score for s in ss]))
    res.append((st, en, sc))
for w, (st, en, sc) in zip(words, res):
    w['cs'], w['ce'], w['cscore'] = round(st, 3), round(en, 3), round(sc, 3)
    print(f"{w['s']:6.2f} {st:6.2f} {en:6.2f} {sc:.2f} {w['w']}")
json.dump(words, open('work/words_ctc.json', 'w'), ensure_ascii=False, indent=1)
print('frame', fr)
