"""Reader-first PowerPoint report from the same content file. Diagram, tables and text stay editable."""
import copy, os, re
from pptx import Presentation
from pptx.util import Inches as I, Pt, Emu
from pptx.dml.color import RGBColor as R
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement as X
import case_export, flow, labels
NAVY,BLUE,INK,MUTE,RED,AMB,LINE=[R.from_string(x) for x in ("1B2A41","1F5FBF","222B36","5B6675","B3261E","9A6200","C9D0DA")]
WIDTH=1.0  # letter width against Calibri; Roboto, the font of the Stellar Cyber master, runs wider
def verdict_color(v): return {"TP":RED,"INC":AMB}.get(v,MUTE)
def em(t): return WIDTH*sum(1.0 if ord(c)>0x1100 else .27 if c in " .,:;'|il" else .6 if c.isupper() else .56 if c.isdigit() else .49 for c in t)
def label_width(t,size): return em(t)*1.06*size/72+.1  # bold text and the space inside the frame
def lines(t,size,width):
    """Lines the text needs in a box `width` inches wide (estimate; the audit uses the same one)."""
    n=lambda e: max(1,-(-e*size/72//max(width,.1)))
    return sum(n(em(x)) if n(em(x))<3 else n(em(x)*1.05) for x in str(t).split("\n"))  # long cells lose part of a word at each line end
def height(paras,width,gap=4): return sum(lines(t,z,width)*z*1.35/72+gap/72 for t,z in paras)
def row_height(r,widths,size,least): return max(least,max(lines(v,size,w-.16) for v,w in zip(r,widths))*size*(1.36 if any(ord(c)>0x1100 for v in r for c in str(v)) else 1.2*WIDTH)/72+.09)  # Korean type is taller
def table_height(rows,widths,size,rowh,head=True): return sum(row_height(r,widths,size,rowh if i or not head else .36) for i,r in enumerate(rows))
def strip_color(c): return {"red":RED,"amber":AMB}.get(c,NAVY)
def theme(prs):
    """Dark text, accent blue and heading font of a corporate master; None where the theme gives no usable value."""
    part=next((r.target_part for r in prs.slide_masters[0].part.rels.values() if r.reltype.endswith("/theme")),None); x=part.blob.decode("utf-8","ignore") if part else ""
    get=lambda k:(re.search(rf"<a:{k}>.*?(?:lastClr|val)=\"([0-9A-Fa-f]{{6}})\"",x,re.S) or [0,None])[1]; rgb=lambda h:tuple(int(h[i:i+2],16) for i in (0,2,4))
    dark=next((h for h in (get("dk1"),get("dk2")) if h and sum(rgb(h))<260 and h!="000000"),None); blue=next((h for h in (get("dk2"),get("accent1")) if h and max(rgb(h))-min(rgb(h))>90 and sum(rgb(h))<480),None); return dark,blue
def slide_number(layout): return next((p for p in layout.placeholders if p.placeholder_format.type==PP_PLACEHOLDER.SLIDE_NUMBER),None)
class Deck:
    def __init__(s,C,lang,template=None):
        s.C,s.l=C,lang; s.p=Presentation(template) if template else Presentation()
        if not template: s.p.slide_width,s.p.slide_height=I(13.333),I(7.5)
        elif abs(s.p.slide_width/I(13.333)-1)>.01 or abs(s.p.slide_height/I(7.5)-1)>.01: raise ValueError("The template must be 13.333 x 7.5 inches")
        ids=s.p.slides._sldIdLst
        for x in list(ids): s.p.part.drop_rel(x.rId); ids.remove(x)  # sample slides never reach a report
        lay={x.name:x for x in s.p.slide_layouts}; name=next((n for n in ("Title Only","SC Title Only","SC Blank","Blank") if n in lay),None)
        if name is None: raise ValueError("No usable layout in the template: "+", ".join(lay))
        s.lay=lay[name]; s.f="Malgun Gothic" if lang=="KO" else "Calibri"; s.brand=name.startswith("SC ") and any(q.placeholder_format.type not in (PP_PLACEHOLDER.SLIDE_NUMBER,PP_PLACEHOLDER.FOOTER,PP_PLACEHOLDER.DATE) for q in lay[name].placeholders); s.cover=lay.get("4_Title Dark") if s.brand else None; s.navy,s.blue=NAVY,BLUE
        if template:
            d,b=theme(s.p); s.navy=R.from_string(d) if d else NAVY; s.blue=R.from_string(b) if b else BLUE
        if s.brand and lang=="EN": s.f="Roboto"
        global WIDTH; WIDTH=1.06 if s.f=="Roboto" else 1.0
        if s.cover: s.front()
    def front(s):
        """The master's own dark title slide: what this is, for which case or period, from which data."""
        sl=s.p.slides.add_slide(s.cover); ph=sorted((x for x in sl.placeholders),key=lambda x:x.top); k=[x for x in re.split(r"\s*[\u00b7,]\s+",s.t(s.C["kicker"]),maxsplit=1) if x]
        for box,x,z,b in zip(ph,(k[0],", ".join(k[1:]+[s.t(s.C["footer"]).split(",")[0]])+("" if "period" in s.C else "\n"+"".join(s.t(s.C["scope"]).split(", ")[1:2]))),(36,20),(True,False)):
            for i,v in enumerate(y for y in x.split("\n") if y):
                box.text_frame.word_wrap=True; p=box.text_frame.add_paragraph() if i else box.text_frame.paragraphs[0]; q=p._p.get_or_add_pPr(); q.set("marL","0"); q.set("indent","0"); p.line_spacing=1.15; s.run(p,v,z,R(255,255,255),b)
    def x(s,v): return .88+(v-.6)*.977 if s.brand else v  # the master's text starts at its title, 0.88 in from the left
    def w(s,v): return v*.977 if s.brand else v
    def t(s,x): return x if isinstance(x,str) else x[s.l]
    def lab(s,k): return s.C["labels"][k][s.l]
    def run(s,p,x,sz,col=INK,b=False):
        r=p.add_run(); r.text=s.t(x); r.font.size=Pt(sz); r.font.bold=b; r.font.color.rgb=s.navy if col is NAVY else s.blue if col is BLUE else col; r.font.name=s.f
        e=X("a:ea"); e.set("typeface","Malgun Gothic"); r._r.get_or_add_rPr().append(e); return r
    def slide(s,title):
        sl=s.p.slides.add_slide(s.lay); t=sl.shapes.title
        if s.brand:
            t=next(iter(sl.placeholders)); t.name="Title"; tf=t.text_frame; tf.word_wrap=True; tf.vertical_anchor=MSO_ANCHOR.MIDDLE; tf.margin_top=tf.margin_bottom=0; t.left,t.top,t.width,t.height=I(.88),I(.3),I(11.92),I(1.02); p=tf.paragraphs[0]; q=p._p.get_or_add_pPr(); q.set("marL","0"); q.set("indent","0"); p.line_spacing=1.0; p.space_before=p.space_after=Pt(0); s.run(p,title,24 if len(s.t(title))<(44 if s.l=="KO" else 80) else 21,NAVY,True)
            s.text(sl,4.6,7.05,8.05,.3,[(s.C["footer"],9.5,MUTE,False)],align=PP_ALIGN.RIGHT); n=slide_number(s.lay)
            if n is not None: sl.shapes._spTree.append(copy.deepcopy(n._element))
            return sl
        if t is None: t=sl.shapes.add_textbox(I(.6),I(.42),I(12.13),I(.95)); t.name="Title"
        t.left,t.top,t.width,t.height=I(.6),I(.42),I(12.13),I(.95)
        tf=t.text_frame; tf.word_wrap=True; tf.vertical_anchor=MSO_ANCHOR.MIDDLE; tf.margin_left=0; p=tf.paragraphs[0]; p.alignment=PP_ALIGN.LEFT; s.run(p,title,26 if len(s.t(title))<48 else 23,NAVY,True)
        s.text(sl,.6,7.02,11,.3,[(s.C["footer"][s.l],10,MUTE,False)]); s.text(sl,12.0,7.02,.73,.3,[(str(len(s.p.slides)),10,MUTE,False)],align=PP_ALIGN.RIGHT); return sl
    def text(s,sl,x,y,w,h,paras,align=None,gap=4,fill=None,m=0,anchor=None):
        b=sl.shapes.add_textbox(I(s.x(x)),I(y),I(s.w(w)),I(h)); tf=b.text_frame; tf.word_wrap=True
        tf.margin_left=tf.margin_right=I(m); tf.margin_top=tf.margin_bottom=I(m*.6)
        if anchor: tf.vertical_anchor=anchor
        if fill:
            b.fill.solid(); b.fill.fore_color.rgb=R(255,255,255) if s.brand else R.from_string(fill)
            tf.auto_size=MSO_AUTO_SIZE.NONE
            if s.brand: b.line.color.rgb=R.from_string("AFC4F3"); b.line.width=Pt(1)
        for i,a in enumerate(paras):
            p=tf.paragraphs[0] if i==0 else tf.add_paragraph(); p.space_after=Pt(gap); p.line_spacing=1.12
            if align: p.alignment=align
            if isinstance(a,list):
                for q in a: s.run(p,*q)
            else: s.run(p,*a)
        return b
    def bul(s,xs,sz=15): return [[("•  ",sz,BLUE,True),(x,sz)] for x in xs]
    def table(s,sl,x,y,widths,rows,sz=12,rowh=.4,color=None,boldcol=None,head=True):
        x=s.x(x); widths=[s.w(v) for v in widths]; g=sl.shapes.add_table(len(rows),len(widths),I(x),I(y),I(sum(widths)),I(rowh*len(rows))); tb=g.table
        tp=tb._tbl.tblPr; tp.set("firstRow","0"); tp.set("bandRow","0"); st=tp.find(qn("a:tableStyleId")); st.text="{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
        for j,w in enumerate(widths): tb.columns[j].width=I(w)
        for i,row in enumerate(rows):
            tb.rows[i].height=I(row_height([s.t(v) for v in row],widths,sz,rowh if i or not head else .36))
            for j,v in enumerate(row):
                c=tb.cell(i,j); c.margin_left=c.margin_right=I(.08); c.margin_top=c.margin_bottom=I(.045); c.vertical_anchor=MSO_ANCHOR.MIDDLE if len(rows)>8 else MSO_ANCHOR.TOP
                hd=head and i==0; col=R(255,255,255) if hd and s.brand else NAVY if hd or j==boldcol else INK
                if color and i and color(i,j) is not None: col=color(i,j)
                if s.f=="Roboto": c.text_frame.paragraphs[0].line_spacing=1.08
                s.run(c.text_frame.paragraphs[0],v,sz,col,hd or j==boldcol or (color and i>0 and color(i,j) is not None))
                if s.brand: c.fill.solid(); c.fill.fore_color.rgb=s.blue if hd else R.from_string("ECF2FF") if j==0 and boldcol==0 else R(255,255,255)
                elif hd: c.fill.solid(); c.fill.fore_color.rgb=R.from_string("EAF0F8")
                pr=c._tc.get_or_add_tcPr(); ln=X("a:lnB"); ln.set("w","6350"); sf=X("a:solidFill"); cl=X("a:srgbClr"); cl.set("val","C9D0DA"); sf.append(cl); ln.append(sf); pr.insert(0,ln)
        return g
    def strip(s,sl,y):
        it=s.C["strip"]; w=12.13/len(it)
        for i,(a,b,n,c) in enumerate(it): s.text(sl,.6+i*w,y,w-.12,1.12,[(a,12,MUTE),(b,15.5 if s.f=="Roboto" else 17,strip_color(c),True),(n,12,INK)],gap=1,fill="F5F7FA",m=.13)
    def pic(s,sl,f,crop,x,y,w,cap):
        p=sl.shapes.add_picture(os.path.join(s.C["capture_dir"],f),I(x),I(y)); bw,bh=p.width,p.height; l,t,r,b=crop
        p.crop_left,p.crop_top,p.crop_right,p.crop_bottom=crop; ar=(bh*(1-t-b))/(bw*(1-l-r)); w=min(w,4.75/ar); x=12.73-w; p.left=I(s.x(x)); p.width=I(s.w(w)); p.height=int(I(s.w(w))*ar); p._element.nvPicPr.cNvPr.set("descr",s.t(cap))
        s.text(sl,x,y+p.height/914400+.05,w,.5,[(cap,11,MUTE)])
    def flow(s,sl,x0,y0,w):
        x0,w=s.x(x0),s.w(w); u=w/100; pos={n[0]:n[1:5] for n in s.C["nodes"]}
        for a,b,lab,ok in s.C["edges"]:
            p,q=flow.anchors(pos[a],pos[b]); c=sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,I(x0+p[0]*u),I(y0+p[1]*u),I(x0+q[0]*u),I(y0+q[1]*u))
            c.line.width=Pt(2); c.line.color.rgb=s.navy if ok else R.from_string("7A8594"); ln=c.line._get_or_add_ln()
            if not ok: d=X("a:prstDash"); d.set("val","dash"); ln.append(d)
            e=X("a:tailEnd"); e.set("type","triangle"); ln.append(e)
            mx,my=x0+(p[0]+q[0])/2*u,y0+(p[1]+q[1])/2*u; lab=s.t(lab); room=abs(q[0]-p[0])*u+.04 if abs(q[0]-p[0])>=abs(q[1]-p[1]) else 3.2
            size=next((v for v in (12,11,10,9) if label_width(lab,v)<=room),None)
            if size is None: raise ValueError(f"Arrow label does not fit between its boxes: {lab!r}. Shorten it, or move the boxes apart")
            bw=max(.34,label_width(lab,size))
            z=sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,I(mx-bw/2),I(my-.16),I(bw),I(.32)); z.fill.solid(); z.fill.fore_color.rgb=R(255,255,255); z.line.color.rgb=LINE; z.shadow.inherit=False
            tf=z.text_frame; tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0; tf.word_wrap=False; tf.paragraphs[0].alignment=PP_ALIGN.CENTER; s.run(tf.paragraphs[0],lab,size,NAVY,True)
        for k,x,y,ww,h,t,sb,c in s.C["nodes"]:
            f,e=flow.COL[c]; z=sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,I(x0+x*u),I(y0+y*u),I(ww*u),I(h*u)); z.adjustments[0]=.08; z.fill.solid(); z.fill.fore_color.rgb=R.from_string(f[1:]); z.line.color.rgb=R.from_string(e[1:]); z.line.width=Pt(1.4); z.shadow.inherit=False
            tf=z.text_frame; tf.word_wrap=True; tf.margin_left=tf.margin_right=I(.05); tf.vertical_anchor=MSO_ANCHOR.MIDDLE; p=tf.paragraphs[0]; p.alignment=PP_ALIGN.CENTER; s.run(p,t,14,NAVY,True); p=tf.add_paragraph(); p.alignment=PP_ALIGN.CENTER; s.run(p,sb,12,INK)
    # slides
    def s_open(s,summary="summary"):
        sl=s.slide(s.C["headline"]); s.brand or s.text(sl,.6,.2,9,.3,[(s.C["kicker"],12,BLUE,True)]); s.strip(sl,1.5)
        s.text(sl,.6,2.9,12.13,1.7,[(s.C[summary],15 if s.f=="Roboto" else 16)]); return sl
    def s_flow(s):
        sl=s.slide(s.C["flow_title"]); s.flow(sl,.6,1.65,12.13); s.text(sl,.6,6.4,12.13,.55,[(s.C["flow_note"],12,MUTE)])
    def s_actions(s,A,full=True,title="act_title"):
        sl=s.slide(s.C[title]); hd=("",)+tuple(s.lab(k) for k in ("when","who","what","done","esc"))
        rows=[hd]+[(str(i),)+tuple(a[:5]) for i,a in A]
        s.table(sl,.6,1.5,[.35,1.15,1.6,3.85,2.6,2.58],rows,sz=12,rowh=1.35 if len(A)<4 else 1.1,boldcol=1); s.text(sl,.6,6.62,12.13,.35,[(s.C["labels"]["actnote"],12,MUTE)]); return sl
    def s_find(s,f):
        sl=s.slide(f["title"]); body=[(f["text"],15),[(s.lab("limit")+"  ",14,AMB,True),(f["limit"],14)]]
        if "cap" in f: s.text(sl,.6,1.6,5.75,4.9,[(f["text"],16),body[1]],gap=12); s.pic(sl,f["cap"][0],f["cap"][1],6.6,1.6,6.13,f["cap"][2])
        elif "table" in f: s.text(sl,.6,1.6,12.13,2.1,body,gap=10); tw=labels.finding_table_widths(f,[1.3,1.5,5.4,3.93]); s.table(sl,.6,3.6,[v*12.13/sum(tw) for v in tw],f["table"],sz=14,rowh=.5)
        else: s.text(sl,.6,1.7,12.13,3.4,[(f["text"],20),[(s.lab("limit")+"  ",17,AMB,True),(f["limit"],17)]],gap=16)
        return sl
    def s_alerts(s,sz=11.5):
        w=[.5,.95,2.95,.65,1.0,.9,5.18]; cells=lambda a:[s.t(v) for v in (a[0],a[1],a[2],str(a[3]),s.lab(a[4]),s.lab(a[5]),a[6])]
        most=next((k for k in (9,7,5) if all(table_height([["-"]*7]+[cells(a) for a in A],[s.w(v) for v in w],sz,.445)<4.9 for _,A in s.pages(s.C["alert_title"],s.C["alerts"],k))),4)
        for t,A in s.pages(s.C["alert_title"],s.C["alerts"],most):
            rows=[tuple(s.lab(k) for k in ("num","time","alert","score","plat","ours","why"))]+[(n,t_,a,str(sc),s.lab(p),s.lab(o),w) for n,t_,a,sc,p,o,w in A]
            sl=s.slide(t); s.text(sl,.6,6.5,12.13,.45,[(s.C["verdict_note"],11,MUTE)]); s.table(sl,.6,1.4,w,rows,sz=sz,rowh=max(.445,min(.56,4.9/(len(A)+1))),color=lambda i,j,A=A:verdict_color(A[i-1][5]) if j==5 else None)
    def s_groups(s):
        G=s.C["groups"]; plat={a[0]:a[4] for a in s.C["alerts"]}; mix=lambda g:", ".join(f"{s.lab(v)} {k}" for v in ("TP","BP","FP","INC","NONE") for k in [sum(plat[str(n)]==v for n in g["n"])] if k)
        for t,A in s.pages(s.C["alert_title"],G,6):
            rows=[tuple(s.lab(k) for k in ("nums","group","plat","ours","conf_","why"))]+[(case_export.span(g["n"]),g["name"],mix(g),s.lab(g["v"]),s.lab(g["conf"]),g["why"]) for g in A]; w=[1.5,2.7,1.35,.85,1.15,4.58]
            h=next((h for h in ((.9,.74,.6,.5) if len(A)<5 else (.74,.6,.5)) if table_height([[s.t(v) for v in r] for r in rows],w,12,h)<4.8),.4)
            sl=s.slide(t); s.table(sl,.6,1.45,w,rows,sz=12,rowh=h,color=lambda i,j,A=A:verdict_color(A[i-1]["v"]) if j==3 else None)
            s.text(sl,.6,6.32,12.13,.65,[(s.C["verdict_note"],12,INK),(s.C["labels"]["wordlist"],11,MUTE)],gap=2)
    def pages(s,title,items,most=11):
        """Split a long list evenly over slides so no table runs off the page."""
        k=-(-len(items)//most) or 1; per=-(-len(items)//k)
        return [({l:v+(f" ({n+1}/{k})" if k>1 else "") for l,v in title.items()},items[n*per:(n+1)*per]) for n in range(k)]
def build(C,aud,lang,out,template=None):
    s=Deck(C,lang,template); acts=list(enumerate(C["actions"],1))
    if aud=="A":
        sl=s.s_open("exec_summary"); s.text(sl,.6,4.55,12.13,.35,[(s.lab("risk"),16,NAVY,True)]); s.text(sl,.6,4.95,12.13,1.9,s.bul(C["risk"],15),gap=6)
        sl=s.slide(C["dec_title"]); s.table(sl,.6,1.6,[4.3,7.83],C["decisions"],sz=16,rowh=1.15,head=False,boldcol=0)
        s.text(sl,.6,5.35,12.13,1.4,[(s.lab("next"),16,NAVY,True),(C["next_update"],15)]+([] if C.get("reviewed") else [(s.C["labels"]["unreviewed"],12,MUTE)]))
        sl=s.slide(C["unk_title"]); s.text(sl,.6,1.6,5.8,4.8,[(s.lab("confirmed"),16,NAVY,True)]+s.bul(C["confirmed"],14),gap=9); s.text(sl,6.93,1.6,5.8,4.8,[(s.lab("unknown"),16,AMB,True)]+s.bul(C["unknown"],14),gap=9)
    else:
        sl=s.s_open(); s.table(sl,.6,4.4,[2.6,9.53],C["qa"],sz=13,rowh=.58,head=False,boldcol=0)
        few=len(acts)<=4; s.s_flow(); s.s_actions(acts if few else acts[:3])
        if acts[3:] and not few: s.s_actions(acts[3:],title="act_title2")
        for f in C["findings"]: s.s_find(f)
        s.s_groups() if "groups" in C else s.s_alerts()
        if aud=="C":
            if "attack" in C:
                for t,A in s.pages(C["labels"]["attack"],C["attack"],7): s.table(s.slide(t),.6,1.5,[3.6,1.7,6.83],[(s.lab("tid"),s.lab("nums"),s.lab("state"))]+A,sz=13,rowh=.62,boldcol=0)
            sl=s.slide(C["hyp_title"]); s.table(sl,.6,1.5,[2.7,4.2,3.7,1.53],[tuple(s.lab(k) for k in ("h","pro","con","res"))]+C["hypotheses"],sz=14,rowh=1.05,boldcol=0)
            sl=s.slide(C["conf_title"]); s.table(sl,.6,1.5,[1.7,6.2,4.23],[tuple(s.lab(k) for k in ("item","obs","treat"))]+C["conflicts"],sz=13,rowh=.9,boldcol=0)
            for t,led in [] if "groups" in C else s.pages(C["led_title"],C["ledger"]): s.table(s.slide(t),.6,1.45,[.8,8.4,2.93],[(s.lab("num"),s.lab("fields"),s.lab("otime"))]+led,sz=13,rowh=.43)
        rh=.55 if len(C["coverage"])<7 else .45; sl=s.slide(C["scope_title"]); s.table(sl,.6,1.5,[6.5,5.63],C["coverage"],sz=15 if rh>.5 else 13,rowh=rh,head=False,boldcol=0); s.text(sl,.6,max(4.1,1.75+rh*len(C["coverage"])),12.13,2.3,[(s.lab("conf"),16,NAVY,True),(C["conflicts"][0][1],14),(C["conflicts"][0][2],14),(s.lab("next"),16,NAVY,True),(C["next_update"],14)],gap=7)
    labels.properties(s.p,C["headline"][lang]); s.p.save(out)
