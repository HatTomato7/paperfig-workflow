"""Measured Visio Fig specification for the coastal validation schematic."""

f.font = "Arial"
ink = "#26373A"
blue = "#135F61"
amber = "#A35827"
water = "#DCEFEF"
land = "#DDD4BD"
wash = "#EAF5F2"
rule = "#77918E"


def pt(x, y):
    return x, y - 105


def box(x0, y0, x1, y1, *, fill=None, line=None, r=0, name=""):
    return f.rect(*pt(x0, y0), *pt(x1, y1), fill=fill, line=line, r=r, lw=2.2, name=name)


def label(x, y, text, size=29, *, color=ink, bold=False, name=""):
    return f.text(*pt(x, y), text, size=size, color=color, bold=bold, name=name)


def poly(points, **style):
    return f.poly([pt(*p) for p in points], **style)


def line(points, *, color=blue, lw=3, name=""):
    return f.line(*(pt(*p) for p in points), color=color, lw=lw, name=name)


def arrow(name, points, *, color=blue, dashed=False):
    return f.arrow(*(pt(*p) for p in points), color=color, lw=3.8, head=16,
                   headw=13, round=9, dash=(11, 8) if dashed else None, name=name)


def station(x, y, held=False, size=13):
    if held:
        poly([(x, y-size), (x+size,y), (x,y+size), (x-size,y)],
             fill="#FFFFFF", line=amber, lw=3.3)
    else:
        f.circle(*pt(x,y), size, fill=blue, line="#FFFFFF", lw=1.8)


for x, text in ((43,"a   Station split"), (548,"b   Calibration"), (1059,"c   Independent check")):
    f.text(*pt(x, 153), text, size=33, bold=True, color=ink, anchor="l")

with f.g("Fictitious inlet"):
    box(35,211,455,735,fill=water)
    west = [(35,211),(117,211),(142,230),(167,240),(171,255),(155,271),(154,289),
            (142,301),(128,294),(125,275),(115,282),(104,308),(83,317),(61,316),
            (49,330),(52,345),(78,354),(98,354),(119,365),(131,390),(116,414),
            (99,423),(77,416),(61,425),(56,449),(72,471),(87,474),(101,488),
            (101,516),(118,535),(146,540),(167,528),(194,538),(204,556),
            (187,576),(163,580),(145,605),(119,610),(130,629),(118,643),
            (109,665),(93,683),(66,699),(35,715)]
    east = [(373,211),(455,211),(455,495),(438,490),(418,484),(400,466),
            (388,443),(370,440),(354,425),(350,405),(333,392),(323,371),
            (338,346),(366,340),(394,325),(393,307),(376,295),(360,289),
            (347,274),(318,267),(313,253),(327,244),(347,242),(361,225)]
    south = [(455,505),(455,735),(183,735),(206,710),(218,693),(243,678),
             (272,659),(308,654),(338,660),(370,655),(399,640),(416,616),
             (412,598),(397,587),(384,574),(391,553),(418,542),(432,517)]
    for bank in (west,east,south):
        poly(bank, fill=land, line=None)
    for bank in (west[1:], east[3:]+east[:1], south[2:]):
        line(bank, color="#8D927E", lw=1.4)
    for x,y in ((219,288),(164,369),(364,503),(229,616)):
        station(x,y)
    for x,y in ((303,318),(120,468),(342,622)):
        station(x,y,True)
    with f.g("Buoy illustration"):
        line([(242,407),(242,457)], color=ink, lw=2)
        poly([(243,410),(258,415),(243,421)], fill="#C67B37", line=None)
        poly([(234,447),(250,447),(257,465),(226,465)],fill="#D6A45B",line=ink,lw=2)
        for y in (471,481):
            line([(213,y),(225,y+3),(237,y),(250,y+3),(264,y),(275,y+2)],color=blue,lw=1.6)

for y, held, text in ((787,False,"Fit stations"),(861,True,"Held-out stations")):
    station(58,y,held,size=14)
    f.text(*pt(91,y), text, size=26, color=ink, anchor="l", name="Heldout" if held else "Fit")

with f.g("QualityControl"):
    box(580,212,942,374,fill="#FFFFFF",line=rule,r=20)
    label(761,245,"Quality control",size=32,bold=True)
    for y in (284,314,344):
        line([(650,y),(659,y+9),(677,y-10)],lw=2.6)
        line([(705,y),(869,y)],color=rule,lw=2.3)

with f.g("FitParameters"):
    box(552,427,977,641,fill=wash,r=22)
    label(765,467,"Fit parameters",size=35,bold=True)
    for y,x in ((513,834),(553,697)):
        line([(623,y),(905,y)],color=rule,lw=2.5)
        f.circle(*pt(x,y),9,fill=blue,line=None)
    label(765,605,"ŷ = f(x; θ)",size=31,color=blue,name="Formula")

label(765,707,"Freeze parameters",size=28,bold=True,name="Freeze")
f.rect(*pt(647,770), *pt(883,825), fill="#F1F7F6", line=rule, lw=2.2, r=15,
       text="Predict", size=30, bold=True, color=ink, name="Predict")

with f.g("Pairing"):
    box(1056,343,1501,596,fill="#FFFFFF",line=rule,r=20)
    label(1278,378,"Pair at held-out stations",size=30,bold=True,name="Pair")
    for x, text, color in ((1095,"Prediction",blue),(1304,"Observation",amber)):
        poly([(x,411),(x+158,411),(x+158,534),(x+135,558),(x,558)],
             fill="#FAFCFC",line=color,lw=2)
        line([(x+135,558),(x+135,534),(x+158,534)],color=color,lw=1.6)
        label(x+79,439,text,size=24,bold=True,color=color)
        for y in (477,495,513):
            line([(x+24,y),(x+132,y)],color=color,lw=2)

with f.g("Evaluation"):
    box(1080,690,1501,861,fill="#FCF8F3",line="#BD937A",r=18)
    label(1290,720,"Verification metrics",size=29,bold=True,name="Score")
    line([(1107,745),(1474,745)],color="#C8B4A7",lw=1.4)
    for y, text in ((774,"Error"),(822,"Coverage")):
        f.circle(*pt(1133,y),8,fill=None,line=amber,lw=1.9)
        f.text(*pt(1156,y),text,size=26,color=ink,anchor="l")

arrow("Fit to QC",[(273,787),(506,787),(506,296),(580,296)])
arrow("QC to Fit parameters",[(765,374),(765,425)])
arrow("Fit parameters to Freeze",[(765,641),(765,682)])
arrow("Freeze to Predict",[(765,726),(765,770)])
arrow("Prediction to Pair",[(883,797),(997,797),(997,459),(1056,459)])
arrow("Held-out observations to Pair",[(330,861),(1028,861),(1028,543),(1056,543)],
      color=amber,dashed=True)
arrow("Pairing to metrics",[(1286,596),(1286,690)])
