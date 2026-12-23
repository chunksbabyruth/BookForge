"""drags with the X server's own pointer (XTEST), so whatever is really on top gets the mouse"""
import os,sys,time,tempfile,subprocess; os.environ["BOOKFORGE_NO_OPEN"]="1"
H_=os.path.dirname(os.path.abspath(__file__)); A=os.path.dirname(H_); sys.path[:0]=[A]; T=tempfile.mkdtemp(); os.environ.update(HOME=T,APPDATA=T,BOOKFORGE_NO_UPDATE_CHECK="1")
from tkinter import messagebox
import BookForge as BF; from bf_core import Block
import ctypes; U=ctypes.windll.user32
from PIL import ImageGrab
for k in ("showinfo","showwarning","showerror"): setattr(messagebox,k,lambda *a,**k:print("MSG",a))
messagebox.askyesno=lambda *a,**k:True
import bf_ui_exp as X
app=BF.App(); app.geometry("1900x980+0+0"); errs=[]
app.report_callback_exception=lambda *a: (errs.append(a[1]), __import__("traceback").print_exception(*a))
def pump(s=.4,cond=None,limit=60):
    e=time.time()+(s if cond is None else limit)
    while time.time()<e:
        app.update()
        if cond and cond(): return
        time.sleep(.01)
def mouse(x,y): U.SetCursorPos(int(x),int(y)); pump(.03)
def press(): U.mouse_event(2,0,0,0,0); pump(.05)
def release(): U.mouse_event(4,0,0,0,0); pump(.05)
def drag(x0,y0,x1,y1,shotname=None):
    mouse(x0,y0); w=app.winfo_containing(int(x0),int(y0)); press()
    for i in range(1,21): mouse(x0+(x1-x0)*i/20,y0+(y1-y0)*i/20)
    if shotname: shot(shotname)
    release(); pump(.3); return w
def shot(n): ImageGrab.grab().save(os.path.join(H_,n+".png"))
pump(1); app.var("source_mode").set("file"); app.var("source_path").set(os.path.join(H_,"clock.txt")); app.scan(force=True); pump(cond=lambda: app.book and not app.busy)
app.var("title").set("The Lighthouse Clockmaker"); app.var("page_size").set("Trade Paperback (6 x 9 in)")
import bf_pictures as BP, dataclasses
from bf_core import PAGE_SIZES
app.var("page_size").set(next(k for k in PAGE_SIZES if "8.5 x 11" in k)); app.var("margin_inner").set("3.4"); app.var("margin_outer").set("1.86"); app.var("chapter_start").set(sys.argv[1])
b=Block("image",image=open(os.path.join(H_,"tower.png"),"rb").read(),image_name="lighthouse.png")
app.book.chapters[0].blocks.insert(3,b); X.set_layout(app,"experimental"); pump(1); K=[k for k,_l,_c in BF.th.TABS]
app.shelf.select(K.index("edit")); pump(1); app.editor.select(1); pump(.3); app.editor.select(0); app.lift(); app.focus_force(); pump(3)
V=app.exp_editor; lp=V.lp; ed=app.editor
def ready(): pump(.7); pump(cond=lambda: lp.pages is not None and lp.job is None and not lp.live.busy,limit=20); pump(.2)
def order(): app._commit_editor(); return ["PIC" if c.kind=="image" else c.text[:14] for c in app.book.chapters[0].blocks]
def pic(): return next((q for q in lp.pages.places if q[5]=="pic"),None)
def look(): return next((c.img_place,c.align,dict(c.look or {})) for c in app.book.chapters[0].blocks if c.kind=="image")
want=sys.argv[2:] or [c for c,_n in BP.TYPES]
import bf_ui_pictures as UP
sx=lambda v:v-lp.cv.canvasx(0)+lp.cv.winfo_rootx()
sy=lambda v:v-lp.cv.canvasy(0)+lp.cv.winfo_rooty()
def seen(y): return lp.cv.winfo_rooty()+40<y<lp.cv.winfo_rooty()+lp.cv.winfo_height()-40
for code,name in BP.TYPES:
    if code not in want: continue
    ready(); key=ed._pics()[0][1]
    ed.change_picture(key,UP.with_type(dataclasses.replace(ed.images[key],align="",look=None),code)); ready(); order()
    q=pic()
    if q is None: print("DEAD",name); continue
    for n,fx in enumerate((.12,.5,.9)):
        ready(); q=pic(); H=lp.cv.winfo_height(); y=lp.pages.size[1]-q[2]-q[4]
        lp.show_page(q[0],max(0,y)); pump(.5); q=pic(); x1,y1,x2,y2=lp.box(q); vis=[v for v in range(int(sy(y1))+6,int(sy(y2))-5) if seen(v)]
        if not vis: print("  not in view",name); continue
        gx=sx((x1+x2)/2) if code!="frame" else sx(x1+22); gy=vis[len(vis)//2]
        i=q[6]; rows=[r for r in lp.pages.places if r[5]=="text" and r[6] is not None and r[6] not in (i-1,i,i+1) and seen(sy(lp.box(r)[3]))]
        if not rows:                                         # none in view: turn the pages until there are (as with the wheel, before)
            print("  no other words in view",name,"page",q[0]); r=None; ty=sy(y1)+(-1)*150; ty=max(lp.cv.winfo_rooty()+45,ty)
        else: r=rows[n%len(rows)]; ty=sy(lp.box(r)[3])
        s_=lp.pages.job["s"]; a,b_=float(s_["margin_inner"])*72,float(s_["margin_outer"])*72; pg=r[0] if r else q[0]
        cl,cr=(a,lp.pages.size[0]-b_) if pg%2 else (b_,lp.pages.size[0]-a); tx=sx(lp.rects[pg][0]+(cl+(cr-cl)*fx)*lp.scale)
        o=order(); l=look(); mouse(gx,gy); pump(.15); press()
        for i_ in range(1,16): mouse(gx+(tx-gx)*i_/15,gy+(ty-gy)*i_/15)
        pump(.15); shot(f"d_{code or 'text'}{n}"); release(); pump(.25); said=lp.say.cget("text"); ready(); q2=pic(); l2=look()
        print(f"{name:28s} {o.index('PIC')}->{order().index('PIC')} aim after {r[6] if r else None} page {pg} x{fx}: page {q[0]}->{q2 and q2[0]} at {round(q[1]),round(q[2])}->{q2 and (round(q2[1]),round(q2[2]))} {'' if l==l2 else l2} | {said}")
        if look()[0]!=code: k_=ed._pics()[0][1]; ed.change_picture(k_,UP.with_type(ed.images[k_],code))
print("errs",errs); os._exit(0)
