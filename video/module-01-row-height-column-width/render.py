import sys, subprocess, json, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS=1920,1080,30
S=1.8  # px scale vs 100% zoom
F="/usr/share/fonts/opentype/inter/"; C="/usr/share/fonts/truetype/crosextra/"
def font(p,s): return ImageFont.truetype(p,s)
cell=font(C+"Carlito-Regular.ttf",26); cellb=font(C+"Carlito-Bold.ttf",26)
ui=font(F+"Inter-Regular.otf",22); uib=font(F+"Inter-SemiBold.otf",22); uis=font(F+"Inter-Regular.otf",18)
NAVY=(23,43,58); TEAL=(31,111,98); SEL=(214,232,226); GRIDC=(218,220,224); HDR=(243,244,246)

def cw(chars): return int((chars*7+5)*S)
def rh(pt): return int(pt*4/3*S)
data=[["ProductID","Description","Unit","Price (kr)","Status"],
["P-1001","Stainless steel mixing bowl 5 L","PCS",1249.50,"Active"],
["P-1002","Disposable cutlery set, wooden","BOX",89.00,"Active"],
["P-1003","Organic rapeseed oil 10 L can","L",349.95,"Inactive"],
["P-1004","Paper napkins 33x33 cm, white","PCS",12.75,"Active"],
["P-1005","Chef knife 21 cm, black handle","PCS",1899.00,"Active"]]
fmt=lambda v:f"{v:,.2f}" if isinstance(v,float) else v
def tw(t,f=cell): return f.getlength(t)
def fitchars(px): return (px/S-5)/7
AUTO_D=fitchars(max(tw(fmt(r[3]),cellb if i==0 else cell) for i,r in enumerate(data))+16)
AUTO_B=fitchars(max(tw(r[1],cellb if i==0 else cell) for i,r in enumerate(data))+16)

def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def lerp(a,b,x): return a+(b-a)*ease(x)
def seg(t,a,b): return 0 if t<=a else 1 if t>=b else (t-a)/(b-a)

TOP=236; HEADH=36; ROWX=60
FORMAT_BTN=(1660,98,1800,176)
MENU=["Row Height…","AutoFit Row Height","Column Width…","AutoFit Column Width","Default Width…"]
MENU_X,MENU_Y,MENU_W,ITEM_H=1540,180,300,50
def menu_item_center(i): return (MENU_X+150, MENU_Y+44+i*ITEM_H+ITEM_H//2)

def draw_sheet(st):
    im=Image.new("RGB",(W,H),"white"); d=ImageDraw.Draw(im)
    # title bar + tabs + ribbon
    d.rectangle([0,0,W,44],fill=NAVY); d.text((24,10),"Products.xlsx  –  Spreadsheet",font=uis,fill=(220,230,235))
    tabs=["File","Home","Insert","Page Layout","Formulas","Data","View"]; x=24
    d.rectangle([0,44,W,84],fill=(245,247,248))
    for tb in tabs:
        f=uib if tb=="Home" else ui; d.text((x,52),tb,font=f,fill=NAVY if tb=="Home" else (90,100,110))
        if tb=="Home": d.rectangle([x,80,x+tw(tb,f),83],fill=TEAL)
        x+=tw(tb,f)+40
    d.rectangle([0,84,W,190],fill=(250,251,251)); d.line([0,190,W,190],fill=GRIDC,width=2)
    for i,(g,gx) in enumerate([("Clipboard",24),("Font",250),("Alignment",640),("Number",960),("Styles",1220)]):
        d.rounded_rectangle([gx,98,gx+180 if i!=1 else gx+360,160],8,fill=(238,241,242)); d.text((gx+12,164),g,font=uis,fill=(140,148,156))
    d.text((1505,164),"Cells",font=uis,fill=(140,148,156))
    for i,lab in enumerate(["Insert","Delete"]):
        d.rounded_rectangle([1480+i*0,98+i*0,1480,98],0)
    d.text((1480,104),"Insert",font=ui,fill=(80,90,100)); d.text((1480,136),"Delete",font=ui,fill=(80,90,100))
    for yy in (116,148): d.polygon([(1565,yy-4),(1579,yy-4),(1572,yy+4)],fill=(80,90,100))
    fb=FORMAT_BTN; hot=st.get("fmt_hot",0)
    d.rounded_rectangle(fb,8,fill=(205,228,221) if hot else (238,241,242),outline=TEAL if hot else (210,214,218),width=2)
    d.rectangle([fb[0]+16,fb[1]+14,fb[0]+44,fb[1]+42],outline=NAVY,width=3); d.line([fb[0]+16,fb[1]+28,fb[0]+44,fb[1]+28],fill=NAVY,width=2)
    d.text((fb[0]+56,fb[1]+16),"Format",font=uib,fill=NAVY); d.polygon([(fb[0]+90,fb[1]+52),(fb[0]+106,fb[1]+52),(fb[0]+98,fb[1]+61)],fill=NAVY)
    # formula bar
    d.rectangle([0,190,W,TOP],fill="white"); d.line([0,TOP,W,TOP],fill=GRIDC,width=2)
    d.text((20,200),st.get("namebox","A1"),font=ui,fill=NAVY); d.line([130,194,130,232],fill=GRIDC,width=2)
    d.text((150,200),"fx",font=uib,fill=(140,148,156)); d.text((200,200),st.get("fbar",""),font=cell,fill=(40,40,40))
    # grid geometry
    widths=[cw(st["w"].get(c,8.43)) for c in "ABCDEFGHIJKLMNOPQ"]
    xs=[ROWX]; [xs.append(xs[-1]+w) for w in widths]
    heights=[rh(st["h"].get(r,15)) for r in range(1,40)]
    ys=[TOP+HEADH]; [ys.append(ys[-1]+h) for h in heights]
    selc=st.get("selc",set()); selr=st.get("selr",set())
    # cells bg
    for ci,c in enumerate("ABCDEFGHIJKLMNOPQ"):
        for ri in range(len(heights)):
            r=ri+1
            if c in selc or r in selr:
                d.rectangle([xs[ci],ys[ri],xs[ci+1],ys[ri+1]],fill=SEL)
    for xx in xs: d.line([xx,TOP,xx,H],fill=GRIDC,width=1)
    for yy in ys: d.line([0,yy,W,yy],fill=GRIDC,width=1)
    # headers
    d.rectangle([0,TOP,W,TOP+HEADH],fill=HDR); d.rectangle([0,TOP,ROWX,H],fill=HDR)
    for ci,c in enumerate("ABCDEFGHIJKLMNOPQ"):
        on=c in selc
        if on: d.rectangle([xs[ci],TOP,xs[ci+1],TOP+HEADH],fill=(196,222,214)); d.line([xs[ci],TOP+HEADH-2,xs[ci+1],TOP+HEADH-2],fill=TEAL,width=4)
        d.text(((xs[ci]+xs[ci+1])/2,TOP+HEADH/2),c,font=uib if on else ui,fill=NAVY if on else (90,100,110),anchor="mm")
    for ri in range(len(heights)):
        if ys[ri]>H: break
        on=(ri+1) in selr
        if on: d.rectangle([0,ys[ri],ROWX,ys[ri+1]],fill=(196,222,214)); d.line([ROWX-3,ys[ri],ROWX-3,ys[ri+1]],fill=TEAL,width=4)
        d.text((ROWX/2,(ys[ri]+ys[ri+1])/2),str(ri+1),font=uib if on else ui,fill=NAVY if on else (90,100,110),anchor="mm")
    for xx in xs: d.line([xx,TOP,xx,TOP+HEADH],fill=(205,208,212),width=1)
    # cell text
    for ri,row in enumerate(data):
        for ci,v in enumerate(row):
            f=cellb if ri==0 else cell; t=fmt(v); x0,x1=xs[ci],xs[ci+1]; yc=ys[ri+1]-8
            if isinstance(v,float):
                if tw(t,f)>x1-x0-12: t="#"*max(1,int((x1-x0-12)//tw("#",f)))
                d.text((x1-8,yc),t,font=f,fill=(30,30,30),anchor="rs")
            else:
                while t and tw(t,f)>x1-x0-10: t=t[:-1]
                d.text((x0+6,yc),t,font=f,fill=(30,30,30),anchor="ls")
    # selection border
    if selc:
        cols=sorted("ABCDEFGHIJKLMNOPQ".index(c) for c in selc); d.rectangle([xs[cols[0]],TOP+HEADH,xs[cols[-1]+1],H],outline=TEAL,width=4)
    if selr:
        rs=sorted(selr); d.rectangle([ROWX,ys[rs[0]-1],W,ys[rs[-1]]],outline=TEAL,width=4)
    st["_xs"],st["_ys"]=xs,ys
    # highlights (pulse rings)
    for (box,a) in st.get("rings",[]):
        if a>0:
            ov=Image.new("RGBA",(W,H)); od=ImageDraw.Draw(ov); od.rounded_rectangle(box,10,outline=(214,69,65,int(255*a)),width=5); im.paste(ov,(0,0),ov)
    # menu
    if st.get("menu"):
        a=st["menu"]; mh=int((44+len(MENU)*ITEM_H+10)*a)
        ov=Image.new("RGBA",(W,H)); od=ImageDraw.Draw(ov)
        od.rounded_rectangle([MENU_X+4,MENU_Y+6,MENU_X+MENU_W+4,MENU_Y+mh+6],10,fill=(0,0,0,40))
        od.rounded_rectangle([MENU_X,MENU_Y,MENU_X+MENU_W,MENU_Y+mh],10,fill=(255,255,255,255),outline=(200,205,210,255),width=2)
        im.paste(ov,(0,0),ov); d=ImageDraw.Draw(im)
        if a>0.9:
            d.text((MENU_X+18,MENU_Y+12),"Cell Size",font=uib,fill=(120,128,136))
            for i,it in enumerate(MENU):
                y=MENU_Y+44+i*ITEM_H
                if st.get("hover")==i: d.rounded_rectangle([MENU_X+6,y+2,MENU_X+MENU_W-6,y+ITEM_H-2],6,fill=(205,228,221))
                d.text((MENU_X+22,y+ITEM_H/2),it,font=uib if st.get("hover")==i else ui,fill=NAVY,anchor="lm")
    # dialog
    dg=st.get("dialog")
    if dg:
        ov=Image.new("RGBA",(W,H),(0,0,0,int(60*dg["a"]))); im.paste(ov,(0,0),ov); d=ImageDraw.Draw(im)
        bx=[760,400,1160,640]; d.rounded_rectangle([bx[0]+6,bx[1]+8,bx[2]+6,bx[3]+8],12,fill=(150,155,160)); d.rounded_rectangle(bx,12,fill="white",outline=(190,196,200),width=2)
        d.text((bx[0]+24,bx[1]+20),dg["title"],font=uib,fill=NAVY); d.text((bx[0]+24,bx[1]+86),dg["label"],font=ui,fill=(60,70,80))
        ib=[bx[0]+210,bx[1]+76,bx[2]-28,bx[1]+124]; d.rectangle(ib,outline=TEAL,width=3)
        if dg.get("sel"): d.rectangle([ib[0]+8,ib[1]+8,ib[0]+12+tw(dg["text"],ui),ib[3]-8],fill=(180,213,203))
        d.text((ib[0]+10,ib[1]+24),dg["text"],font=ui,fill=(20,20,20),anchor="lm")
        if dg.get("caret"): cx=ib[0]+12+tw(dg["text"],ui); d.line([cx,ib[1]+10,cx,ib[3]-10],fill=(20,20,20),width=2)
        okb=[bx[2]-250,bx[3]-70,bx[2]-140,bx[3]-24]; cab=[bx[2]-128,bx[3]-70,bx[2]-24,bx[3]-24]
        d.rounded_rectangle(okb,8,fill=(20,90,78) if dg.get("ok") else TEAL); d.text(((okb[0]+okb[2])/2,(okb[1]+okb[3])/2),"OK",font=uib,fill="white",anchor="mm")
        d.rounded_rectangle(cab,8,outline=(190,196,200),width=2); d.text(((cab[0]+cab[2])/2,(cab[1]+cab[3])/2),"Cancel",font=ui,fill=NAVY,anchor="mm")
    # callout
    co=st.get("callout")
    if co and co[1]>0:
        txt,a=co; ff=font(F+"Inter-SemiBold.otf",34); w_=ff.getlength(txt)+64
        ov=Image.new("RGBA",(W,H)); od=ImageDraw.Draw(ov); y0=H-130+int(20*(1-a))
        od.rounded_rectangle([(W-w_)/2,y0,(W+w_)/2,y0+80],40,fill=NAVY+(int(235*a),)); od.text((W/2,y0+40),txt,font=ff,fill=(255,255,255,int(255*a)),anchor="mm"); im.paste(ov,(0,0),ov)
    # cursor
    if st.get("cur"):
        x,y=st["cur"]; d=ImageDraw.Draw(im)
        if st.get("click",0)>0:
            r=int(10+30*st["click"]); d.ellipse([x-r,y-r,x+r,y+r],outline=(31,111,98),width=4)
        if st.get("resize"):
            d.polygon([(x-22,y),(x-10,y-10),(x-10,y+10)],fill=(20,20,20)); d.polygon([(x+22,y),(x+10,y-10),(x+10,y+10)],fill=(20,20,20)); d.rectangle([x-2,y-18,x+2,y+18],fill=(20,20,20))
        else:
            p=[(x,y),(x,y+34),(x+9,y+26),(x+16,y+41),(x+22,y+38),(x+15,y+24),(x+26,y+24)]
            d.polygon(p,fill="white"); d.line(p+[p[0]],fill=(10,10,10),width=2)
    return im

def colx(st,c): xs=st["_xs"]; i="ABCDEFGHIJKLMNOPQ".index(c); return (xs[i]+xs[i+1])/2
def path(t,pts):
    # pts: list of (time,(x,y)); eased move between keyframes
    for (t0,p0),(t1,p1) in zip(pts,pts[1:]):
        if t<=t1: x=seg(t,t0,t1); return (lerp(p0[0],p1[0],x),lerp(p0[1],p1[1],x))
    return pts[-1][1]
def clickfx(t,times):
    for c in times:
        if 0<=t-c<0.35: return 1-(t-c)/0.35
    return 0
def callout(t,txt,a,b): return (txt,min(seg(t,a,a+0.3),1-seg(t,b-0.3,b)))

BASE_W={"A":10,"B":8.43,"C":8.43,"D":5,"E":8.43}
def scene2(t):
    st={"w":dict(BASE_W),"h":{},"namebox":"B2","fbar":data[1][1]}
    im=draw_sheet(st); xs,ys=st["_xs"],st["_ys"]
    a=0.5+0.5*math.sin(t*5) if t>1 else 0
    st["rings"]=[([xs[1]-6,ys[1]-6,xs[2]+6,ys[6]+6],a*seg(t,1,1.4)),([xs[3]-6,ys[1]-6,xs[4]+6,ys[6]+6],a*seg(t,2.6,3))]
    st["callout"]=callout(t,"Text cut off  ·  numbers show ####",1.2,6.5)
    return draw_sheet(st)

def menu_seq(st,t,t_open,t_hover,item,t_click):
    st["fmt_hot"]=t_open-0.4<t<t_click
    if t_open<=t<t_click: st["menu"]=seg(t,t_open,t_open+0.2); st["hover"]=item if t>=t_hover else None

def scene3(t):
    w=dict(BASE_W); st={"w":w,"h":{},"namebox":"B1","fbar":"Description"}
    if t>=6.3: w["B"]=lerp(8.43,28,seg(t,6.3,7.5))
    draw_sheet(st)
    if t>=1.3: st["selc"]={"B"}
    bx=colx(st,"B"); fbc=((FORMAT_BTN[0]+FORMAT_BTN[2])/2,(FORMAT_BTN[1]+FORMAT_BTN[3])/2); mi=menu_item_center(2)
    okc=(910+55-145+105,640-47)
    st["cur"]=path(t,[(0,(1000,700)),(0.5,(1000,700)),(1.2,(bx,TOP+18)),(1.6,(bx,TOP+18)),(2.5,fbc),(3.0,fbc),(3.6,mi),(4.6,(1000,560)),(5.4,(1000,560)),(6.0,okc),(9,okc)])
    st["click"]=clickfx(t,[1.25,2.6,3.8,6.1])
    menu_seq(st,t,2.65,3.5,2,3.85)
    if 3.85<=t<6.25:
        txt="8.43" if t<4.6 else "2" if t<5.0 else "28"
        st["dialog"]={"a":seg(t,3.85,4.05),"title":"Column Width","label":"Column width:","text":txt,"sel":t<4.6,"caret":t>=4.6 and int(t*2)%2==0,"ok":6.1<=t}
    st["callout"]=callout(t,"Home  ›  Format  ›  Column Width…",1.6,6.2) if t<6.2 else callout(t,"Column width: 28 characters",6.4,12)
    return draw_sheet(st)

def scene4(t):
    w=dict(BASE_W); w["B"]=28; h={}
    if t>=5.6:
        for r in range(2,7): h[r]=lerp(15,24,seg(t,5.6,6.8))
    st={"w":w,"h":h,"namebox":"A2","fbar":"P-1001"}; draw_sheet(st); ys=st["_ys"]
    if t>=0.9: st["selr"]=set(range(2,2+max(1,min(5,int(1+(t-0.9)/0.12)))))
    fbc=((FORMAT_BTN[0]+FORMAT_BTN[2])/2,(FORMAT_BTN[1]+FORMAT_BTN[3])/2); mi=menu_item_center(0); okc=(910+55-145+105,640-47)
    st["cur"]=path(t,[(0,(900,800)),(0.8,(ROWX/2,(ys[1]+ys[2])/2)),(1.5,(ROWX/2,(ys[5]+ys[6])/2)),(1.8,(ROWX/2,(ys[5]+ys[6])/2)),(2.6,fbc),(2.9,fbc),(3.4,mi),(4.4,(1000,560)),(4.9,(1000,560)),(5.4,okc),(9,okc)])
    st["click"]=clickfx(t,[0.85,2.7,3.6,5.5])
    menu_seq(st,t,2.75,3.3,0,3.65)
    if 3.65<=t<5.55:
        txt="15" if t<4.2 else "2" if t<4.45 else "24"
        st["dialog"]={"a":seg(t,3.65,3.85),"title":"Row Height","label":"Row height:","text":txt,"sel":t<4.2,"caret":t>=4.2 and int(t*2)%2==0,"ok":5.45<=t}
    st["callout"]=callout(t,"Home  ›  Format  ›  Row Height…",1.8,5.5) if t<5.5 else callout(t,"Row height: 24 points",5.7,10)
    return draw_sheet(st)

def scene5(t):
    w=dict(BASE_W); w["B"]=28
    if t>=2.7: w["D"]=lerp(5,AUTO_D,seg(t,2.7,3.5))
    if t>=4.8: w["B"]=lerp(28,AUTO_B,seg(t,4.8,5.6))
    st={"w":w,"h":{r:24 for r in range(2,7)},"namebox":"D1","fbar":"Price (kr)"}; draw_sheet(st); xs=st["_xs"]
    if 0.9<=t<3.8: st["selc"]={"D"}
    dx=colx(st,"D"); fbc=((FORMAT_BTN[0]+FORMAT_BTN[2])/2,(FORMAT_BTN[1]+FORMAT_BTN[3])/2); mi=menu_item_center(3)
    border=(xs[2],TOP+18)
    st["cur"]=path(t,[(0,(1100,700)),(0.8,(dx,TOP+18)),(1.1,(dx,TOP+18)),(1.8,fbc),(2.0,fbc),(2.4,mi),(3.4,(1000,640)),(4.2,border),(9,border)])
    st["resize"]=t>=4.2
    st["click"]=clickfx(t,[0.85,1.9,2.6,4.55,4.75])
    menu_seq(st,t,1.95,2.35,3,2.65)
    st["callout"]=callout(t,"Format  ›  AutoFit Column Width",1.2,3.9) if t<3.9 else callout(t,"Shortcut: double-click the column border",4.0,10.5)
    return draw_sheet(st)

def card(t,lines,dur,title=False):
    im=Image.new("RGB",(W,H),NAVY); d=ImageDraw.Draw(im)
    for i,(txt,sz,col,t0) in enumerate(lines):
        a=seg(t,t0,t0+0.5)*(1-seg(t,dur-0.4,dur)); f=font(F+("Inter-Bold.otf" if i==0 and title else "Inter-SemiBold.otf"),sz)
        ov=Image.new("RGBA",(W,H)); od=ImageDraw.Draw(ov); y=lines_y[i] if False else None
        yy=card.Y[i]+int(30*(1-ease(seg(t,t0,t0+0.5))))
        od.text((W/2 if title else 300,yy),txt,font=f,fill=col+(int(255*a),),anchor="mm" if title else "lm"); im.paste(ov,(0,0),ov)
    return im
def scene1(t):
    card.Y=[410,500,640]; im=card(t,[("Data Specialist Training Course",76,(255,255,255),0.2),("From Excel User to Data Analyst",42,(140,214,196),0.8),("Module 1  ·  Row Height & Column Width",32,(200,212,220),1.4)],6.0,True)
    d=ImageDraw.Draw(im); a=ease(seg(t,0.2,1.2)); d.rectangle([W/2-300*a,568,W/2+300*a,572],fill=(140,214,196)); return im
def scene6(t):
    card.Y=[300,470,580,690]
    im=card(t,[("Remember",64,(255,255,255),0.1),("Column Width  —  counts characters  (default 8.43)",40,(255,255,255),0.6),("Row Height  —  measured in points  (default 15)",40,(255,255,255),1.6),("AutoFit  —  double-click the border",40,(140,214,196),3.0)],6.5)
    return im

SCENES=[(scene1,6.0),(scene2,6.5),(scene3,12.0),(scene4,10.0),(scene5,10.5),(scene6,6.5)]
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="stills":
        for i,tt in [(0,3.0),(1,3.5),(2,3.4),(2,5.2),(2,9),(3,4.5),(3,8),(4,2.3),(4,8),(5,5)]:
            SCENES[i][0](tt).save(f"still_{i}_{tt}.jpg",quality=90)
    else:
        i=int(mode); fn,dur=SCENES[i]; n=int(round(dur*FPS))
        p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",f"tmp_s{i}.mp4"],stdin=subprocess.PIPE)
        for k in range(n):
            im=fn(k/FPS)
            if i in (2,3,4) and k<6: im=Image.blend(Image.new("RGB",(W,H),"white"),im,k/6) if i==2 and False else im
            p.stdin.write(im.tobytes())
        p.stdin.close(); sys.exit(p.wait())
