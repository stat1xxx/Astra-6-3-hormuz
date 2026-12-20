import cv2,numpy as np,json,sys
f=sys.argv[1]; m=cv2.imread(f); g=cv2.cvtColor(m,cv2.COLOR_BGR2GRAY)
# water mask: dark, large connected, eroded away from coast
water=(cv2.GaussianBlur(g,(0,0),6)<45).astype(np.uint8)
water=cv2.erode(water,np.ones((25,25),np.uint8))
th=cv2.morphologyEx(g,cv2.MORPH_TOPHAT,np.ones((21,21),np.uint8))
b=((th>22)&(water>0)).astype(np.uint8)
n,lab,st,cen=cv2.connectedComponentsWithStats(b)
S=[]
for i in range(1,n):
    x,y,w,h,a=st[i]
    if a<3 or a>120: continue
    ys,xs=np.where(lab[y:y+h,x:x+w]==i)
    pts=np.stack([xs+x,ys+y],1).astype(np.float32)
    if len(pts)>=3:
        (cx,cy),(L1,L2),ang=cv2.minAreaRect(pts)
    else: cx,cy,L1,L2,ang=x+w/2,y+h/2,w,h,0
    L=max(L1,L2)+1; Wd=min(L1,L2)+1
    # reject cloud puffs: neighbourhood brightness
    y0,x0=max(0,y-25),max(0,x-25)
    nb=g[y0:y+h+25,x0:x+w+25].copy(); own=(lab[y0:y+h+25,x0:x+w+25]==i)
    nb[own]=0
    if (nb>90).mean()>0.04: continue
    S.append(dict(x=float(cx),y=float(cy),len=float(L),wid=float(Wd),ang=float(ang),area=int(a),peak=int(th[y:y+h,x:x+w].max())))
print(f,len(S))
json.dump(S,open(f.replace('.jpg','_ships.json'),'w'))
v=m.copy()
for s in S: cv2.circle(v,(int(s['x']),int(s['y'])),8,(0,255,255),1)
cv2.imwrite(f.replace('.jpg','_det.jpg'),v)
