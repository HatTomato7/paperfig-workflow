"""Hand-composed Visio geometry for five independent paper figures."""
INK = "#18354A"
BLUE = "#E4EFF9"
TEAL = "#DFF4EF"
GOLD = "#FFECC8"
VIOLET = "#EDE8FA"
ROSE = "#FCE8E0"
GRAY = "#F1F5F7"
NAVY = "#2D5975"
PURPLE = "#674493"


class Figure:
    def __init__(self, plan):
        self.plan = plan
        self.boxes = {}
        self.layers = {"underlays": [], "illustrations": []}
        self.edges = {}
        self.text((30, 12, 1570, 74), plan["objective"], 43, True, align=0)
        height = plan["canvas"][1]
        self.text((30, height-48, 1570, height-12),
                  "Illustrative assets and intermediate states", 20, align=0, ink="#506878")

    def box(self, key, bounds, fill=BLUE, size=25, photo=False, line=None):
        row = dict(id=key, box=bounds, text=self.plan["labels"][key], fill=fill, stroke=line,
                   size=size, bold=True, rounding=13)
        if photo:
            row["bottom_margin"] = 9
        self.boxes[key] = row

    def rect(self, bounds, fill=None, stroke=None, layer="illustrations", **attrs):
        stack = self.layers[layer]
        stack.append(dict(id=f"{layer}_{len(stack)+1}", box=bounds, fill=fill, stroke=stroke, **attrs))

    def text(self, bounds, value, size=22, bold=False, align=1, ink=INK):
        self.rect(bounds, text=value, size=size, bold=bold, align=align, ink=ink)

    def zone(self, bounds, name, fill=GRAY, ink=NAVY):
        self.rect(bounds, fill, layer="underlays", rounding=15)
        l, t, r, _ = bounds
        self.text((l+12, t+4, r-12, t+40), name, 22, True, 0, ink)

    def art(self, bounds, key, run):
        self.rect(bounds, file=f"art/{key}.png")

    def line(self, points, color=NAVY, width=1.3, fill=None):
        stack = self.layers["illustrations"]
        stack.append(dict(id=f"Path_{len(stack)+1}", points=points, stroke=color, weight=width, fill=fill))

    def route(self, source, target, points, color=INK, dash=False, glue=False):
        self.edges[source, target] = dict(**{"from": source, "to": target}, points=points,
                                          color=color, dashed=dash, glue=glue, weight=2.3, vector_tip=True)

    def tiles(self, x, y, count, colors, width=19, space=5):
        for i in range(count):
            self.rect((x+i*(width+space), y, x+i*(width+space)+width, y+width),
                      colors[i%len(colors)], "#96AEBE", rounding=3)

    def output(self):
        return dict(canvas=self.plan["canvas"], font="Arial", boxes=list(self.boxes.values()),
                    edges=[self.edges[tuple(edge)] for edge in self.plan["edges"]], **self.layers)


def dust(f, run):
    f.zone((26, 93, 269, 589), "Paired viewpoints", "#F6F8FA")
    f.zone((289, 93, 962, 589), "Pairwise pointmap regression", "#F5F7FC")
    f.zone((984, 93, 1572, 589), "Shared geometry", "#F1F9F8")
    f.box("V1", (43,155,249,326), GRAY, photo=True)
    f.box("V2", (43,378,249,549), GRAY, photo=True)
    for key, t in (("E1",205),("E2",428),("D1",205),("D2",428)):
        x = 319 if key.startswith("E") else 513
        f.box(key,(x,t,x+149,t+70), BLUE if key.startswith("E") else VIOLET,23)
    f.box("P1",(723,152,941,326),TEAL,22,True)
    f.box("P2",(723,375,941,549),TEAL,22,True)
    f.box("Align",(1014,300,1219,390),TEAL,26)
    f.box("Cloud",(1257,167,1549,526),BLUE,29,True)
    f.box("Graph",(365,603,719,642),VIOLET,23)
    for key,bounds in (("view1",(52,162,240,282)),("view2",(52,385,240,505)),
                       ("maps1",(734,166,930,249)),("maps2",(734,389,930,472)),
                       ("cloud",(1268,182,1538,473))):
        f.art(bounds,key,run)
    for src,tgt,pts in (
        ("V1","E1",[(249,240),(319,240)]),("V2","E2",[(249,463),(319,463)]),
        ("E1","D1",[(468,240),(513,240)]),("E2","D2",[(468,463),(513,463)]),
        ("D1","P1",[(662,240),(723,240)]),("D2","P2",[(662,463),(723,463)]),
        ("P1","Align",[(941,240),(1080,240),(1080,300)]),
        ("P2","Align",[(941,463),(1080,463),(1080,390)]),
        ("Graph","Align",[(719,622),(1168,622),(1168,390)]),
        ("Align","Cloud",[(1219,345),(1257,345)])):
        f.route(src,tgt,pts)
    f.route("D1","D2",[(554,275),(554,428)],PURPLE)
    f.route("D2","D1",[(622,428),(622,275)],PURPLE)
    f.text((335,309,450,391),"Shared\nweights",21,ink=NAVY)
    f.line([(467,275),(467,428)],"#9BB1C9")
    f.rect((511,324,665,370),VIOLET,text="Cross-attention",size=18,bold=True,rounding=9,ink=PURPLE)
    f.text((989,154,1220,211),"Both maps use camera 1\ncoordinates",21,True)
    f.text((940,486,1161,543),"Global fit for >2 views",20,ink=NAVY)
    f.text((723,582,1100,614),"Confidence-weighted pair constraints",19,ink=PURPLE)


def sam(f, run):
    f.zone((29,95,1570,315),"Video sequence · t−1 → t → t+1","#F2F7FB")
    for index,x in enumerate((53,303,553)):
        f.art((x,143,x+226,283),f"frame{index}",run)
    f.box("Track",(983,139,1540,286),GOLD,25,True)
    for index,x in enumerate((1003,1180,1357)):
        f.art((x,154,x+159,249),f"mask{index}",run)
    f.text((791,178,965,239),"Same object\nthrough time",23,True)
    f.zone((29,341,1570,533),"Process one frame","#F7FAFC")
    f.zone((29,553,1570,711),"Object memory","#EAF7F4", "#22776E")
    for id,b,fill in (
        ("Frame",(56,421,215,484),BLUE),("Image",(258,421,434,484),BLUE),
        ("Attention",(496,421,711,484),TEAL),("Decoder",(788,421,985,484),VIOLET),
        ("Mask",(1063,421,1234,484),GOLD),("Prompt",(805,363,967,400),ROSE),
        ("Encode",(1060,600,1240,670),TEAL),("Bank",(492,600,714,670),TEAL)):
        f.box(id,b,fill,24 if id!="Prompt" else 19)
    for src,tgt,pts in (
        ("Frame","Image",[(215,452),(258,452)]),("Image","Attention",[(434,452),(496,452)]),
        ("Attention","Decoder",[(711,452),(788,452)]),("Decoder","Mask",[(985,452),(1063,452)]),
        ("Prompt","Decoder",[(886,400),(886,421)]),("Mask","Track",[(1148,421),(1148,286)]),
        ("Mask","Encode",[(1148,484),(1148,600)])):
        f.route(src,tgt,pts)
    f.route("Image","Encode",[(345,484),(345,694),(1110,694),(1110,670)])
    f.route("Encode","Bank",[(1060,637),(714,637)],"#22776E")
    f.route("Bank","Attention",[(600,600),(600,484)],"#22776E")
    f.text((706,664,1045,691),"Unconditioned image features",20,True)
    f.text((758,595,1048,630),"Write current memory",20,True,ink="#22776E")
    f.text((373,578,583,604),"Read past memory",19,True,ink="#22776E")
    f.text((974,363,1290,400),"Optional click, box or mask",20,align=0)


def ldm(f,run):
    f.zone((30,89,1568,270),"Denoiser training · encode pixels and add noise","#FFF6EE")
    f.zone((30,289,1568,737),"Text-to-image sampling · operate in latent space","#F4F3FC")
    for id,b,fill in (
        ("Train",(48,139,207,246),ROSE),("Enc",(246,157,416,225),ROSE),("Z0",(460,157,615,225),VIOLET),
        ("Noise",(670,157,866,225),ROSE),("Start",(49,401,218,472),VIOLET),
        ("State",(258,401,420,472),VIOLET),("Unet",(490,365,774,515),BLUE),
        ("Update",(825,401,1008,472),VIOLET),("Final",(1052,401,1207,472),VIOLET),
        ("Dec",(1251,401,1383,472),ROSE),("Result",(1415,346,1552,529),ROSE),
        ("Text",(52,610,221,677),GOLD),("TextEnc",(257,610,426,677),GOLD),
        ("Cross",(492,600,775,690),GOLD)):
        f.box(id,b,fill,20 if id in {"Train","Result"} else 23,id in {"Train","Result","Unet"})
    f.art((55,143,200,198),"train",run)
    f.art((1423,350,1544,461),"result",run)
    for i,h in enumerate((66,52,39,27,39,52,66)):
        x=512+i*35
        f.rect((x,413-h/2,x+23,413+h/2),("#8DB9DA" if i<4 else "#B6A8E3"),rounding=3)
    for x,y in ((484,133),(540,133),(594,133)):
        f.tiles(x,y,2,("#9E83C9","#C6B8E8"),14,3)
    for src,tgt,pts in (
        ("Train","Enc",[(207,191),(246,191)]),("Enc","Z0",[(416,191),(460,191)]),
        ("Z0","Noise",[(615,191),(670,191)]),("Start","State",[(218,436),(258,436)]),
        ("State","Unet",[(420,436),(490,436)]),("Unet","Update",[(774,436),(825,436)]),
        ("Update","Final",[(1008,436),(1052,436)]),("Final","Dec",[(1207,436),(1251,436)]),
        ("Dec","Result",[(1383,436),(1415,436)]),("Text","TextEnc",[(221,643),(257,643)]),
        ("TextEnc","Cross",[(426,643),(492,643)]),("Cross","Unet",[(620,600),(620,515)])):
        f.route(src,tgt,pts,"#9A681F" if src in {"Text","TextEnc","Cross"} else INK)
    f.route("Noise","Unet",[(760,225),(760,326),(632,326),(632,365)],"#A75034",True)
    f.route("Update","State",[(904,472),(904,550),(343,550),(343,472)],PURPLE)
    f.text((612,521,890,548),"Repeat for t → t−1",22,True,ink=PURPLE)
    f.text((803,581,1544,626),"Cross-attention inside the U-Net",28,True,0)
    f.text((805,630,1057,665),"Q · latent features",22,False,0)
    f.text((1062,630,1298,665),"K, V · text tokens",22,False,0)
    f.tiles(816,674,7,("#AB99D8","#CCC0EA"),18)
    f.tiles(1070,674,7,("#F1BC62","#FFE1A6"),18)
    f.rect((1289,647,1545,705),VIOLET,text="softmax(QKᵀ/√d)V",size=23,bold=True,rounding=8)
    f.text((909,169,1505,225),"Sample a time step and predict the added noise",24,False,0)


def detr(f,run):
    f.zone((29,97,1570,468),"Detector · backbone, encoded features and object queries","#F3F7FB")
    f.zone((286,489,1485,749),"Local operator · magnified sampling on two of four levels","#EEF8F7")
    for id,b,fill,photo in (
        ("Image",(48,202,224,421),BLUE,True),("Backbone",(263,245,414,315),BLUE,False),
        ("Scales",(449,190,661,378),BLUE,True),("Encoder",(699,233,886,326),TEAL,False),
        ("Decoder",(927,233,1130,326),VIOLET,False),("Queries",(937,148,1121,200),VIOLET,False),
        ("Head",(1169,241,1307,317),GOLD,False),("Out",(1341,202,1547,421),GOLD,True),
        ("Offsets",(336,595,543,672),VIOLET,False),("Samples",(601,552,1054,709),TEAL,True),
        ("Pool",(1130,595,1433,672),BLUE,False)):
        f.box(id,b,fill,22,photo)
    f.art((55,209,217,376),"street",run)
    f.art((1363,209,1525,376),"street",run)
    f.rect((1372,254,1493,351),None,"#B74A1F",weight=3)
    f.rect((1488,232,1529,290),None,"#19866D",weight=2)
    for idx,(x,y,w,h) in enumerate(((470,208,157,83),(493,229,134,72),(516,250,111,61),(539,270,88,50))):
        f.line([(x,y+h),(x+33,y),(x+w,y),(x+w-32,y+h),(x,y+h)],"#5686A9",1.5,
               ("#8CB3D1","#AACCE1","#C6DEF0","#E2EFF8")[idx])
    for x,y in ((655,570),(853,570)):
        f.rect((x,y,x+149,y+98),"#E3EDF6","#8BAFC1")
        for line_x in range(x+18,x+149,18):
            f.line([(line_x,y),(line_x,y+98)],"#B9CDD8",0.6)
        for line_y in range(y+16,y+98,16):
            f.line([(x,line_y),(x+149,line_y)],"#B9CDD8",0.6)
        for i,(dx,dy) in enumerate(((56,42),(84,18),(117,64),(35,69))):
            fill=("#253D63","#C95626","#008875","#6843A3")[i]
            if i: f.line([(x+56,y+42),(x+dx,y+dy)],fill,1.2)
            f.rect((x+dx-6,y+dy-6,x+dx+6,y+dy+6),fill,ellipse=True)
    for src,tgt,pts in (
        ("Image","Backbone",[(224,280),(263,280)]),("Backbone","Scales",[(414,280),(449,280)]),
        ("Scales","Encoder",[(661,280),(699,280)]),("Encoder","Decoder",[(886,280),(927,280)]),
        ("Queries","Decoder",[(1029,200),(1029,233)]),("Decoder","Head",[(1130,280),(1169,280)]),
        ("Head","Out",[(1307,280),(1341,280)]),("Offsets","Samples",[(543,633),(601,633)]),
        ("Samples","Pool",[(1054,633),(1130,633)])):
        f.route(src,tgt,pts)
    f.line([(802,326),(802,486)],"#76A5AB",1.6)
    f.text((828,350,1200,395),"Deformable cross-attention",21,True,0)
    f.text((654,350,793,397),"Encoder self-attention",19,True)
    f.text((828,399,1200,430),"Decoder: query self-attention",20,False,0)
    f.text((1138,686,1442,723),"Bilinear values · normalized weights",20)
    f.text((48,501,270,654),"Reference point\n+ learned offsets\n\n4 levels in the model",22,True,0)


def albef(f,run):
    f.zone((32,112,470,589),"Two unimodal towers","#F3F7FB")
    f.zone((480,112,848,589),"Align","#FDF6E9")
    f.zone((861,112,1567,589),"Fuse and supervise","#F0F8F5")
    f.rect((32,614,1567,725),VIOLET,layer="underlays",rounding=16)
    for id,b,fill,photo in (
        ("Image",(51,174,218,346),ROSE,True),("Caption",(51,404,218,552),BLUE,True),
        ("ViT",(260,234,444,300),ROSE,False),("Bert",(260,442,444,508),BLUE,False),
        ("ITC",(532,330,788,481),GOLD,True),("Mine",(590,186,780,242),GOLD,False),
        ("Fuse",(927,294,1165,444),TEAL,True),("ITM",(1271,230,1523,296),TEAL,False),
        ("MLM",(1271,428,1523,494),TEAL,False),("Teacher",(493,651,1081,706),VIOLET,False)):
        f.box(id,b,fill,24,photo)
    f.art((58,180,211,308),"bird",run)
    f.text((55,414,216,500),"a kingfisher\non a branch",22,True)
    for row in range(4):
        for col in range(4):
            x,y=600+30*col,342+25*row
            f.rect((x,y,x+28,y+23),("#376FA4" if row==col else ("#BDD8EF" if (row+col)%3 else "#DCEAF7")))
    for idx,(label,fill) in enumerate((("Self-attention",BLUE),("Cross-attention",GOLD),("Feed-forward",GRAY))):
        y=306+32*idx
        f.rect((950,y,1140,y+27),fill,text=label,size=18,rounding=4)
    for src,tgt,pts in (
        ("Image","ViT",[(218,267),(260,267)]),("Caption","Bert",[(218,475),(260,475)]),
        ("ViT","ITC",[(444,276),(505,276),(505,362),(532,362)]),
        ("Bert","ITC",[(444,475),(532,442)]),
        ("ViT","Fuse",[(444,246),(892,246),(892,317),(927,317)]),
        ("Bert","Fuse",[(444,497),(890,497),(890,416),(927,416)]),
        ("Fuse","ITM",[(1165,328),(1210,328),(1210,263),(1271,263)]),
        ("Fuse","MLM",[(1165,413),(1210,413),(1210,461),(1271,461)])):
        f.route(src,tgt,pts)
    f.route("ITC","Mine",[(649,330),(649,242)],"#A86720")
    f.route("Mine","ITM",[(780,208),(1118,208),(1118,179),(1398,179),(1398,230)],"#A86720",True)
    f.route("ViT","Teacher",[(282,300),(282,379),(469,379),(469,669),(493,669)],PURPLE,True)
    f.route("Bert","Teacher",[(365,508),(365,691),(493,691)],PURPLE,True)
    f.route("Fuse","Teacher",[(1060,444),(1060,651)],PURPLE,True)
    f.route("Teacher","ITC",[(667,651),(667,481)],"#9B2870",True)
    f.route("Teacher","MLM",[(1081,683),(1459,683),(1459,494)],"#9B2870",True)
    f.text((33,619,459,658),"EMA of student parameters",22,True,0,ink=PURPLE)
    f.text((699,552,974,589),"Soft ITC targets",20,True,0,ink="#9B2870")
    f.text((1269,631,1496,660),"Soft MLM targets",20,True,0,ink="#9B2870")
    f.text((1117,140,1540,173),"Hard negatives supervise ITM",21,True,0,ink="#A86720")
    f.text((1162,527,1418,564),"Pretraining losses",21,True)
    f.text((473,511,652,551),"Projected [CLS]\nembeddings",18,True)
