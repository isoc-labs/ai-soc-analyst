"""Analyst flow diagram -> PNG for Word. PPT uses native shapes from the same node spec."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib import font_manager
KOREAN=("Noto Sans CJK KR","Noto Sans CJK JP","NanumGothic","Malgun Gothic")
def use_font(lang):
    """Stop instead of drawing empty boxes when no Korean font is installed."""
    have={f.name for f in font_manager.fontManager.ttflist}; hit=[n for n in KOREAN if n in have]
    if lang=="KO" and not hit: raise RuntimeError("No Korean font found; install one of: "+", ".join(KOREAN))
    plt.rcParams["font.family"]=hit[:1]+["DejaVu Sans"]
COL={"red":("#FBECEA","#B3261E"),"amber":("#FDF3E1","#9A6200"),"grey":("#F1F3F6","#5B6675")}
def anchors(a,b):
    """edge endpoints between box a and b (x,y,w,h), top-left coords"""
    ax,ay,aw,ah=a; bx,by,bw,bh=b
    if bx>=ax+aw:
        return (ax+aw,ay+ah/2),(bx,by+bh/2)
    if bx+bw<=ax: return (ax,ay+ah/2),(bx+bw,by+bh/2)
    if by>=ay+ah: return (ax+aw/2,ay+ah),(bx+bw/2,by)
    return (ax+aw/2,ay),(bx+bw/2,by+bh)
def fit(ax,x,y,s,width,size,**kw):
    """Draw centred text that stays inside its box: two lines first, then a smaller size."""
    t=ax.text(x,y,s,ha="center",va="center",fontsize=size,linespacing=1.15,**kw); wide=lambda: t.get_window_extent().transformed(ax.transData.inverted()).width>width-2
    if wide() and " " in s:
        w=s.split(" "); k=min(range(1,len(w)),key=lambda i:abs(len(" ".join(w[:i]))-len(" ".join(w[i:])))); t.set_text(" ".join(w[:k])+"\n"+" ".join(w[k:]))
    while wide() and t.get_fontsize()>6.5: t.set_fontsize(t.get_fontsize()-.4)
    if wide(): raise ValueError("Diagram text does not fit its box: "+s)
def label(ax,p,q,s):
    """The alert numbers on an arrow stay inside the space between its boxes: a smaller size first, then stop."""
    room=abs(q[0]-p[0])+.6 if abs(q[0]-p[0])>=abs(q[1]-p[1]) else 34
    t=ax.text((p[0]+q[0])/2,(p[1]+q[1])/2,s,fontsize=9.5,weight="bold",ha="center",va="center",color="#1B2A41",bbox=dict(boxstyle="round,pad=0.28",fc="white",ec="#C3CAD4",lw=.8))
    wide=lambda: t.get_window_extent().transformed(ax.transData.inverted()).width+t.get_fontsize()*.09>room
    while wide() and t.get_fontsize()>7: t.set_fontsize(t.get_fontsize()-.5)
    if wide(): raise ValueError(f"Arrow label does not fit between its boxes: {s!r}. Shorten it, or move the boxes apart")
def png(C,lang,path):
    use_font(lang)
    fig,ax=plt.subplots(figsize=(7.6,3.5),dpi=220); ax.set_xlim(0,100); ax.set_ylim(43,0); ax.axis("off"); fig.subplots_adjust(0,0,1,1)
    pos={n[0]:n[1:5] for n in C["nodes"]}
    for a,b,lab,ok in C["edges"]:
        p,q=anchors(pos[a],pos[b])
        ax.annotate("",xy=q,xytext=p,arrowprops=dict(arrowstyle="-|>",lw=1.7,color="#1B2A41" if ok else "#7A8594",ls="-" if ok else (0,(4,3)),shrinkA=0,shrinkB=0,mutation_scale=13))
        label(ax,p,q,lab if isinstance(lab,str) else lab[lang])
    for k,x,y,w,h,t,s,c in C["nodes"]:
        f,e=COL[c]
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=0.8",fc=f,ec=e,lw=1.3))
        t,s=(v if isinstance(v,str) else v[lang] for v in (t,s)); fit(ax,x+w/2,y+h*.33,t,w,9.2,weight="bold",color="#1B2A41"); fit(ax,x+w/2,y+h*.70,s,w,8,color="#3A4656")
    fig.savefig(path); plt.close(fig)
