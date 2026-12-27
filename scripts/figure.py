"""Create the same decision chart for the repository and the live dashboard."""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from build import OUT, ROOT


def read(name):
    with (OUT/name).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


def draw():
    city = sorted([r for r in read('economics.csv') if r['city']!='All' and r['band']=='Night'],
                  key=lambda r:float(r['cm_per_order']))
    rows = read('weekly.csv')
    ink, teal, muted, rust = '#14333d','#00786a','#48636b','#b3462d'
    fig=plt.figure(figsize=(12,4.25),facecolor='#f5f8f6')
    left=fig.add_axes([.065,.205,.395,.56],facecolor='none')
    right=fig.add_axes([.642,.205,.327,.56],facecolor='none')
    for ax in (left,right):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,labelsize=10,pad=6,colors=muted)
    for x,label,sub in [(.03,'The initial lift faded','Night orders per assigned user · free vs control'),
                        (.525,'All four cities lost money at night','Contribution per delivery after store costs · INR')]:
        fig.text(x,.895,label,fontsize=15,weight='bold',color=ink)
        fig.text(x,.824,sub,fontsize=10.8,color=muted)
    x=list(range(1,9))
    lift=[float(row['lift_pct']) for row in rows]
    left.axhline(0,color=muted,lw=.8)
    left.fill_between(x,[float(r['lift_low']) for r in rows],[float(r['lift_high']) for r in rows],color='#c6e7db')
    left.plot(x,lift,'o-',color=teal,lw=2.4,ms=6)
    left.set_xticks(x,[f'W{i}' for i in x])
    left.set_yticks([-10,0,10,20,30,40,50])
    left.yaxis.set_major_formatter(PercentFormatter(xmax=100,decimals=0))
    left.set_xlim(.6,8.4)
    left.set_ylim(-11,51)
    margin=[float(row['cm_per_order']) for row in city]
    right.barh(range(4),margin,color=rust,height=.56)
    right.axvline(0,color=muted,lw=.9)
    right.set_xlim(-66,.1)
    right.set_xticks([])
    right.set_yticks(range(4),[r['city'] for r in city])
    for i,v in enumerate(margin):
        right.text(v-1,i,f'−{abs(v):.2f}',va='center',ha='right',fontsize=10.6,weight='bold',color=rust)
    fig.text(.03,.053,'Shaded area shows pointwise 95% confidence intervals.',fontsize=10,color=muted)
    fig.text(.525,.053,'28 September – 22 November 2026  ·  896 store-nights',fontsize=10,color=muted)
    fig.savefig(ROOT/'report'/'decision.png',dpi=165)
    plt.close(fig)


if __name__=='__main__':
    draw()
