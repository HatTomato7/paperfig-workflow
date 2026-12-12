"""Measure native text and color contours in a source raster without flattening it."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

FONTS = Path("C:/Windows/Fonts")
FAMILIES = {
    "bold": [("Arial","arialbd.ttf",1),("Segoe UI","segoeuib.ttf",1),("Calibri","calibrib.ttf",1),
             ("Arial Narrow","ARIALNB.TTF",1)],
    "regular": [("Arial","arial.ttf",0),("Segoe UI","segoeui.ttf",0),("Calibri","calibri.ttf",0)],
    "italic": [("Arial","ariali.ttf",2),("Arial","arialbi.ttf",3),("Segoe UI","segoeuii.ttf",2)],
}


def rgb(color):
    return "#" + "".join(f"{int(c):02x}" for c in color)


def bounds(words):
    boxes=[word["box"] for word in words]
    return [min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)]


def measured_text(ocr, spec, width):
    consumed=set(spec.get("drop",[]))
    for i,j,label in spec.get("merge",[]):
        consumed.update((i,j))
        yield label,bounds(ocr[i]+ocr[j]),"bold"
    for i,words in enumerate(ocr):
        if i in consumed:
            continue
        cuts=[0]+spec.get("split",{}).get(str(i),[])+[len(words)]
        for start,end in zip(cuts,cuts[1:]):
            group=words[start:end]
            label=" ".join(w["text"] for w in group)
            label=spec.get("edits",{}).get(str(i),label)
            manual=spec.get("overrides",{}).get(str(i))
            kind="regular" if label.startswith("=") or label in {"Image-text","contrast","matching","language","model","Masked","Momentum teacher","Multimodal","encoder"} and spec.get("grids") else "bold"
            if label in {"Illustrative","Illustrative geometry","examples illustrative"}:
                kind="italic"
            yield label,[v*width/955 for v in manual] if manual else bounds(group),kind
    for label,box,*style in spec.get("extra",[]):
        yield label,[point*width/955 for point in box],(style or ["bold"])[0]


def fit_font(text, mask, kind):
    h,w=mask.shape
    best=None
    for family,name,style in FAMILIES[kind]:
        font=ImageFont.truetype(str(FONTS/name),100)
        x0,y0,x1,y1=font.getbbox(text)
        if x1==x0 or y1==y0:
            continue
        ref=Image.new("L",(x1-x0,y1-y0))
        ImageDraw.Draw(ref).text((-x0,-y0),text,font=font,fill=255)
        glyph=ref.getbbox()
        if not glyph:
            continue
        ref=ref.crop(glyph)
        natural_w,natural_h=ref.size
        resized=np.asarray(ref.resize((w,h),Image.Resampling.LANCZOS))>107
        match=np.mean(resized==mask)
        scale=(w/h)/(natural_w/natural_h)
        score=match-.48*abs(np.log(scale))
        # Native Visio text does not expose a uniform glyph-width control.
        # Favor the measured width while keeping the measured ink height.
        correction=max(.84,min(1.14,scale**.80))
        candidate=dict(font=family,font_style=style,size=100*h/natural_h*correction,fit=float(score))
        if best is None or score>best["fit"]:
            best=candidate
    return best


def text_items(image, spec, ocr):
    rows=[]
    erased=np.zeros(image.shape[:2],np.uint8)
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    for idx,(label,box,kind) in enumerate(measured_text(ocr,spec,image.shape[1]),1):
        x0,y0,x1,y1=[round(v) for v in box]
        x0,y0=max(0,x0-1),max(0,y0-2)
        x1,y1=min(image.shape[1],x1+1),min(image.shape[0],y1+2)
        patch=gray[y0:y1,x0:x1]
        if patch.size==0:
            continue
        high,low=np.percentile(patch,[85,12])
        paper=np.median(patch)
        white=paper<105 and high>160 and label in {"past","write","read past memory"}
        if white:
            mask=patch>max(155,(high+low)/2)
        else:
            mask=patch<min(183,(high+low)/2)
        n, cc, info, centers = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
        keep=np.zeros(n,dtype=bool)
        for k,(left,top,w,h,area) in enumerate(info[1:],1):
            keep[k]=area>=3 and (h>=2 or area>=8) and w<.96*patch.shape[1]
        mask=keep[cc]
        if not mask.any():
            continue
        y,x=np.nonzero(mask)
        bx,by,ex,ey=x.min(),y.min(),x.max()+1,y.max()+1
        font=fit_font(label,mask[by:ey,bx:ex],kind)
        if font is None:
            continue
        pixels=image[y0:y1,x0:x1][mask]
        color=np.percentile(pixels,65 if white else 28,axis=0)
        rows.append(dict(id=f"Label{idx}",text=label,ink=rgb(color),
                         ink_box=[int(x0+bx),int(y0+by),int(x0+ex),int(y0+ey)],**font))
        erased[y0:y1,x0:x1] |= cv2.dilate(mask.astype(np.uint8),np.ones((5,5),np.uint8))
    return rows,erased


def photos(image, spec, out):
    scale=image.shape[1]/955
    coord=lambda seq:[round(x*scale) for x in seq]
    arts=[]
    erase=np.zeros(image.shape[:2],np.uint8)
    for name,values in spec["assets"].items():
        data=values if isinstance(values,dict) else {"box":values}
        left,top,right,bottom=coord(data["box"][:4])
        crop=image[top:bottom,left:right].copy()
        if data.get("clone"):
            mask=np.zeros(crop.shape[:2],np.uint8)
            for x,y,r,b,_,weight in spec.get("nativeRects",[]):
                x,y,r,b=coord([x,y,r,b])
                cv2.rectangle(mask,(x-left,y-top),(r-left,b-top),255,round((weight+1.8)*scale))
            crop=cv2.inpaint(crop,mask,4,cv2.INPAINT_TELEA)
        alpha=Image.new("L",(right-left,bottom-top))
        pen=ImageDraw.Draw(alpha)
        if "polygon" in data:
            pen.polygon([(x-left,y-top) for x,y in (coord(p) for p in data["polygon"])],fill=255)
        else:
            rounding=round(data["box"][4]*scale) if len(data["box"])>4 else 0
            pen.rounded_rectangle((0,0,right-left-1,bottom-top-1),radius=rounding,fill=255)
        if data.get("texture"):
            # Keep native grid lines and vivid sample markers visible through the
            # local photo texture, as well as the traced feature-plane borders.
            values=crop.astype(np.int16)
            ink=(values.max(2)-values.min(2)>82)|(values.min(2)>235)
            through=cv2.dilate(ink.astype(np.uint8),np.ones((3,3),np.uint8))>0
            mask=np.array(alpha)
            mask[through]=0
            alpha=Image.fromarray(mask)
        out_crop=Image.fromarray(crop)
        out_crop.putalpha(alpha)
        out_crop.save(out/f"{name}.png")
        erase[top:bottom,left:right] |= (np.asarray(alpha)>0).astype(np.uint8)
        arts.append(dict(id=name,box=[left,top,right,bottom],file=f"assets/{name}.png"))
    return arts,erase


def nearest_background(image, mask):
    # Sample surrounding colors across masked tiles without bringing their textures into geometry.
    idx=distance_transform_edt(mask,return_distances=False,return_indices=True)
    clean=image.copy()
    clean[mask]=image[idx[0][mask],idx[1][mask]]
    return clean


def boundary(c, epsilon):
    return cv2.approxPolyDP(c,epsilon,True)[:,0,:].tolist()


def compound(found, hierarchy, index, epsilon):
    """Connect exterior and hollow rings with doubled zero-width bridges."""
    outer=boundary(found[index],epsilon)
    if len(outer)<3:
        return outer
    start=outer[0]
    child=hierarchy[index,2]
    path=outer+[start]
    while child>=0:
        if cv2.contourArea(found[child])>=5:
            ring=boundary(found[child],epsilon)
            if len(ring)>=3:
                path.extend(ring+[ring[0],start])
        child=hierarchy[child,0]
    return path


def ink_contours(image, ignored):
    luminance=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    base=(luminance<150).astype(np.uint8)
    base[ignored>0]=0
    found,hierarchy=cv2.findContours(base,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    rows=[]
    if hierarchy is None:
        return rows,base
    for i,c in enumerate(found):
        area=cv2.contourArea(c)
        if hierarchy[0,i,3]>=0 or area<5:
            continue
        points=compound(found,hierarchy[0],i,.38)
        if len(points)<3:
            continue
        x,y,w,h=cv2.boundingRect(c)
        local=np.zeros((h,w),np.uint8)
        cv2.drawContours(local, [c-np.array([x,y],dtype=np.int32)],0,1,-1)
        dark=base[y:y+h,x:x+w]>0
        swatch=image[y:y+h,x:x+w][(local>0)&dark]
        fill=rgb(np.median(swatch,axis=0))
        rows.append(dict(area=area,points=points,fill=fill,dark=True,extent=[x,y,x+w,y+h],
                         id=f"Ink{len(rows)+1}"))
    return rows,cv2.dilate(base,np.ones((3,3),np.uint8))


def contours(image, ignored, colors=44):
    smooth=cv2.GaussianBlur(image,(3,3),.55)
    lab=cv2.cvtColor(smooth,cv2.COLOR_RGB2LAB).astype(np.float32)
    # Deterministic palette learned from spatial samples and strengthened with line colors.
    sub=lab[::3,::3].reshape(-1,3)
    rng=np.random.default_rng(73)
    ordinary=sub[rng.choice(len(sub),min(len(sub),27000),replace=False)]
    detail=sub[sub[:,0]<160]
    sample=np.concatenate([ordinary,detail[:16000]])
    cv2.setRNGSeed(73)
    _,_,palette=cv2.kmeans(sample,colors,None,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_MAX_ITER,35,.16),
                           1,cv2.KMEANS_PP_CENTERS)
    # Assign all pixels in bounded batches.
    flat=lab.reshape(-1,3)
    label=np.concatenate([((batch[:,None,:]-palette[None,:,:])**2).sum(2).argmin(1)
                          for batch in np.array_split(flat,max(1,len(flat)//6000))]).reshape(image.shape[:2]).astype(np.uint8)
    label=cv2.medianBlur(label,3)
    rgb_palette=cv2.cvtColor(palette.astype(np.uint8)[None],cv2.COLOR_LAB2RGB)[0]
    orders=np.argsort(palette[:,0])
    results=[]
    for k in orders:
        color=rgb_palette[k]
        if min(color)>=246:
            continue
        binary=cv2.dilate((label==k).astype(np.uint8),np.ones((3,3),np.uint8))
        found,hierarchy=cv2.findContours(binary,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
        if hierarchy is None:
            continue
        for i,c in enumerate(found):
            if hierarchy[0,i,3]>=0:
                # Fill is reconstructed by the independent regions below this area's rank.
                # Non-nested islands inside this same color are already covered by the outer path.
                continue
            area=cv2.contourArea(c)
            if area<9:
                continue
            x,y,w,h=cv2.boundingRect(c)
            aperture=ignored[y:y+h,x:x+w]
            if aperture.size and aperture.mean()>.92:
                continue
            # The larger filled silhouette underpaints the narrower contours,
            # avoiding white antialias cracks between neighboring colors.
            poly=boundary(c,.45 if area<15000 else .75)
            if len(poly)<3:
                continue
            results.append(dict(area=area,points=poly,fill=rgb(color),
                                dark=int(max(color))<173,extent=[x,y,x+w,y+h]))
    results.sort(key=lambda row:-row["area"])
    for i,row in enumerate(results,1):
        row["id"]=f"Trace{i}"
    return results


def grid_cells(image,spec):
    output=[]
    scale=image.shape[1]/955
    for x,y,x1,y1,m,n in spec.get("grids",[]):
        for i in range(m):
            for j in range(n):
                left=(x+j*(x1-x)/n)*scale
                right=(x+(j+1)*(x1-x)/n)*scale
                top=(y+i*(y1-y)/m)*scale
                bottom=(y+(i+1)*(y1-y)/m)*scale
                patch=image[round(top+(bottom-top)*.18):round(bottom-(bottom-top)*.18),
                            round(left+(right-left)*.18):round(right-(right-left)*.18)]
                output.append(dict(id=f"Cell{len(output)+1}",box=[left,top,right,bottom],
                                   fill=rgb(np.median(patch.reshape(-1,3),axis=0)),stroke="#345266",weight=.31))
    return output


def gradient_plates(image,spec,photo_mask):
    output=[]
    scale=image.shape[1]/955
    for left,top,right,bottom,radius in spec.get("plates",[]):
        x,y,r,b=[round(v*scale) for v in (left,top,right,bottom)]
        stops=[]
        for height in (.14,.86):
            uy=round(y+height*(b-y))
            region=np.s_[uy-2:uy+3,x+round((r-x)*.14):r-round((r-x)*.14)]
            values=image[region][photo_mask[region]==0]
            if len(values)<4:
                uy=b-5 if height>.5 else y+5
                values=image[uy:uy+2,x+10:r-10].reshape(-1,3)
            # A light plate's fill is the majority shade, above embedded glyphs.
            levels=values.mean(1)
            stops.append(rgb(np.median(values[levels>=np.percentile(levels,50)],axis=0)))
        output.append(dict(id=f"Plate{len(output)+1}",box=[x,y,r,b],stops=stops,radius=radius*scale))
    return output
