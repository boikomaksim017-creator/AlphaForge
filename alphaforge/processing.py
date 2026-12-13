import os
import hashlib
import logging
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
import numpy as np
from .storage import AI_CACHE
from .ai_process import AIProcess

AI_MODELS = ("u2net", "isnet-general-use", "birefnet-general", "birefnet-general-lite")
LOGGER = logging.getLogger(__name__)

def remove_color(im,color,tolerance,external=False,protect=0,holes=0,smooth=0):
    a=np.array(im.convert('RGBA'))
    rgb=np.array([(color>>16)&255,(color>>8)&255,color&255],dtype=np.int16)
    match=np.max(np.abs(a[:,:,:3].astype(np.int16)-rgb),axis=2)<=255*tolerance/100
    if external:
        from scipy.ndimage import binary_propagation
        allowed=match | (a[:,:,3]==0)
        seed=np.zeros_like(match)
        seed[0,:]=allowed[0,:]
        seed[-1,:]=allowed[-1,:]
        seed[:,0]=allowed[:,0]
        seed[:,-1]=allowed[:,-1]
        if protect:
            from scipy.ndimage import binary_erosion, binary_dilation
            y,x=np.ogrid[-protect:protect+1,-protect:protect+1]
            disk=x*x+y*y<=protect*protect
            core=binary_erosion(allowed,structure=disk,border_value=1)
            seed &= core
            core=binary_propagation(seed,mask=core)
            match=binary_dilation(core,structure=disk)&allowed
        else:
            match=binary_propagation(seed,mask=allowed)
    if holes:
        from scipy.ndimage import label
        labels,n=label(match | (a[:,:,3]==0))
        sizes=np.bincount(labels.ravel())
        keep=sizes<=holes
        keep[0]=False
        keep[np.unique(np.concatenate((labels[0],labels[-1],labels[:,0],labels[:,-1])))]=False
        match &= ~keep[labels]
    a[:,:,3][match]=0
    if smooth:
        from scipy.ndimage import gaussian_filter
        # Smooth only the new mask; never increase original opacity.
        original=np.array(im.convert('RGBA'))[:,:,3]
        coverage=gaussian_filter((~match).astype(np.float32),sigma=smooth/10,mode='nearest')
        a[:,:,3]=np.rint(original*coverage).astype(np.uint8)
    return Image.fromarray(a)

class ImageProcessor:
    def __init__(self, ai=None):
        self.ai = ai if ai is not None else AIProcess()
        self.cache = {}
        self.prepared = {}
        self.prepared_bytes = 0
    def prepare(self, path, s, strokes, notify=lambda *args: None, *, bypass_cache=False):
        import pickle
        key=(str(path),Path(path).stat().st_mtime_ns,tuple(s[k] for k in ('bg','force','solid','cut','edge')),tuple(s.get(k,0) for k in ('bg_method','bg_color','bg_tolerance','bg_protect','bg_holes','bg_smooth')),hashlib.sha256(pickle.dumps(strokes)).digest())
        if bypass_cache:
            for cached_key in list(self.prepared):
                if cached_key[0] == str(path):
                    previous = self.prepared.pop(cached_key)
                    self.prepared_bytes -= previous[0].width * previous[0].height * 8
        if key in self.prepared and not bypass_cache:
            notify("prepared_cache", "")
            pair=self.prepared.pop(key)
            self.prepared[key]=pair
            return tuple(im.copy() for im in pair)
        with Image.open(path) as src:
            im=ImageOps.exif_transpose(src).convert('RGBA')
        original=im.copy()
        method=s.get('bg_method',0)
        if s['bg'] and method in (4,5):
            notify("color", "")
            im=remove_color(original,s.get('bg_color',0),s.get('bg_tolerance',0),method==5,s.get("bg_protect",0),s.get("bg_holes",0),s.get("bg_smooth",0))
        elif s['bg']:
            model = AI_MODELS[method]
            im = self.remove_ai_background(original, model, notify, bypass_cache)
        else:
            notify("disabled", "")
        a=np.array(im)
        alpha=a[:,:,3]
        if s['solid']:
            alpha[:]=np.clip(alpha.astype(float)*255/max(1,s['solid']),0,255).astype('uint8')
        alpha[alpha<=s['cut']]=0
        if s['edge']:
            # Suppress weak edge opacity; does not reconstruct foreground colors.
            alpha[:]=np.clip((alpha.astype(float)-s['edge'])*255/(255-s['edge']),0,255).astype('uint8')
        from .brush import AlphaBrush
        brush=AlphaBrush(Image.fromarray(a),original)
        for stroke in strokes:
            brush.apply(stroke)
        result=brush.image()
        size=original.width*original.height*8
        if key in self.prepared:
            previous = self.prepared.pop(key)
            self.prepared_bytes -= previous[0].width * previous[0].height * 8
        if size<=64*1024*1024:
            while self.prepared and self.prepared_bytes+size>64*1024*1024:
                old=self.prepared.pop(next(iter(self.prepared)))
                self.prepared_bytes-=old[0].width*old[0].height*8
            self.prepared[key]=(original.copy(),result.copy())
            self.prepared_bytes+=size
        return original,result



    def remove_ai_background(self, original, model, notify, bypass_cache=False):
        """Cache model output by content and preserve the source alpha mask."""
        digest = hashlib.sha256(
            original.tobytes() + str(original.size).encode() + (model + "-v2").encode()
        ).hexdigest()
        disk_path = AI_CACHE / (digest + ".png")
        result = None
        if not bypass_cache:
            result = self.cache.get(digest)
            if result is not None:
                notify("ram_cache", model)
            else:
                try:
                    with Image.open(disk_path) as saved:
                        if saved.size == original.size:
                            result = saved.convert("RGBA")
                    if result is not None:
                        notify("disk_cache", model)
                except (OSError, ValueError):
                    pass
        if result is None:
            started = time.monotonic()
            result = self.ai.infer(original, model, notify)
            if result.size != original.size:
                raise ValueError("AI output dimensions differ from input")
            LOGGER.info("AI inference %s: %.3f s", model, time.monotonic() - started)
            try:
                temporary_path = disk_path.with_suffix(".tmp")
                result.save(temporary_path, format="PNG")
                os.replace(temporary_path, disk_path)
            except OSError:
                LOGGER.warning("Unable to write AI cache", exc_info=True)
            notify("inferred", model)
        self.cache.pop(digest, None)
        size = result.width * result.height * 4
        if size <= 64 * 1024 * 1024:
            while self.cache and (len(self.cache) >= 32 or size + sum(
                    im.width * im.height * 4 for im in self.cache.values()) > 64 * 1024 * 1024):
                self.cache.pop(next(iter(self.cache)))
            self.cache[digest] = result.copy()
        output = result.copy()
        # Multiply coverage rather than replacing pre-existing transparency.
        from PIL import ImageChops

        output.putalpha(ImageChops.multiply(original.getchannel("A"), result.getchannel("A")))
        if output.getchannel("A").tobytes() == original.getchannel("A").tobytes():
            notify("unchanged", model)
        return output

    @staticmethod
    def geometry(im, s, *, original=None):
        canvas_width,canvas_height=s['size'] if s['resize'] else im.size
        scale=s.get('content_scale',100)/100
        mode=s.get('fit_mode',0) if s['resize'] else 0
        identity=not s['resize'] and scale==1
        crop_bounds=(0,0,im.width,im.height)
        # Automatic fitting uses the visible bounds for both tiles and sprites.
        # Preserve the original manual tile geometry.
        if mode or (not identity and not s['tile']):
            reference = original if original is not None else im
            if reference.size != im.size:
                raise ValueError('Geometry reference dimensions differ from image')
            crop_bounds = reference.getchannel('A').getbbox() or crop_bounds
        left,top,right,bottom=crop_bounds
        source_width,source_height=right-left,bottom-top
        if mode==3:
            scaled_width,scaled_height=canvas_width,canvas_height
        else:
            if mode==1:
                scale=min(canvas_width/source_width,canvas_height/source_height)
            elif mode==2:
                scale=max(canvas_width/source_width,canvas_height/source_height)
            scaled_width,scaled_height=max(1,round(source_width*scale)),max(1,round(source_height*scale))
        offset_x,offset_y=(0,0) if identity else ((canvas_width-scaled_width)//2,canvas_height-scaled_height if s['bottom'] else (canvas_height-scaled_height)//2)
        scale_x,scale_y=s.get('transform_x',100),s.get('transform_y',100)
        shift_x,shift_y=s.get('transform_dx',0),s.get('transform_dy',0)
        if (scale_x,scale_y,shift_x,shift_y)!=(100,100,0,0):
            scaled_width,scaled_height=max(1,round(scaled_width*scale_x/100)),max(1,round(scaled_height*scale_y/100))
            offset_x,offset_y=offset_x+shift_x,offset_y+shift_y
        return crop_bounds,(canvas_width,canvas_height),(scaled_width,scaled_height),(offset_x,offset_y)

    @staticmethod
    def fit(im, s, scale=None, *, original=None):
        crop_bounds,size,scaled,offset=ImageProcessor.geometry(im, s, original=original)
        if not s['resize'] and s.get('content_scale',100)==100 and all(s.get(k,v)==v for k,v in [('transform_x',100),('transform_y',100),('transform_dx',0),('transform_dy',0)]):
            return im.copy()
        if any(s.get(k,v)!=v for k,v in [('transform_x',100),('transform_y',100),('transform_dx',0),('transform_dy',0)]) and scaled[0]*scaled[1]>64*1024*1024:
            raise ValueError('Transform exceeds 64 megapixels')
        im=im.crop(crop_bounds)
        if im.size!=scaled:
            im=im.resize(scaled,Image.Resampling[s['filter']])
        output=Image.new('RGBA',size)
        output.alpha_composite(im,offset)
        return output

processor = ImageProcessor()
