import cv2,numpy as np,json,sys
f=sys.argv[1]; m=cv2.imread(f); g=cv2.cvtColor(m,cv2.COLOR_BGR2GRAY)
water=(cv2.GaussianBlur(g,(0,0),10)<60).astype(np.uint8)
water=cv2.erode(water,np.ones((41,41),np.uint8))
th=cv2.morphologyEx(g,cv2.MORPH_TOPHAT,np.ones((45,45),np.uint8))
b=((th>18)&(water>0)).astype(np.uint8)
b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
n,lab,st,cen=cv2.connectedComponentsWithStats(b)
S=[]
for i in range(1,n):
    x,y,w,h,a=st[i]
    if a<6 or a>900: continue
    ys,xs=np.where(lab[y:y+h,x:x+w]==i)
    pts=np.stack([xs+x,ys+y],1).astype(np.float32)
    (cx,cy),(L1,L2),ang=cv2.minAreaRect(pts)
    L=max(L1,L2)+1; Wd=min(L1,L2)+1
    y0,x0=max(0,y-40),max(0,x-40)
    nb=g[y0:y+h+40,x0:x+w+40].copy(); nb[lab[y0:y+h+40,x0:x+w+40]==i]=0
    if (nb>90).mean()>0.03: continue
    if L/Wd<1.6 and L>8: continue   # round blobs = cloud bits
    S.append(dict(x=float(cx),y=float(cy),len_m=float(L*10),wid_m=float(Wd*10),ang=float(ang),area=int(a)))
L=np.array([s['len_m'] for s in S])
print(f,len(S),'len pct',np.percentile(L,[10,25,50,75,90,99]).round(0) if len(L) else '')
for lo,hi,name in [(0,120,'small'),(120,200,'handy/product'),(200,250,'Aframax'),(250,300,'Suezmax'),(300,400,'VLCC'),(400,9999,'?')]:
    print(name,int(((L>=lo)&(L<hi)).sum()))
json.dump(S,open(f.replace('.jpg','_ships.json'),'w'))
