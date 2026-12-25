import numpy as np,soundfile as sf,json,subprocess
S='/tmp/claude-0/s/458554180177/scratchpad/'
x,sr=sf.read(S+'dfout/v48.wav'); h=480
r=np.sqrt(np.convolve(x**2,np.ones(960)/960,'same')[::h]+1e-12); db=20*np.log10(r)
pk=np.percentile(db,95); act=db>pk-25
# speech runs
runs=[];i=0
while i<len(act):
    if act[i]:
        j=i
        while j<len(act) and act[j]: j+=1
        runs.append([i*.01,j*.01]); i=j
    else: i+=1
runs=[q for q in runs if q[1]-q[0]>.04]
m=[runs[0]]
for q in runs[1:]:
    if q[0]-m[-1][1]<.15: m[-1][1]=q[1]
    else: m.append(q)
FPS=30
segs=[]
for a,b in m:
    a=max(0,a-.06); b=min(len(x)/sr,b+.09)
    a=np.floor(a*FPS)/FPS; b=np.ceil(b*FPS)/FPS
    if segs and a<segs[-1][1]: a=segs[-1][1]
    if b>a: segs.append([float(a),float(b)])
def mp(t):
    o=0
    for a,b in segs:
        if t<a: return o
        if t<=b: return o+t-a
        o+=b-a
    return o
if __name__=='__main__':
    o=0
    for a,b in segs: print(f'{a:.2f}-{b:.2f} -> {o:.2f}'); o+=b-a
    print('total',o,'pk',pk,'floor',np.percentile(db,5))
    out=[]; f=240; ramp=np.linspace(0,1,f)
    for a,b in segs:
        s=x[round(a*sr):round(b*sr)].copy(); s[:f]*=ramp; s[-f:]*=ramp[::-1]; out.append(s)
    sf.write('v_cut.wav',np.concatenate(out),sr)
    W=json.load(open(S+'words.json')); 
    for w in W: print(w[0],round(mp(w[1]),2),round(mp(w[2]),2),end=' | ')
    json.dump(segs,open('segs.json','w'))
