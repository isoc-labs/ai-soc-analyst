"""Reader-first Word report from one bilingual case content file. No investigation or verdict logic."""
import os, tempfile
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.oxml import OxmlElement as E
from docx.oxml.ns import qn
import case_export, flow
NAVY,BLUE,INK,MUTE=RGBColor(0x1B,0x2A,0x41),RGBColor(0x1F,0x5F,0xBF),RGBColor(0x22,0x2B,0x36),RGBColor(0x5B,0x66,0x75)
RED,AMB=RGBColor(0xB3,0x26,0x1E),RGBColor(0x9A,0x62,0x00)
W=17.0
BRAND={}
def brand(dark=None,blue=None):
    """Heading and table colours of a corporate master, used with its logo; without arguments the neutral ones."""
    global NAVY,BLUE; NAVY=RGBColor.from_string(dark or "1B2A41"); BLUE=RGBColor.from_string(blue or "1F5FBF"); BRAND.clear(); blue and BRAND.update(blue=blue)
def verdict_color(v): return {"TP":RED,"INC":AMB}.get(v,MUTE)
def strip_color(c): return {"red":RED,"amber":AMB}.get(c,NAVY)
class Doc:
    def __init__(s,C,lang):
        s.C,s.l,s.fig=C,lang,0; s.d=d=Document()
        for st in ("Normal","Title","Heading 1","Heading 2","Caption","List Bullet"):
            x=d.styles[st]; x.font.name="Malgun Gothic" if lang=="KO" else "Calibri"
            rf=x.element.get_or_add_rPr().get_or_add_rFonts()
            for a in ("w:asciiTheme","w:hAnsiTheme","w:eastAsiaTheme","w:cstheme"):
                if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
            rf.set(qn("w:eastAsia"),"Malgun Gothic"); rf.set(qn("w:hAnsi"),x.font.name)
        def sty(n,sz,col,b,before,after,ls=None):
            x=d.styles[n]; x.font.size=Pt(sz); x.font.color.rgb=col; x.font.bold=b; x.font.italic=False
            x.paragraph_format.space_before=Pt(before); x.paragraph_format.space_after=Pt(after)
            if ls: x.paragraph_format.line_spacing=ls
        sty("Normal",10.5,INK,False,0,6,1.25); sty("Title",20,NAVY,True,2,8,1.15); sty("Heading 1",14,NAVY,True,16,6); sty("Heading 2",11.5,NAVY,True,10,3); sty("Caption",9,MUTE,False,3,10); sty("List Bullet",10.5,INK,False,0,3,1.2)
        for n in ("Heading 1","Heading 2"): d.styles[n].paragraph_format.keep_with_next=True
        ppr=d.styles["Normal"].element.get_or_add_pPr()
        for tag in ("w:autoSpaceDE","w:autoSpaceDN"):
            x=E(tag); x.set(qn("w:val"),"0"); ppr.append(x)
        pb=d.styles["Title"].element.pPr.find(qn("w:pBdr"))
        if pb is not None: d.styles["Title"].element.pPr.remove(pb)
        sec=d.sections[0]; sec.page_width,sec.page_height=Cm(21),Cm(29.7)
        sec.left_margin=sec.right_margin=Cm(2); sec.top_margin=Cm(2); sec.bottom_margin=Cm(1.8)
        d.core_properties.title=C["headline"][lang]; d.core_properties.author="AI-SOC Analyst"; d.core_properties.comments=""
        if C.get("logo"): q=sec.header.paragraphs[0]; q.alignment=WD_ALIGN_PARAGRAPH.RIGHT; q.add_run().add_picture(C["logo"],width=Cm(4.2)); sec.header_distance=Cm(.8)
        p=sec.footer.paragraphs[0]; r=p.add_run(C["footer"][lang]+",  "); r.font.size=Pt(8.5); r.font.color.rgb=MUTE
        for t in ("begin","PAGE","end"):
            r=p.add_run(); r.font.size=Pt(8.5); r.font.color.rgb=MUTE
            if t=="PAGE": x=E("w:instrText"); x.text="PAGE"
            else: x=E("w:fldChar"); x.set(qn("w:fldCharType"),t)
            r._r.append(x)
    def t(s,x): return x if isinstance(x,str) else x[s.l]
    def lab(s,k): return s.C["labels"][k][s.l]
    def h(s,k,lvl=1): return s.d.add_heading(s.lab(k) if k in s.C["labels"] else k,lvl)
    def p(s,x,style=None,bold=False,color=None,size=None,after=None,keep=False):
        q=s.d.add_paragraph(style=style); r=q.add_run(s.t(x)); r.bold=bold or None
        if color is not None: r.font.color.rgb=color
        if size: r.font.size=Pt(size)
        if after is not None: q.paragraph_format.space_after=Pt(after)
        q.paragraph_format.keep_with_next=keep; return s.after_table(q)
    def lead(s,label,x):
        q=s.d.add_paragraph(); r=q.add_run(label+"  "); r.bold=True; r.font.color.rgb=AMB; q.add_run(s.t(x)); return s.after_table(q)
    def shade(s,c,hexv):
        x=E("w:shd"); x.set(qn("w:val"),"clear"); x.set(qn("w:color"),"auto"); x.set(qn("w:fill"),hexv); c._tc.get_or_add_tcPr().append(x)
    def table(s,widths,rows,head=True,size=9.5,colors=None,boldcol=None,fill0=None):
        tb=s.d.add_table(rows=0,cols=len(widths)); tb.alignment=WD_TABLE_ALIGNMENT.CENTER; tb.autofit=False
        pr=tb._tbl.tblPr; b=E("w:tblBorders")
        for side in ("top","bottom","insideH"):
            x=E("w:"+side); x.set(qn("w:val"),"single"); x.set(qn("w:sz"),"4"); x.set(qn("w:color"),"C9D0DA"); b.append(x)
        pr.append(b); m=E("w:tblCellMar")
        for side,v in (("top",60),("left",90),("bottom",60),("right",90)):
            x=E("w:"+side); x.set(qn("w:w"),str(v)); x.set(qn("w:type"),"dxa"); m.append(x)
        pr.append(m); k=W/sum(widths)
        for g_,w_ in zip(tb._tbl.tblGrid.findall(qn('w:gridCol')),widths): g_.set(qn('w:w'),str(int(w_*k*567)))
        for i,row in enumerate(rows):
            cells=tb.add_row().cells; trp=tb.rows[-1]._tr.get_or_add_trPr(); trp.append(E("w:cantSplit"))
            if head and i==0: trp.append(E("w:tblHeader"))
            for j,v in enumerate(row):
                c=cells[j]; c.width=Cm(widths[j]*k); c.vertical_alignment=VA.TOP; q=c.paragraphs[0]; q.paragraph_format.space_after=Pt(0); q.paragraph_format.line_spacing=1.15
                r=q.add_run(s.t(v)); r.font.size=Pt(size)
                if head and i==0: r.bold=True; r.font.color.rgb=RGBColor(255,255,255) if BRAND else NAVY; s.shade(c,BRAND.get("blue","EAF0F8"))
                elif j==boldcol: r.bold=True; r.font.color.rgb=NAVY
                if colors and i and colors(i,j): r.font.color.rgb=colors(i,j); r.bold=True
                if fill0 and j==0 and not (head and i==0): s.shade(c,fill0)
                if i<(len(rows)-1 if len(rows)<=9 else 2): q.paragraph_format.keep_with_next=True
        return tb
    def after_table(s,q,pt=8):
        """Space under a table comes from the next paragraph; an empty spacer breaks heading-with-text pagination in LibreOffice."""
        x=q._p.getprevious()
        if x is not None and x.tag==qn("w:tbl"): q.paragraph_format.space_before=Pt(pt)
        return q
    def strip(s):
        it=s.C["strip"]; tb=s.d.add_table(rows=1,cols=len(it)); tb.alignment=WD_TABLE_ALIGNMENT.CENTER
        for c,(a,b,n,col) in zip(tb.rows[0].cells,it):
            c.width=Cm(W/len(it)); s.shade(c,"F5F7FA")
            q=c.paragraphs[0]; q.paragraph_format.space_after=Pt(1); q.paragraph_format.space_before=Pt(4); r=q.add_run(a[s.l]); r.font.size=Pt(9); r.font.color.rgb=MUTE
            q=c.add_paragraph(); q.paragraph_format.space_after=Pt(1); q.paragraph_format.line_spacing=1.05; r=q.add_run(b[s.l]); r.bold=True; r.font.size=Pt(11.5); r.font.color.rgb=strip_color(col)
            q=c.add_paragraph(); q.paragraph_format.space_after=Pt(5); q.paragraph_format.line_spacing=1.05; r=q.add_run(n[s.l]); r.font.size=Pt(9); r.font.color.rgb=INK
    def figure(s,path,cap,crop=None,width=W):
        s.fig+=1; q=s.after_table(s.d.add_paragraph()); q.alignment=WD_ALIGN_PARAGRAPH.CENTER; q.paragraph_format.keep_with_next=True; q.paragraph_format.space_after=Pt(2)
        pic=q.add_run().add_picture(path); a=pic._inline; bw,bh=pic.width,pic.height
        l,t,r,b=crop or (0,0,0,0); w=Cm(width); h=int(w*(bh*(1-t-b))/(bw*(1-l-r)))
        pic.width,pic.height=w,Emu(h); a.docPr.set("descr",s.t(cap))
        if crop:
            x=E("a:srcRect"); [x.set(k,str(int(v*100000))) for k,v in zip("ltrb",crop)]
            a.graphic.graphicData.pic.blipFill.find(qn("a:blip")).addnext(x)
        s.d.add_paragraph(f"{s.lab('cap')} {s.fig}. {s.t(cap)}",style="Caption")
    def head_(s):
        s.p(s.C["kicker"],bold=True,color=BLUE,size=10,after=0); s.d.add_paragraph(s.C["headline"][s.l],style="Title"); s.p(s.C["scope"],color=MUTE,size=9,after=8); s.strip()
    def flowfig(s):

        with tempfile.TemporaryDirectory() as t:
            f=os.path.join(t,"flow.png"); flow.png(s.C,s.l,f); s.figure(f,s.C["flow_note"])
    def quick(s,n=3):
        s.table([2.6,3.6,10.8],[(s.lab("when"),s.lab("who"),s.lab("what"))]+[(a[0],a[1],a[2]) for a in s.C["actions"][:n]],boldcol=0); s.p(s.C["labels"]["more"],color=MUTE,size=9.5)
    def groups(s):
        G=s.C["groups"]; plat={a[0]:a[4] for a in s.C["alerts"]}
        mix=lambda g:", ".join(f"{s.lab(v)} {k}" for v in ("TP","BP","FP","INC","NONE") for k in [sum(plat[str(n)]==v for n in g["n"])] if k)
        s.table([1.9,3.7,1.9,1.5,2.0,6.7],[tuple(s.lab(k) for k in ("nums","group","plat","ours","conf_","why"))]+[(case_export.span(g["n"]),g["name"],mix(g),s.lab(g["v"]),s.lab(g["conf"]),g["why"]) for g in G],size=9,
            colors=lambda i,j:verdict_color(G[i-1]["v"]) if j==3 else None); s.p(s.C["verdict_note"])
    def alerts(s):
        s.table([1.1,1.8,5.0,1.2,1.6,1.6,5.6],[tuple(s.lab(k) for k in ("num","time","alert","score","plat","ours","why"))]+[(n,t,a,str(sc),s.lab(p),s.lab(o),w) for n,t,a,sc,p,o,w in s.C["alerts"]],size=9,
            colors=lambda i,j:verdict_color(s.C["alerts"][i-1][5]) if j==5 else None)
        if "groups" not in s.C: s.p(s.C["verdict_note"])
        for x in s.C.get("record_notes", []): s.p(x, size=9.5)
        s.p(s.C["labels"]["order"],color=MUTE,size=9.5)
    def finding(s,f):
        s.d.add_heading(f["title"][s.l],2); s.p(f["text"],keep="table" in f)
        if "table" in f: s.table(f.get("tw",[1.3,1.6,7,5]),f["table"],size=9.5)
        if "cap" in f: s.figure(os.path.join(s.C["capture_dir"],f["cap"][0]),f["cap"][2],crop=f["cap"][1],width=12.5)
        s.lead(s.lab("limit"),f["limit"])
    def actiontab(s):
        s.p(s.C["labels"]["actnote"],keep=True)
        s.table([0.9,2.1,2.7,5,3.4,3.6],[("",)+tuple(s.lab(k) for k in ("when","who","what","done","esc"))]+[(str(i),)+a for i,a in enumerate(s.C["actions"],1)],size=9,boldcol=1)
    def bullets(s,xs):
        for x in xs: s.p(x,style="List Bullet")
def build(C,aud,lang,out):
    s=Doc(C,lang); s.head_()
    if aud=="A":
        s.p(C["exec_summary"]); s.h("risk"); s.bullets(C["risk"]); s.h("dec")
        s.table([5.2,11.8],C["decisions"],head=False,boldcol=0,size=10)
        s.h("unknown"); s.bullets(C["unknown"]); s.lead(s.lab("next"),C["next_update"]).paragraph_format.space_before=Pt(8); C.get("reviewed") or s.p(s.C["labels"]["unreviewed"],color=MUTE,size=9.5)
    else:
        s.p(C["summary"])
        s.table([3.2,13.8],C["qa"],head=False,boldcol=0,size=10)
        s.h("first"); s.quick(3); s.lead(s.lab("next"),C["next_update"])
        s.h("flow"); s.flowfig()
        s.h("confirmed"); s.bullets(C["confirmed"]); s.h("unknown"); s.bullets(C["unknown"])
        s.h("evid")
        for f in C["findings"]: s.finding(f)
        s.h("actions"); s.actiontab()
        s.h("alerts")
        if "groups" in C: s.groups()
        else: s.alerts()
        if aud=="B" and "groups" in C: s.p(C["labels"]["wordlist"],color=MUTE,size=9.5)
        if aud=="C":
            if "groups" in C: s.h("byalert"); s.alerts()
            if "attack" in C: s.h("attack"); s.table([4.6,2.4,10],[(s.lab("tid"),s.lab("nums"),s.lab("state"))]+C["attack"],size=9.5,boldcol=0)
            s.h("hyp"); s.table([3.6,5.2,4.8,2.4],[tuple(s.lab(k) for k in ("h","pro","con","res"))]+C["hypotheses"],boldcol=0)
            s.h("conf"); s.table([2.4,8.6,6],[tuple(s.lab(k) for k in ("item","obs","treat"))]+C["conflicts"],boldcol=0)
            s.h("ledger"); s.table([1.2,11,4],[(s.lab("num"),s.lab("fields"),s.lab("otime"))]+C["ledger"],size=9)
            if C["cap_context"]: s.h("context")
            for f,cr,cp in C["cap_context"]: s.figure(os.path.join(C["capture_dir"],f),cp,crop=cr,width=15)
        if aud=="C" and "searched" in C: s.h("searched"); s.table([6.5,10.5],[(s.lab("src"),s.lab("found"))]+C["searched"],size=9.5,boldcol=0)
        s.h("scope"); s.table([9,8],[(s.lab("cov"),"")]+C["coverage"])
        if aud=="B": s.p({k:C["conflicts"][0][1][k]+" "+C["conflicts"][0][2][k] for k in ("KO","EN")})
    s.d.save(out)
