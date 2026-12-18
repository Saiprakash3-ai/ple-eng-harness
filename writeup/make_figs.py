import json,sys,os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
A=sys.argv[1]; O=sys.argv[2]
m=json.load(open(f"{A}/manifest.json"))
rows=[]
for t,v in m["tasks"].items():
    d=json.load(open(f"{A}/{t}/trajectory.json")); fm=d.get("final_metrics") or {}
    rev=sum(1 for s in d["steps"] if s.get("source")=="user" and "checking engineer" in (s.get("message") or ""))
    rows.append(dict(task=t,ended=v["ended"],reward=v["reward"],tin=fm.get("total_prompt_tokens") or 0,
        tout=fm.get("total_completion_tokens") or 0,cached=fm.get("total_cached_tokens") or 0,steps=len(d["steps"]),reviews=rev))
json.dump(rows,open(f"{O}/results.json","w"),indent=1)
INK="#1f2328";MUTED="#6e7781";BLUE="#2f6fdd";ORANGE="#e0832f";GREEN="#2e9d5b";GREY="#b8bfc7";RED="#c94a4a"
plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":MUTED,"axes.labelcolor":INK,"xtick.color":MUTED,"ytick.color":MUTED})
# 1 architecture
fig,ax=plt.subplots(figsize=(12,5.2));ax.axis("off");ax.set_xlim(0,12);ax.set_ylim(0,5.2)
def box(x,y,w,h,t,c,fs=10.5):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.04,rounding_size=0.12",fc=c,ec=INK,lw=1.1));ax.text(x+w/2,y+h/2,t,ha="center",va="center",fontsize=fs,color=INK,wrap=True)
def arr(x1,y1,x2,y2,t=""):
    ax.annotate("",(x2,y2),(x1,y1),arrowprops=dict(arrowstyle="-|>",color=INK,lw=1.2))
    if t: ax.text((x1+x2)/2,(y1+y2)/2+0.12,t,ha="center",fontsize=8.5,color=MUTED)
box(0.2,2.1,1.9,1.0,"Task\n(instruction +\nproject files)","#eef2f7")
box(2.7,3.6,2.3,1.1,"1. Plan first\nrequirements checklist\n→ /tmp/ple_plan.md","#dbe8fb")
box(2.7,2.0,2.3,1.2,"2. Work loop\ntools: bash, files, MCP\ncompute with code,\ncarry units, cite clauses","#dbe8fb")
box(2.7,0.3,2.3,1.1,"Context compaction\nat 150k tokens\n(notes keep plan + state)","#eef2f7")
box(5.7,2.0,2.6,1.2,"3. Review rounds (×3)\nspec · engineering depth ·\nconsistency","#fde7d2")
box(5.7,3.6,2.6,1.1,"Tool-less review rejected\n(“nothing was checked”)\n→ ask again once","#fde7d2")
box(5.7,0.3,2.6,1.1,"Time budget\nreviews start at ≥15% or\n≥10 min left; 200-min cap","#eef2f7")
box(9.0,2.0,2.7,1.2,"Deliverables +\nfinal message","#d8f0e1")
box(9.0,3.6,2.7,1.1,"Model: google-cloud/\ngemini-3.8-flash\n(OpenAI-compatible API)","#eef2f7")
box(9.0,0.3,2.7,1.1,"Retry with back-off\n10·30·60·120·240·300 s\non 429 / 5xx","#eef2f7")
arr(2.1,2.6,2.7,2.6);arr(3.85,3.6,3.85,3.2);arr(3.85,2.0,3.85,1.4);arr(5.0,2.6,5.7,2.6,"done?")
arr(7.0,3.2,7.0,3.6);arr(5.7,2.3,5.0,2.3);ax.text(5.35,1.92,"fix issues",ha="center",fontsize=8.5,color=MUTED);arr(8.3,2.6,9.0,2.6);ax.text(8.65,3.3,"all rounds\npassed",ha="center",fontsize=8.5,color=MUTED)
ax.text(6,5.05,"ple-eng-harness: plan → work → independent checking-engineer review",ha="center",fontsize=13,weight="bold",color=INK)
fig.savefig(f"{O}/fig1_architecture.png",dpi=160,bbox_inches="tight");plt.close(fig)
# 2 score vs cost
fig,ax=plt.subplots(figsize=(8,5))
for r in rows:
    if r["tin"]==0: continue
    c=GREEN if r["reward"]>0 else (BLUE if r["ended"]=="ok" else GREY)
    ax.scatter(r["tin"]/1e6,r["reward"],s=60+r["steps"]*2,color=c,edgecolor=INK,lw=.6,zorder=3)
LAB={"shoring-design-verification":(8,-12),"solar-witness-test-package":(8,4),"pre-application-capacity-response":(8,4),"fill-compaction-acceptance":(8,-12),"lv-cable-sizing":(-30,10),"data-center-site-model":(-40,-17)}
hi=[r for r in rows if r["reward"]>=0.99]
for r in rows:
    if r["task"] in LAB: ax.annotate(r["task"],(r["tin"]/1e6,r["reward"]),xytext=LAB[r["task"]],textcoords="offset points",fontsize=8,color=INK)
ax.annotate("3 tasks at 1.0 (fire-solve-convergence,\nfire-test-validation-memo, landscape-sheet-revision)",(max(r["tin"] for r in hi)/1e6,1.0),xytext=(30,-62),textcoords="offset points",fontsize=8,color=INK)
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([],[],marker="o",ls="",color=c,mec=INK,label=l) for c,l in [(GREEN,"finished, scored > 0"),(BLUE,"finished, scored 0")]],frameon=False,loc="upper right")
ax.set_xlabel("Input tokens per task (millions; median 90% served from cache; bubble size = agent steps)");ax.set_ylabel("Task score (0–1)")
ax.set_title("Score vs cost per dev task (Gemini 3.5 Flash-Lite, free tier)",loc="left",fontsize=12,color=INK)
ax.set_ylim(-0.1,1.02);ax.grid(axis="y",color="#e6e8eb",zorder=0)
fig.savefig(f"{O}/fig2_score_vs_cost.png",dpi=160,bbox_inches="tight");plt.close(fig)
# 3 failure breakdown
cats={"0.9 – 1.0":0,"0.4 – 0.9":0,"0.1 – 0.4":0,"0 – 0.1":0,"0":0}
for r in rows:
    x=r["reward"]
    k="0.9 – 1.0" if x>=0.9 else "0.4 – 0.9" if x>=0.4 else "0.1 – 0.4" if x>=0.1 else "0 – 0.1" if x>0 else "0"
    cats[k]+=1
fig,ax=plt.subplots(figsize=(8,2.3))
cols=[GREEN,"#7fb08a",BLUE,"#9db4cf",RED];left=0
for (k,v),c in zip(cats.items(),cols):
    ax.barh(0,v,left=left,color=c,edgecolor="white");
    if v: ax.text(left+v/2,0,str(v),ha="center",va="center",color="white",weight="bold")
    left+=v
ax.set_yticks([]);ax.set_xlim(0,29);ax.set_xlabel("Dev tasks (29)")
ax.legend([plt.Rectangle((0,0),1,1,color=c) for c in cols],list(cats),ncol=5,frameon=False,title="Task score",loc="upper center",bbox_to_anchor=(.5,-.35))
ax.set_title("Final score of the 29 dev tasks (all finished)",loc="left",fontsize=12,color=INK)
for s in ["left"]: ax.spines[s].set_visible(False)
fig.savefig(f"{O}/fig3_failure_breakdown.png",dpi=160,bbox_inches="tight");plt.close(fig)
# cover 560x280 ratio
fig=plt.figure(figsize=(11.2,5.6));ax=fig.add_axes([0,0,1,1]);ax.axis("off");ax.set_xlim(0,1);ax.set_ylim(0,1)
ax.add_patch(plt.Rectangle((0,0),1,1,color="#14213d"))
for i in range(14): ax.plot([0.63+i*0.03,0.63+i*0.03],[0.1,0.9],color="#2b3f6b",lw=1)
for j in range(9): ax.plot([0.63,1.0],[0.1+j*0.1,0.1+j*0.1],color="#2b3f6b",lw=1)
ax.plot([0.67,0.74,0.81,0.88,0.95],[0.25,0.45,0.4,0.7,0.8],color="#fca311",lw=3,marker="o")
ax.text(0.06,0.62,"Plan · Work · Check",color="white",fontsize=34,weight="bold")
ax.text(0.06,0.48,"An engineering harness with an independent\nchecking-engineer review loop",color="#e5e5e5",fontsize=17)
ax.text(0.06,0.22,"Physical-Engineering's Last Exam · ple-eng-harness",color="#fca311",fontsize=13)
fig.savefig(f"{O}/cover.png",dpi=100);plt.close(fig)
for r in rows: print(r)
