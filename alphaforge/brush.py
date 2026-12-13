"""Alpha and color brush replay, including legacy radius-based strokes."""
import numpy as np
from PIL import Image, ImageDraw

class AlphaBrush:
    def __init__(self, image, original):
        self.pixels=np.array(image)
        self.original=np.array(original)
        self.alpha=self.pixels[:,:,3].astype(np.float32)
        self.rgb=self.pixels[:,:,:3].astype(np.float64)
    def apply(self, stroke):
        self._apply(stroke)
        if len(stroke)==4:
            self.rgb[:]=self.pixels[:,:,:3]
            return
        x,y,size=stroke[:3]
        h,w=self.alpha.shape
        left=x-(size-1)//2
        top=y-(size-1)//2
        x0=max(0,left)
        y0=max(0,top)
        x1=min(w,left+size)
        y1=min(h,top+size)
        if x1<=x0 or y1<=y0:
            return
        if len(stroke)!=9:
            self.rgb[y0:y1,x0:x1]=self.pixels[y0:y1,x0:x1,:3]
        self.pixels[y0:y1,x0:x1,3]=np.rint(self.alpha[y0:y1,x0:x1]).astype(np.uint8)
    def _apply(self, stroke):
        if len(stroke)==4:
            x,y,r,restore=stroke
            mask=Image.new('L',(self.alpha.shape[1],self.alpha.shape[0]))
            ImageDraw.Draw(mask).ellipse((x-r,y-r,x+r,y+r),fill=255)
            sel=np.asarray(mask)>0
            self.alpha[sel]=self.original[:,:,3][sel] if restore else 0
            if restore:
                self.pixels[sel]=self.original[sel]
            return
        x,y,size,restore,amount,hardness=stroke[:6]
        h,w=self.alpha.shape
        left=x-(size-1)//2
        top=y-(size-1)//2
        x0=max(0,left)
        y0=max(0,top)
        x1=min(w,left+size)
        y1=min(h,top+size)
        if x1<=x0 or y1<=y0:
            return
        yy,xx=np.ogrid[y0:y1,x0:x1]
        center=(size-1)/2
        dist=np.hypot(xx-left-center,yy-top-center)/max(size/2,0.5)
        weight=np.ones((1,1)) if size==1 else (dist<=1).astype(float) if hardness>=100 else np.clip((1-dist)/(1-hardness/100),0,1)
        region=self.alpha[y0:y1,x0:x1]
        orig=self.original[y0:y1,x0:x1]
        delta=weight*amount*255
        if len(stroke)==9:
            color=np.asarray(stroke[6:9],dtype=float)
            target=self.rgb[y0:y1,x0:x1]
            # Time-based exponential blending, independent of timer frequency.
            blend=-np.expm1(-np.maximum(0,weight*amount))
            target[:]+= (color-target)*blend[:,:,None]
            self.pixels[y0:y1,x0:x1,:3]=np.rint(target).clip(0,255).astype(np.uint8)
            return
        if len(stroke)==7:
            # Snapshot of the current colors for this dab; no scan-order bias.
            r=max(1,min(10,int(stroke[6])))
            lx=max(0,x0-r)
            ly=max(0,y0-r)
            rx=min(w,x1+r)
            ry=min(h,y1+r)
            a=self.alpha[ly:ry,lx:rx].astype(np.float64)
            rgb=self.pixels[ly:ry,lx:rx,:3].astype(np.float64)
            values=np.concatenate((rgb*a[:,:,None],a[:,:,None]),axis=2)
            integral=np.pad(values,((1,0),(1,0),(0,0))).cumsum(0).cumsum(1)
            ys=np.arange(y0,y1)-ly
            xs=np.arange(x0,x1)-lx
            ya=np.maximum(0,ys-r)
            yb=np.minimum(ry-ly,ys+r+1)
            xa=np.maximum(0,xs-r)
            xb=np.minimum(rx-lx,xs+r+1)
            sums=integral[yb[:,None],xb]-integral[ya[:,None],xb]-integral[yb[:,None],xa]+integral[ya[:,None],xa]
            sums-=values[ys[:,None],xs]
            sel=(weight>0)&(sums[:,:,3]>1e-8)
            target=self.pixels[y0:y1,x0:x1,:3]
            target[sel]=np.clip(np.rint(sums[sel,:3]/sums[sel,3,None]),0,255).astype(np.uint8)
            return
        if len(stroke)==8:
            threshold,saturation=stroke[6:]
            rgb=orig[:,:,:3].astype(np.float32)
            hi=rgb.max(axis=2)
            lo=rgb.min(axis=2)
            brightness=rgb @ np.array([0.2126,0.7152,0.0722])
            sat=(hi-lo)*100/np.maximum(hi,1)
            region[(weight>0)&(brightness>=threshold-1e-6)&(sat<=saturation)]=0
            return
        if restore:
            region[:]=np.maximum(region,np.minimum(orig[:,:,3],region+delta))
            rgb=self.pixels[y0:y1,x0:x1,:3]
            sel=weight>0
            rgb[sel]=orig[:,:,:3][sel]
        else:
            region[:]=np.maximum(0,region-delta)
    def image(self):
        self.pixels[:,:,3]=np.rint(self.alpha).astype(np.uint8)
        return Image.fromarray(self.pixels.copy())
