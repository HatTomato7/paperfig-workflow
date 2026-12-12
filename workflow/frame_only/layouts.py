"""Hand-measured objects in a 955-pixel-wide view of each locked source."""
from dataclasses import dataclass, field


INK = "#111522"
P = "#61118e"


@dataclass
class Layout:
    art: list = field(default_factory=list)
    lines: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    edited: str = ""
    label_adjustments: dict = field(default_factory=dict)

    def shape(self,name,bounds,fill=None,stroke=None,*,width=.65,radius=0,kind="rect",points=None,
              dash=False,owner=None,gradient=None):
        self.art.append(dict(name=name,bounds=bounds,fill=fill,stroke=stroke,width=width,radius=radius,
                             kind=kind,points=points,dash=dash,owner=owner,gradient=gradient))

    def slot(self,name,bounds,owner=None,radius=0,points=None,stroke="#a9c1d5",width=.65,inset=0):
        self.shape(name,bounds,None,stroke,width=width,radius=radius,kind="slot",points=points,owner=owner)
        self.art[-1]["mask_inset"]=inset

    def edge(self,name,points,source=None,target=None,*,arrow=True,stroke=INK,width=1.55,dash=False,both=False):
        self.lines.append(dict(name=name,points=points,start=source,end=target,arrow=arrow,stroke=stroke,
                               width=width,dash=dash,both=both))

    def text(self,text,box,*,color=INK,bold=True,italic=False,owner=None):
        self.notes.append(dict(text=text,box=box,ink=color,bold=bold,italic=italic,owner=owner))

    def grid(self,name,box,cols,rows,colors,owner=None,stroke=None,gap=0):
        x,y,r,b=box
        w,h=(r-x)/cols,(b-y)/rows
        for j in range(rows):
            for i in range(cols):
                k=i+j*cols
                self.shape(f"{name}_{j+1}_{i+1}",(x+i*w,y+j*h,x+(i+1)*w-gap,y+(j+1)*h-gap),
                           colors[k%len(colors)],stroke,width=.35,radius=1 if gap else 0,owner=owner)

    def group_root(self,name,box,fill=None,stroke=None,**kwargs):
        self.shape(name,box,fill,stroke,**kwargs)
        self.art[-1]["panel"]=True


def dust():
    f=Layout(edited="GlobalAlignment")
    f.group_root("PairTray",(172,337,602,405),"#efebf8",radius=14)
    for n,y in enumerate((74,215),1):
        f.group_root(f"View{n}",(7,y,136,y+121))
        f.shape(f"ViewCaption{n}",(7,y+99,136,y+121),"#dce7ef",radius=6,owner=f"View{n}")
        f.slot(f"Photo_View_{n}",(7,y,136,y+99),f"View{n}",radius=7)
    for n,y in enumerate((96,242),1):
        f.group_root(f"ViT{n}",(159,y,232,y+(63 if n==1 else 59)),"#b3c7f1","#4e6396",radius=9,gradient="#aec3ee")
        f.group_root(f"Decoder{n}",(275,y+(6 if n==1 else 3),373,y+61),"#c9c6ee","#5b5289",radius=10,gradient="#c6c3ed")
        f.group_root(f"Tokens{n}",(238,y-9,251,y+74))
        shades=["#8298e0","#7b94dd","#6caae5","#57b5e5","#55b6e2","#f6f7f6"]
        f.grid(f"PatchTokens{n}",(238,y-9,251,y+75),1,6,shades,f"Tokens{n}","#4e6592",2)
        f.text("…",(240,y+63,249,y+71),owner=f"Tokens{n}")
    for n,y in enumerate((83,221),1):
        f.group_root(f"Pointmaps{n}",(397,y,578,y+104),"#d5eff8",radius=15,gradient="#d9f2f8")
        f.slot(f"XYZ_View_{n}",(404,y+37,493,y+93),f"Pointmaps{n}",radius=3,stroke="#82bae4")
        f.slot(f"Confidence_View_{n}",(498,y+37,570,y+93),f"Pointmaps{n}",radius=3,stroke="#8f83b7")
    f.group_root("CoordinateNote",(379,55,635,80),"#d9f4fb","#4bbde8",radius=12)
    f.group_root("Weights",(158,182,236,218),"#eeeeed","#808581",radius=11,dash=True,width=.55)
    f.group_root("CrossAttention",(268,187,384,212),"#e1c6f2","#66118c",radius=12)
    f.group_root("GlobalAlignment",(588,176,683,238),"#cdecf7","#17627b",radius=10,gradient="#d1edf6")
    f.group_root("CloudPanel",(696,79,953,327),"#e3f3fc",radius=20,gradient="#e2f2fa")
    f.slot("Colored_Point_Cloud",(700,112,950,313),"CloudPanel",radius=11,stroke="#b1d3e8")
    f.group_root("OnlyMultiView",(181,340,294,362),"#d8bdec",radius=11,owner="PairTray")
    f.shape("GraphNodeA",(194,370,217,393),"#a8c7f6",INK,kind="oval",owner="PairTray")
    f.shape("GraphNodeB",(250,370,273,393),"#b9ace8",INK,kind="oval",owner="PairTray")
    f.grid("PairPatches",(293,367,351,396),4,2,
           ["#789ee8","#6ba8e9","#65a3d4","#69aadb"],"PairTray","#3a679e",2)
    f.slot("Additional_XYZ",(395,364,472,400),"PairTray",radius=3)
    f.slot("Additional_Confidence",(482,364,558,400),"PairTray",radius=3)
    for x in (359,567):
        f.text("…",(x,372,x+15,387),owner="PairTray")
    f.shape("LegendXYZ",(680,381,715,395),"#55f0c6",radius=2,
            gradient=["#55f0c6","#f9e86e","#f88165"])
    f.shape("LegendConfidence",(823,381,859,395),"#33146e",radius=2,
            gradient=["#34106b","#2d8395","#e2fb20"])
    for n, y in enumerate((129,272),1):
        for k,pts,a,b in (
            ("ViewToViT",[(136,y),(159,y)],f"View{n}",f"ViT{n}"),
            ("ViTToTokens",[(232,y),(238,y)],f"ViT{n}",f"Tokens{n}"),
            ("TokensToDecoder",[(251,y),(275,y)],f"Tokens{n}",f"Decoder{n}"),
            ("DecoderToPoints",[(373,y),(397,y)],f"Decoder{n}",f"Pointmaps{n}")):
            f.edge(k+str(n),pts,a,b,arrow=k!="ViTToTokens")
    f.edge("WeightsUpper",[(195,182),(195,159)],"Weights","ViT1",stroke="#808581",dash=True,width=1)
    f.edge("WeightsLower",[(195,218),(195,242)],"Weights","ViT2",stroke="#808581",dash=True,width=1)
    for name,pts,a,b,tip in (
        ("CrossDownA",[(304,157),(304,187)],"Decoder1","CrossAttention",False),
        ("CrossDownB",[(304,212),(304,245)],"CrossAttention","Decoder2",True),
        ("CrossUpA",[(345,245),(345,212)],"Decoder2","CrossAttention",False),
        ("CrossUpB",[(345,187),(345,157)],"CrossAttention","Decoder1",True)):
        f.edge(name,pts,a,b,arrow=tip,stroke=P,width=1.85)
    f.edge("PointsToAlignA",[(578,129),(638,129),(638,176)],"Pointmaps1","GlobalAlignment")
    f.edge("PointsToAlignB",[(578,272),(617,272),(617,238)],"Pointmaps2","GlobalAlignment")
    f.edge("PairsToAlign",[(602,374),(638,374),(638,238)],"PairTray","GlobalAlignment")
    f.edge("AlignToCloud",[(683,206),(705,206)],"GlobalAlignment","CloudPanel")
    f.edge("GraphLink",[(217,381),(250,381)],"GraphNodeA","GraphNodeB",width=1.1)
    return f


def sam():
    f=Layout(edited="MaskDecoder")
    for n,(x,x2) in enumerate(((6,314),(293,609),(588,945)),1):
        poly=[(x+28,58),(x2,58),(x2-33,156),(x,156)]
        f.slot(f"Timeline_Frame_{n}",(x,58,x2,156),points=poly,stroke="#385974",width=.85)
        f.shape(f"TimeTab{n}",(x+21,58,x+112,82),"#102748" if n<3 else "#ffca6e",
                points=[(x+28,58),(x+103,58),(x+95,82),(x+20,82)])
    f.group_root("Current",(5,222,127,316),"#ffecc7",radius=10)
    f.slot("Current_Frame",(10,247,122,311),"Current",radius=6)
    f.group_root("ImageEncoder",(152,222,240,327),"#bce4fb","#4d99cc",gradient="#b5e3fa",
                 points=[(152,222),(240,246),(240,303),(152,327)],radius=2)
    f.group_root("FrameTokens",(247,248,289,300))
    f.grid("UnconditionedFeature",(247,248,290,301),4,4,["#96c6e7","#b2d5ec","#9ac9e9"],
           "FrameTokens","#6da7ce",2)
    f.group_root("MemoryAttention",(316,244,433,302),"#bfe9e2","#78bfbd",radius=7)
    f.group_root("MaskDecoder",(467,245,582,303),"#ffe5b6",radius=8,gradient="#ffe2ad")
    f.group_root("PromptEncoder",(419,322,527,367),"#fbd1b7","#e6a582",radius=7)
    f.grid("PromptTokens",(533,338,584,351),3,1,["#ffb480","#f7aa7c"],
           "PromptEncoder","#dc8e61",3)
    f.group_root("FrameMask",(612,223,770,319),"#ffeac2",radius=10)
    f.slot("Current_Mask",(618,248,764,312),"FrameMask",radius=7,stroke="#6c6e6c")
    f.group_root("VideoMasklet",(807,204,949,391),"#fffdfa","#bbb8a6",radius=10)
    f.shape("MaskletHeader",(808,205,948,225),"#ffe7b9",radius=6,owner="VideoMasklet")
    for n,y in enumerate((228,282,335),1):
        f.slot(f"Masklet_Frame_{n}",(813,y,944,y+50),"VideoMasklet",radius=6)
    f.shape("MemoryField",(70,375,805,465),"#d1f2ef",radius=13,gradient="#c9eeeb")
    f.group_root("MemoryEncoder",(441,389,614,426),"#a6e4e4","#79c6c5",radius=7)
    f.group_root("Bank",(699,373,794,438))
    f.shape("BankBody",(699,381,794,428),"#82cfca","#276c70",radius=3,owner="Bank",gradient="#97ded5")
    f.shape("BankBase",(699,415,794,438),"#82cfca","#276c70",kind="oval",owner="Bank")
    f.shape("BankFront",(700,391,793,427),"#82cfca",owner="Bank")
    f.shape("BankCrown",(699,373,794,394),"#a9dfda","#276c70",kind="oval",owner="Bank")
    f.group_root("Read",(464,440,611,461),"#008279",radius=10)
    f.group_root("Write",(632,398,681,418),"#008279",radius=9)
    f.edge("Timeline",[(24,170),(899,170)],stroke="#14365c",width=1.6)
    for i,x in enumerate((141,422,720)):
        f.shape(f"TimePoint{i+1}",(x-7,163,x+7,177),"#e3f4fd" if i<2 else "#fff0c9",
                "#24405d" if i<2 else "#bd7c21",kind="oval")
    for name,pts,a,b in (
        ("CurrentToImage",[(127,273),(152,273)],"Current","ImageEncoder"),
        ("TokensToAttention",[(289,273),(316,273)],"FrameTokens","MemoryAttention"),
        ("MemoryToMaskDecoder",[(433,273),(467,273)],"MemoryAttention","MaskDecoder"),
        ("DecoderToMask",[(582,273),(612,273)],"MaskDecoder","FrameMask"),
        ("PromptToDecoder",[(525,322),(525,303)],"PromptEncoder","MaskDecoder"),
        ("MaskToMasklet",[(770,273),(807,273)],"FrameMask","VideoMasklet"),
        ("MaskToMemoryEncoder",[(634,319),(634,389)],"FrameMask","MemoryEncoder"),
        ("WriteToBank",[(681,408),(699,408)],"Write","Bank")):
        f.edge(name,pts,a,b)
    f.edge("UnconditionedA",[(269,301),(269,397),(274,407),(355,407)],"FrameTokens",arrow=False)
    f.edge("UnconditionedB",[(369,407),(441,407)],target="MemoryEncoder")
    f.edge("EncoderToWrite",[(614,407),(632,407)],"MemoryEncoder","Write",arrow=False)
    f.edge("BankToRead",[(749,438),(749,445),(742,450),(611,450)],"Bank","Read",stroke="#00847d",width=2.5,arrow=False)
    f.edge("ReadToAttentionA",[(464,450),(371,450),(362,441),(362,433)],"Read",stroke="#00847d",width=2.5,arrow=False)
    f.edge("ReadToAttentionB",[(362,429),(362,302)],target="MemoryAttention",stroke="#00847d",width=2.5)
    return f
