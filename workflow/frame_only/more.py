"""Additional paper layouts measured against their independent canvases."""
from workflow.frame_only.layouts import Layout, INK, P
from math import hypot


def visible_rim(polygon, blockers):
    """Return portions of the perimeter visible above the stacked photo planes."""
    def cross(a,b):
        return a[0]*b[1]-a[1]*b[0]

    def minus(a,b):
        return a[0]-b[0],a[1]-b[1]

    def edges(poly):
        return zip(poly,poly[1:]+poly[:1])

    def inside(point,poly):
        sides=[cross(minus(v,u),minus(point,u)) for u,v in edges(poly)]
        return min(sides)>0 or max(sides)<0

    for a,b in edges(polygon):
        v=minus(b,a)
        cut={0,1}
        for other in blockers:
            for c,d in edges(other):
                w=minus(d,c)
                denom=cross(v,w)
                if abs(denom)>1e-8:
                    t=cross(minus(c,a),w)/denom
                    u=cross(minus(c,a),v)/denom
                    if 0<t<1 and 0<=u<=1:
                        cut.add(t)
        params=sorted(cut)
        def point(t):
            return a[0]+v[0]*t,a[1]+v[1]*t
        for lo,hi in zip(params,params[1:]):
            if not any(inside(point((lo+hi)/2),other) for other in blockers):
                yield [point(lo),point(hi)]


def ldm():
    f=Layout(edited="UNet",label_adjustments={"Time-conditioned":(0,-.8,.92)})
    f.shape("TrainingBoundary",(123,54,707,172),None,"#a574ed",radius=11,dash=True)
    f.group_root("TrainTag",(9,81,113,112),"#d8c5f4",radius=10)
    f.group_root("SamplingTag",(8,198,123,229),"#d7c5f1",radius=10)
    f.group_root("TrainingImage",(134,61,256,164),"#f9d5d3",radius=10,gradient="#fce4e0")
    f.slot("Training_Photograph",(144,87,246,158),"TrainingImage",radius=6,stroke="#caadb0")
    f.group_root("ImageEncoder",(286,81,365,160),"#bcdaf8","#4683b8",points=[(286,81),(365,103),(365,139),(286,160)])
    f.group_root("CleanLatent",(403,62,463,148))
    f.group_root("ForwardNoising",(499,95,592,148),"#d6c8f4",radius=14)
    f.group_root("TrainingNoise",(627,96,690,149))
    f.group_root("TextPrompt",(31,240,146,302),"#ffe6a8","#e8ad4c",radius=10,gradient="#fff0bf")
    f.group_root("TextEncoder",(176,239,267,301),"#ffdd94","#e7a342",radius=9)
    f.group_root("CrossAttention",(296,227,405,306),"#ddd2f5","#b9a4dd",radius=11)
    f.grid("PromptToken",(49,282,111,295),4,1,["#ffd27b","#ffce70"],"TextPrompt","#c78c2f",3)
    f.text("…",(112,277,135,296),owner="TextPrompt")
    f.grid("EncoderToken",(194,280,255,294),4,1,["#ffce68","#ffdd89"],"TextEncoder","#c78c2f",3)
    for y in (268,286):
        f.grid(f"KV{y}",(316,y,387,y+13),6,1,["#ffcf70","#ffe098"],"CrossAttention","#c98d29",1.5)
    f.group_root("GaussianLatent",(11,344,96,445),"#e7ddfa",radius=10)
    f.group_root("CurrentLatent",(128,344,210,445),"#e5dcf8",radius=10)
    f.group_root("UNet",(241,327,461,460),"#e1edfc","#4f87bb",
                 points=[(241,327),(321,353),(381,353),(461,327),(461,460),(380,432),(322,432),(241,460)])
    for idx,(x,top,bottom) in enumerate(((249,355,444),(273,382,435),(296,395,429),(316,409,424),
                                         (371,409,424),(392,395,429),(416,382,435),(439,355,444))):
        f.shape(f"UNetBlock{idx+1}",(x,top,x+13,bottom),"#7ba9da","#5c86bd",radius=3,owner="UNet")
    f.shape("UNetCenterLink",(329,415.6,371,416.5),"#6893c4",owner="UNet")
    f.group_root("ReverseUpdate",(488,374,568,431),"#dbcef1","#c4addf",radius=12)
    f.group_root("FinalLatent",(587,344,659,445),"#e6ddfa",radius=11)
    f.group_root("ImageDecoder",(690,362,771,441),"#c5ddf7","#477cb7",
                 points=[(690,362),(771,384),(771,419),(690,441)])
    f.group_root("Synthesized",(794,290,952,460),"#fcd6d4","#e99489",radius=15,gradient="#fde4de")
    f.slot("Synthesized_Photograph",(801,335,944,452),"Synthesized",radius=10,stroke="#cea6a4")
    f.group_root("AttentionInset",(489,200,780,316),"#f2edf7","#777098",radius=11,dash=True)
    f.group_root("TensorQ",(505,248,562,302),owner="AttentionInset")
    f.group_root("TensorOut",(716,248,769,301),owner="AttentionInset")
    for key,left in (("TensorQ",506),("TensorOut",716)):
        for j in (2,1):
            f.shape(f"{key}Layer{j}",(left+j*4,253-j*3,left+42+j*4,299-j*3),"#a486dd","#7844c4",width=.65,owner=key)
    latent=[
        ("CleanLatent",(404,102,462,148),5,4),
        ("TrainingNoise",(627,96,689,149),10,9),
        ("GaussianLatent",(23,387,84,438),10,9),
        ("CurrentLatent",(138,387,201,437),5,4),
        ("FinalLatent",(600,387,654,437),5,4),
        ("TensorQ",(506,255,553,301),4,4),
        ("TensorOut",(718,255,760,300),4,4)]
    for key,box,cols,rows in latent:
        f.grid(key+"Cell",box,cols,rows,["#956dda","#b694e7","#9672d4","#c7adee","#8050d3","#a882e1"],
               key,"#ddd2f1")
    f.group_root("Multiply",(584,262,605,282),"#dbdbe0",INK,kind="oval",owner="AttentionInset")
    for j,y in enumerate((246,287)):
        f.group_root(f"AttentionTokens{j}",(629,y,690,y+14),owner="AttentionInset")
        f.grid(f"KeyValue{j}",(629,y,674,y+13),4,1,["#ffda88","#ffe69f"],f"AttentionTokens{j}","#c78c28",1)
        f.text("…",(677,y-1,699,y+13),color="#a46211",owner="AttentionInset")
    for i,(a,b,x1,x2,y) in enumerate([
        ("TrainingImage","ImageEncoder",256,286,122),("ImageEncoder","CleanLatent",365,404,122),
        ("CleanLatent","ForwardNoising",462,499,122),("ForwardNoising","TrainingNoise",592,627,122),
        ("TextPrompt","TextEncoder",146,176,269),("TextEncoder","CrossAttention",267,296,269),
        ("GaussianLatent","CurrentLatent",96,128,403),("CurrentLatent","UNet",210,241,403),
        ("UNet","ReverseUpdate",461,488,403),("ReverseUpdate","FinalLatent",568,587,403),
        ("FinalLatent","ImageDecoder",659,690,403),("ImageDecoder","Synthesized",771,794,403)]):
        f.edge(f"Flow{i+1}",[(x1,y),(x2,y)],a,b)
    f.edge("TextConditioning",[(351,306),(351,352)],"CrossAttention","UNet")
    f.edge("NoiseToUNet",[(657,149),(657,181),(650,186),(464,186),(400,340)],"TrainingNoise","UNet",stroke="#773bc0",dash=True)
    f.edge("SamplingReturn",[(528,431),(528,466),(522,475),(177,475),(170,469),(170,443)],"ReverseUpdate","CurrentLatent")
    f.edge("UNetZoomA",[(417,341),(488,208)],arrow=False,stroke="#7f789c",dash=True,width=.8)
    f.edge("UNetZoomB",[(459,332),(501,312)],arrow=False,stroke="#7f789c",dash=True,width=.8)
    f.edge("AttentionQuery",[(558,271),(584,271)],"TensorQ","Multiply")
    f.edge("AttentionKey",[(603,267),(618,251),(629,251)],"Multiply","AttentionTokens0",arrow=False,width=1)
    f.edge("AttentionValue",[(603,276),(618,292),(629,292)],"Multiply","AttentionTokens1",arrow=False,width=1)
    f.edge("AttentionResult",[(696,272),(717,272)],target="TensorOut")
    return f


def detr():
    f=Layout(edited="TransformerDecoder")
    f.group_root("Input",(7,109,161,237))
    f.slot("Input_Photograph",(7,109,161,237),"Input",stroke="#8398aa")
    f.group_root("Backbone",(177,137,258,198),"#b5d8f8",INK,radius=7,gradient="#c4dff9")
    f.group_root("Features",(279,83,413,250))
    f.group_root("Encoder",(425,136,513,202),"#b8d9f8",INK,radius=6)
    f.group_root("Queries",(597,80,664,101))
    f.grid("QueryStrip",(598,81,664,102),4,1,["#ad86d0","#6f3199","#b38ad4","#5d2187"],"Queries",INK,5)
    f.text("•••",(669,82,697,97))
    f.group_root("TransformerDecoder",(589,135,689,216),"#decdef",INK,radius=8,gradient="#e6d9f3")
    f.shape("SelfAttention",(598,177,681,209),"#f5effa","#484650",radius=6,owner="TransformerDecoder")
    f.group_root("ClassHead",(705,139,774,198),"#cbe4f8",INK,radius=6)
    f.group_root("Detection",(786,109,950,242))
    f.slot("Detection_Photograph",(786,109,950,242),"Detection",stroke="#8894a1")
    for i,(x,y,r,b,c) in enumerate(((799,163,936,229,"#fa1228"),(823,138,861,220,"#f7ec13"),(866,137,907,220,"#a1ed21"))):
        f.shape(f"Prediction_{i}",(x,y,r,b),None,c,width=1.65,owner="Detection")
    f.shape("InsetBoundary",(13,288,943,483),None,"#27262a",radius=12,dash=True,width=.65)
    planes=[[(300,96),(373,83),(359,122),(285,135)],[(301,122),(388,111),(375,151),(283,172)],
            [(302,149),(400,139),(384,184),(282,203)],[(301,188),(412,174),(395,229),(280,248)],
            [(104,331),(218,322),(199,381),(65,392)],[(82,405),(224,395),(195,457),(40,472)],
            [(479,329),(592,322),(557,383),(445,392)],[(463,405),(607,395),(574,456),(429,472)]]
    for i,poly in enumerate(planes):
        bx=[v[0] for v in poly]; by=[v[1] for v in poly]
        owner="Features" if i<4 else None
        frame=(min(bx),min(by),max(bx),max(by))
        f.slot(f"Feature_Plane_{i+1}",frame,owner,points=poly,stroke=None if i<4 else "#224c77",width=1.7)
        if i<4:
            for j,path in enumerate(visible_rim(poly,planes[i+1:4])):
                f.shape(f"FeatureRim_{i}_{j}",frame,None,"#224c77",width=1.7,owner=owner,kind="path",points=path)
        if i<3:
            x,y=((324,111),(325,145),(329,175))[i]
            f.shape(f"LevelTriangle{i+1}",(x-8,y-7,x+8,y+7),"#75258f","#421b65",
                    owner=owner,points=[(x,y-7),(x+8,y+7),(x-8,y+7)])
    for name,x,y in (("FeatureReference",341,218),("ZoomReference",469,196),("OffsetOrigin1",148,358),("OffsetOrigin2",135,431)):
        f.shape(name,(x-6,y-6,x+6,y+6),"#682485","#ffffff",kind="oval",width=.9,
                owner="Features" if name=="FeatureReference" else None)
    for i,(origin,points) in enumerate((((148,358),[(167,335),(193,355),(167,377),(105,361)]),
                                      ((135,431),[(162,406),(188,431),(149,453),(81,438)]))):
        for j,((x,y),clr) in enumerate(zip(points,("#ed2126","#9bed19","#f6df1a","#0ad5ef"))):
            dx,dy=x-origin[0],y-origin[1]
            d=hypot(dx,dy)
            tip=(x-4.7*dx/d,y-4.7*dy/d)
            f.edge(f"OffsetVector_{i}_{j}",[origin,tip],f"OffsetOrigin{i+1}",f"OffsetSample_{i}_{j}",
                   stroke=clr,width=1.15)
            f.shape(f"OffsetSample_{i}_{j}",(x-5.5,y-5.5,x+5.5,y+5.5),clr,"#445460",kind="oval",width=.5)
    for i, points in enumerate(([(525,340),(548,356),(524,374),(489,359)],[(528,410),(548,428),(521,453),(479,431)])):
        a,b,c,d=planes[i+6]
        for j in range(1,6):
            t=j/6
            lerp=lambda u,v: (u[0]+t*(v[0]-u[0]),u[1]+t*(v[1]-u[1]))
            f.edge(f"GridX_{i}_{j}",[lerp(a,b),lerp(d,c)],arrow=False,stroke="#b8cddd",width=.45)
            f.edge(f"GridY_{i}_{j}",[lerp(a,d),lerp(b,c)],arrow=False,stroke="#b8cddd",width=.45)
        for j,((x,y),clr) in enumerate(zip(points,("#fa2938","#9aed27","#f8e31b","#2cdef0"))):
            f.shape(f"SparseValue_{i}_{j}",(x-5,y-5,x+5,y+5),clr,"#536776",width=.5)
    for i,y in enumerate((344,418)):
        f.grid(f"OffsetWeights_{i}",(237,y,402,y+25),6,1,
               ["#e5d6ee","#f3eafd","#ffa4a7","#c0f98b","#fff383","#82f9f9"],stroke=INK)
    for i,(y,c) in enumerate(((338,"#ffa8ac"),(369,"#c2fa88"),(401,"#fff18a"),(433,"#79eff6"))):
        f.grid(f"WeightedRow_{i}",(659,y,733,y+18),4,1,[c],stroke=INK)
    f.grid("AggregatedQuery",(819,381,922,405),5,1,["#b699e0","#af91d7"],stroke=INK)
    f.edge("AggregationBrace",[(781,338),(790,341),(794,350),(794,379),(799,388),(808,394),
                               (799,397),(794,407),(794,440),(791,447),(783,449)],arrow=False,width=1.15)
    for name,a,b,x1,x2,y in (
        ("ImageToCNN","Input","Backbone",161,177,169),("CNNToFeatures","Backbone","Features",258,282,169),
        ("FeaturesToEncoder","Features","Encoder",413,425,169),("EncoderToTransformer","Encoder","TransformerDecoder",513,589,181),
        ("TransformerToHead","TransformerDecoder","ClassHead",689,705,169),("HeadToDetection","ClassHead","Detection",774,786,169)):
        f.edge(name,[(x1,y),(x2,y)],a,b)
    f.edge("QueriesToDecoder",[(639,102),(639,135)],"Queries","TransformerDecoder")
    f.edge("ZoomLeft",[(467,199),(355,256),(199,288)],arrow=False,stroke=P,dash=True,width=.85)
    f.edge("ZoomRight",[(472,199),(653,288)],arrow=False,stroke=P,dash=True,width=.85)
    f.edge("OffsetsToSamples",[(409,395),(434,395)])
    f.edge("SamplesToWeights",[(619,395),(644,395)])
    return f


def albef():
    f=Layout(edited="Fusion",label_adjustments={"Cross attention":(4,0,.94)})
    f.group_root("ImageInput",(15,74,180,222),"#ffd1bf","#f46f42",radius=13,gradient="#ffc6ad")
    f.slot("Image_Photograph",(19,80,175,191),"ImageInput",radius=7,stroke="#bf9f78")
    f.group_root("TextInput",(6,252,193,352),"#bce2fa","#1685ce",radius=10,gradient="#abd6f4")
    f.shape("CaptionBacking",(8,255,191,322),"#f1f9fe",radius=8,owner="TextInput")
    for i,box in enumerate(((15,262,40,287),(44,262,119,287),(122,262,184,287),(21,291,54,317),
                            (58,291,92,317),(95,291,144,317))):
        f.shape(f"CaptionToken{i+1}",box,"#c8e5f8",radius=5,owner="TextInput")
    f.group_root("VisionEncoder",(210,89,336,198),"#ffccb8",INK,radius=13,gradient="#ffc0a5")
    f.group_root("LanguageEncoder",(237,258,355,356),"#b0d7f4",INK,radius=12,gradient="#a0cfee")
    for key,x,y,clr,clsx in (("VisionEncoder",221,169,"#fac0a8",295),("LanguageEncoder",244,329,"#bce2f7",316)):
        f.grid(key+"Strip",(x,y,x+48,y+18),3,1,[clr],key,INK,1)
        f.text("•••",(x+50,y,x+72,y+18),owner=key)
        f.shape(key+"CLS",(clsx,y,clsx+31,y+18),"#fff0b9",INK,radius=5,owner=key)
    f.group_root("ImageCLS",(356,135,388,154),"#fff0bb",INK,radius=5)
    f.group_root("TextCLS",(366,255,398,274),"#fff0bb",INK,radius=5)
    f.group_root("ITC",(412,121,533,286),"#fff1c6",INK,radius=12,gradient="#fff3ce")
    palette=["#0050a8","#eff9ff","#d9eafb","#b1d5f1","#e0f0fd","#eff9ff"]
    vals=[palette[0] if i==j else palette[1+(i*3+j*5)%5] for i in range(6) for j in range(6)]
    f.grid("ContrastMatrix",(433,197,514,276),6,6,vals,"ITC","#557b9a")
    f.group_root("Mining",(605,85,719,152),"#ffeba8",INK,radius=12,gradient="#ffe3a0")
    f.group_root("Fusion",(589,176,776,353),"#d0f4d8",INK,radius=14,gradient="#c7ecd0")
    f.shape("TransformerInset",(602,251,741,342),"#eaf7df",INK,radius=11,owner="Fusion")
    for i,(y,clr) in enumerate(((255,"#c7e9f9"),(284,"#ffe4b6"),(312,"#ffe5b6"))):
        f.shape(f"FusionSublayer{i+1}",(608,y,734,y+24),clr,INK,radius=5,owner="Fusion")
    f.group_root("ITM",(813,75,947,162),"#d9f4df",INK,radius=12)
    f.group_root("MLM",(818,251,948,345),"#d8f1dc",INK,radius=12)
    f.group_root("Teacher",(181,409,794,468),"#dfcdec","#351a4b",radius=14,gradient="#dbc6e6")
    for i,(x,clr,cols) in enumerate(((449,"#fbc5ae",4),(539,"#fbc7b2",2),(597,"#91c2e6",4),(687,"#8ebfe9",2))):
        f.grid(f"TeacherTokens{i+1}",(x,430,x+cols*15,448),cols,1,[clr],"Teacher",INK,.7)
    f.edge("TeacherBar",[(583,426),(583,451)],arrow=False,width=1.3)
    for x in (513,663):
        f.text("•••",(x,428,x+23,447),owner="Teacher")
    for name,a,b,x1,x2,y in (
        ("PhotoToViT","ImageInput","VisionEncoder",180,210,144),
        ("TextToBert","TextInput","LanguageEncoder",193,237,300),
        ("ViTToCLSToken","VisionEncoder","ImageCLS",336,356,144),
        ("ImageCLSToITC","ImageCLS","ITC",388,412,144),
        ("BertToCLSToken","LanguageEncoder","TextCLS",355,366,265),
        ("TextCLSToITC","TextCLS","ITC",398,412,265),
        ("ImageToMine_Source","VisionEncoder","Mining",336,605,107),
        ("MineToITM","Mining","ITM",719,813,117),
        ("ITCToFusion_Source","ITC","Fusion",533,589,206),
        ("TextToFusion","LanguageEncoder","Fusion",355,589,323),
        ("FusionToMLM","Fusion","MLM",776,818,297)):
        f.edge(name,[(x1,y),(x2,y)],a,b,arrow="ToCLSToken" not in name)
    f.edge("FusionToITM",[(776,214),(791,214),(791,143),(813,143)],"Fusion","ITM")
    f.edge("ImageEMA",[(228,198),(228,407)],"VisionEncoder","Teacher",stroke=P)
    f.edge("TextEMA",[(332,356),(332,409)],"LanguageEncoder","Teacher",stroke=P)
    f.edge("FusionEMA",[(652,353),(652,409)],"Fusion","Teacher",stroke=P)
    f.edge("ITCDistill",[(462,409),(462,286)],"Teacher","ITC",stroke=P,dash=True,width=1.35)
    f.edge("MLMDistill",[(794,437),(884,437),(884,345)],"Teacher","MLM",stroke=P,dash=True,width=1.35)
    return f
