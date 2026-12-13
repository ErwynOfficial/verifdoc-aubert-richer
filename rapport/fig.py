import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig,ax=plt.subplots(1,2,figsize=(10,3.4))
cfg=["sans RAG","RAG k=1","RAG k=5"]
m={"refus justes":[0.20,0.70,0.90],"faux refus":[0.091,0.364,0.182],"symboles existants":[0.76,0.926,0.964],"citations valides":[0,0.773,0.821]}
cols=["#2a6f97","#c8553d","#6a994e","#8d6cab"]
w=0.2
for i,(k,v) in enumerate(m.items()):
    ax[0].bar([j+(i-1.5)*w for j in range(3)],v,w,label=k,color=cols[i])
ax[0].set_xticks(range(3),cfg);ax[0].set_ylim(0,1.05);ax[0].legend(fontsize=7,ncol=2,loc="upper left");ax[0].set_title("Génération (43 questions)",fontsize=10)
c2=["LLM seul\nT=0","LLM seul\nT=1,2","LLM seul\nQ8","RAG k=5","agent"]
p1=[0,0.013,0.067,0.080,0.120];p5=[0,0.067,0.067,0.133,0.200]
ax[1].bar([j-0.18 for j in range(5)],p1,0.36,label="pass@1",color="#2a6f97")
ax[1].bar([j+0.18 for j in range(5)],p5,0.36,label="pass@5",color="#c8553d")
ax[1].set_xticks(range(5),c2,fontsize=8);ax[1].set_ylim(0,0.25);ax[1].legend(fontsize=8);ax[1].set_title("Tâches de code (15 tâches × 5 essais)",fontsize=10)
for a in ax: a.spines[["top","right"]].set_visible(False)
plt.tight_layout();plt.savefig("synthese.pdf");plt.savefig("synthese.png",dpi=150)
