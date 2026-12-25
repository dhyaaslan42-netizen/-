import re
s=open('thumb.py').read(); head,rest=s.split('yy,xx=np.mgrid',1)
exec(head)
crowd=f.copy()
yy,xx=np.mgrid[0:H,0:W].astype('f4'); FB=glob.glob('../font/*/*-ExtraBold.otf')[0]
exec('def mask'+rest.split('def mask',1)[1].split('m9=',1)[0])
G=np.array([.17,.92,.46],'f4')
# graphic backdrop (deliberately not a stadium scene)
r=np.exp(-(((xx-540)/620)**2+((yy-820)/620)**2)); f=np.stack([.008+.02*r,.045+.23*r,.03+.12*r],-1).astype('f4')
# printed photo strip of the original crowd footage, white border = collage panel
src=crowd[880:1560].copy(); ph=640; sl=-.10
l=src@np.array([.3,.59,.11],'f4'); src=np.clip(src*.95+.03,0,1)
ang=-5.5; M=cv2.getRotationMatrix2D((540,340),-ang*-1,1.12); M[1,2]+=1320-340
strip=cv2.warpAffine(src,M,(W,H),flags=cv2.INTER_CUBIC); sm=cv2.warpAffine(np.ones(src.shape[:2],'f4'),M,(W,H)); 
bd=np.clip(cv2.dilate(sm,np.ones((19,19)))-sm,0,1)
sm=cv2.GaussianBlur(sm,(0,0),1.2); bd=cv2.GaussianBlur(bd,(0,0),1.2)
sh=cv2.GaussianBlur(np.maximum(sm,bd),(0,0),26); f*=(1-.75*sh)[...,None]
m9=np.maximum(mask("9",830,258,1016),mask("0",830,822,990)); g=np.clip((yy-470)/580,0,1)
f=put(f,m9,np.stack([1-.10*g,1-.02*g,1-.10*g],-1),.8)
f=put(f,np.clip(sm+bd,0,1),strip*sm[...,None]+(1-sm[...,None]),.9)
# presenter: untouched pixels, scaled only
z=1.8; a=np.load('cut_a.npy'); im_=np.load('cut_im.npy').astype('f4')/255
a[:6]=0
ys,xs=np.where(a[:420]>.5); hx=xs.mean(); top=ys.min(); print('head',hx,top)
M=np.array([[z,0,540-hx*z],[0,z,770-top*z]]); P_=cv2.warpAffine(im_,M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE).clip(0,1); al=cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_CUBIC).clip(0,1); al=np.clip((al-.25)/.65,0,1)
P_=np.clip(P_*np.array([1.10,1.05,.95],'f4'),0,1); P_=np.clip(P_+.18*(P_-cv2.GaussianBlur(P_,(0,0),1.6)),0,1)
o_=cv2.GaussianBlur(cv2.dilate((al>.5).astype('f4'),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(23,23))),(0,0),1.3)
f*=(1-.8*cv2.GaussianBlur(np.roll(o_,16,0),(0,0),26))[...,None]
f=f*(1-o_[...,None])+o_[...,None]*1.0; f=f*(1-al[...,None])+P_*al[...,None]
f*=(1-.93*np.clip((yy-1330)/400,0,1)**1.1)[...,None]
f=put(f,mask("تيفو ظلّ مرفوع",150,540,446,'rtl'),np.array([1,1,1],'f4'),.9)
f=put(f,mask("دقيقة",330,540,1655,'rtl'),G,1.0)
f+=cv2.GaussianBlur(np.random.default_rng(2).normal(0,1,(H,W)).astype('f4'),(0,0),.8)[...,None]*.010
o=(f.clip(0,1)*255).astype('u1')[...,::-1]; cv2.imwrite('thumb.png',o); cv2.imwrite('thumb.jpg',o,[1,95])
cv2.imwrite('tprev.jpg',np.hstack([cv2.resize(o,(720,1280),interpolation=3),cv2.copyMakeBorder(cv2.resize(o[240:1680],(240,320),interpolation=3),0,960,20,20,0)]))
