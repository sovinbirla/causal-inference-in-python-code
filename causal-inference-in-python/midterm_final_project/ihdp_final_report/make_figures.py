"""Create publication figures exclusively from saved analysis outputs."""
import os
os.environ.setdefault("MPLCONFIGDIR", "/tmp/ihdp-matplotlib")
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent
R, F = ROOT / "results", ROOT / "figures"
COLORS = ["#82909b", "#256b91", "#bd7440", "#2d7b68"]
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":9, "axes.titlesize":11,
                    "axes.labelsize":9, "axes.spines.top":False, "axes.spines.right":False,
                    "figure.dpi":160, "savefig.dpi":200, "axes.grid":True, "grid.alpha":.18})


def save(fig, name):
    fig.savefig(F / f"{name}.png", bbox_inches="tight", facecolor="white")
    fig.savefig(F / f"{name}.pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    F.mkdir(exist_ok=True)
    att = pd.read_csv(R / "att_results.csv")
    oof = pd.read_csv(R / "oof_predictions.csv")
    p1 = oof[oof.replication == 1]
    balance = pd.read_csv(R / "balance.csv")
    raw = np.loadtxt(ROOT / "data/ihdp_npci_1.csv", delimiter=",")
    t = raw[:,0].astype(bool)
    fig, ax = plt.subplots(1,2, figsize=(7.2,2.35))
    for group, mask, color in [("Control",~t,COLORS[0]),("Treated",t,COLORS[1])]:
        ax[0].hist(raw[mask,1], bins=np.linspace(-2,12,25), alpha=.65, density=True, label=group,color=color)
        ax[1].boxplot([raw[mask,5+j] for j in range(6)], positions=np.arange(6)+(-.14 if group=="Control" else .14),
                      widths=.24, patch_artist=True, boxprops={"facecolor":color,"alpha":.65},
                      medianprops={"color":"black"}, flierprops={"markersize":1.5})
    ax[0].set(xlabel="Simulated factual outcome",ylabel="Density",title="A. Outcome separation (replication 1)")
    ax[0].legend(frameon=False,fontsize=8)
    ax[1].set(xticks=range(6),xticklabels=[f"x{i}" for i in range(1,7)],ylabel="Released covariate scale",title="B. Continuous covariate distributions")
    fig.tight_layout(); save(fig,"data_overview")
    fig, ax = plt.subplots(figsize=(7.1,1.8)); ax.axis("off")
    boxes={"X":(.5,.8),"T":(.2,.2),"Y":(.8,.2)}
    for label,(x,y) in boxes.items():
        ax.text(x,y,{"X":"X: baseline covariates","T":"T: intervention","Y":"Y: simulated outcome"}[label],
                ha="center",va="center",transform=ax.transAxes,fontsize=11,
                bbox=dict(boxstyle="round,pad=.6",fc="#edf3f5",ec="#256b91"))
    for start,end in [((.35,.65),(.25,.36)),((.65,.65),(.74,.36)),((.355,.2),(.62,.2))]:
        ax.annotate("",xy=end,xytext=start,xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->",color="#3f515c",lw=1.5))
    save(fig,"dag")
    fig, ax=plt.subplots(1,2,figsize=(7.2,4.1),gridspec_kw={"width_ratios":[1,1.15]})
    for group, val, col in [("Control",0,COLORS[0]),("Treated",1,COLORS[1])]:
        ax[0].hist(p1.loc[p1.t==val,"propensity"],bins=np.linspace(0,1,25),density=True,
                   alpha=.65,label=group,color=col)
    ax[0].set(xlabel="Out-of-fold propensity",ylabel="Density",title="A. Overlap for the recipient target")
    ax[0].legend(frameon=False,fontsize=8)
    ypos=np.arange(25)
    ax[1].scatter(abs(balance.smd_unweighted),ypos,label="Unweighted",s=18,color=COLORS[0])
    ax[1].scatter(abs(balance.smd_weighted),ypos,label="ATT weighted",s=18,color=COLORS[1])
    ax[1].axvline(.1,color="#bd7440",ls="--",lw=1)
    ax[1].set(yticks=ypos,yticklabels=balance.covariate,xlabel="Absolute standardized mean difference",title="B. Balance across all 25 covariates")
    ax[1].tick_params(axis="y",labelsize=7)
    ax[1].invert_yaxis();ax[1].legend(frameon=False,fontsize=8)
    fig.tight_layout();save(fig,"design_diagnostics")
    fig, ax=plt.subplots(figsize=(7,2.7))
    one=att[att.replication==1]
    for i, (_,r) in enumerate(one.iterrows()):
        ax.errorbar(r.estimate,3-i,xerr=[[r.estimate-r.ci_low],[r.ci_high-r.estimate]],
                    fmt="o",color=COLORS[i],capsize=4,lw=1.5)
    ax.axvline(one.oracle_att.iloc[0],ls="--",color="#202d37",label="Oracle ATT = 4.00")
    ax.set(yticks=[3,2,1,0],yticklabels=one.method,xlabel="Effect in benchmark outcome units",title="Replication 1: point estimates and 95% bootstrap intervals")
    ax.legend(frameon=False,fontsize=8,loc="lower right");fig.tight_layout();save(fig,"forest")
    fig, ax=plt.subplots(figsize=(7.2,2.65))
    for i,(method,g) in enumerate(att.groupby("method",sort=False)):
        ax.plot(g.replication,g.error,"o-",label=method,color=COLORS[i],lw=1.2,ms=4)
    ax.axhline(0,color="#202d37",ls="--",lw=1)
    ax.set(xlabel="Outcome replication (shared covariates and treatment)",ylabel="Estimate minus oracle ATT",xticks=range(1,11))
    ax.legend(frameon=False,ncol=2,fontsize=8);fig.tight_layout();save(fig,"replication_errors")
    groups=pd.read_csv(R / "effect_groups.csv")
    fig, ax=plt.subplots(1,3,figsize=(7.2,2.4),sharey=True)
    for axis,method,col in zip(ax,["Interaction OLS","T-learner","X-learner"],COLORS[1:]):
        g=groups[(groups.replication==1)&(groups.method==method)]
        axis.plot(g.group,g.predicted_effect,"o-",color=col,label="Predicted")
        axis.plot(g.group,g.oracle_effect,"s--",color="#202d37",label="Oracle")
        axis.set(title=method,xticks=[1,2,3],xticklabels=["Low","Mid","High"],xlabel="Predicted-benefit tertile")
    ax[0].set_ylabel("Mean conditional effect")
    ax[2].legend(frameon=False,fontsize=8);fig.tight_layout();save(fig,"effect_groups")
    fig, ax=plt.subplots(figsize=(7,2.8))
    a=p1.t.to_numpy()==1;tau=p1.loc[a,"oracle_tau"].to_numpy();fraction=np.arange(1,len(tau)+1)/len(tau)
    for method,col in zip(["Interaction OLS","T-learner","X-learner"],COLORS[1:]):
        order=np.argsort(-p1.loc[a,method].to_numpy(),kind="stable")
        ax.plot(fraction,np.cumsum(tau[order])/len(tau),label=method,color=col)
    ax.plot(fraction,fraction*tau.mean(),ls="--",color=COLORS[0],label="Random ordering (expectation)")
    ax.plot(fraction,np.cumsum(np.sort(tau)[::-1])/len(tau),ls=":",color="#202d37",label="Oracle ordering")
    ax.set(xlabel="Fraction of recipients selected in descending predicted benefit",ylabel="Cumulative oracle benefit / 139")
    ax.legend(frameon=False,ncol=2,fontsize=8);fig.tight_layout();save(fig,"cumulative_benefit")
    print("Created 7 figure pairs (PNG and PDF).")


if __name__ == "__main__":
    main()
