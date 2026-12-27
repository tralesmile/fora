from PIL import Image
import numpy as np,sys
from ludo import ALL
def crop(n,size=900):
    im=Image.open(f'out/{n}.png').convert('RGBA'); a=np.array(im)[...,3]; ys,xs=np.where(a>235); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
    s=int(max(x1-x0,(y1-y0))*1.12); cx,cy=(x0+x1)/2,(y0+y1)/2; c=Image.new('RGBA',(s,s)); c.paste(im,(int(s/2-cx),int(s/2-cy)))
    # shadows fade before the edge so no straight cut shows
    b=np.array(c); h,w=b.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; d=np.minimum.reduce([xx,yy,w-1-xx,h-1-yy])/(w*.16); f=np.clip(d,0,1); al=b[...,3].astype(float); b[...,3]=np.where(al>235,al,al*f).astype('uint8')
    return Image.fromarray(b).resize((size,size),Image.LANCZOS)
if __name__=='__main__':
    if sys.argv[1]=='sheet':
        cs=['#ffbf2b','#ff6b4a','#8fd3f4','#ffa9cf','#5cc98b','#b9a3f7','#ffe45c']; S=Image.new('RGB',(7*260,3*260))
        for i,n in enumerate(ALL): t=Image.new('RGB',(260,260),cs[(i*3+i//7)%7]); im=crop(n,250); t.paste(im,(5,5),im); S.paste(t,(i%7*260,i//7*260))
        S.save('/tmp/sheet.jpg')
    else:
        for n in ALL: crop(n).save(f'{sys.argv[1]}/{n}.webp',quality=84,method=6)
