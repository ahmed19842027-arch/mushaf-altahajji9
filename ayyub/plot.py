import json,sys,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
F=np.load('feat.npz');M,E,HF,V,S=F['M'],F['E'],F['HF'],F['voiced'],F['score']
R=json.load(open(sys.argv[1]))['res']
fig,ax=plt.subplots(len(R),1,figsize=(16,3.2*len(R)))
for a,r in zip(ax,R):
    s,e=int(r['s']*100)-10,int(r['e']*100)+10
    a.imshow(M[s:e].T,origin='lower',aspect='auto',extent=[s/100,e/100,0,40],cmap='magma')
    a.plot(np.arange(s,e)/100,(E[s:e]-E[s:e].min())/(np.ptp(E[s:e]))*38+1,'c',lw=.8)
    a.plot(np.arange(s,e)/100,np.where(V[s:e],2,np.nan),'lime',lw=4)
    a.plot(np.arange(s,e)/100,np.clip(S[s:e]*4+20,0,40),'w',lw=.6,alpha=.6)
    for i,o in enumerate(r['b']):
        a.axvline(o['s'],color='w',lw=1.5)
        a.text((o['s']+o['e'])/2,36,str(i+1),color='yellow',ha='center',fontsize=12,weight='bold')
    a.set_xticks(np.arange(round(s/100,1),e/100,0.2));a.tick_params(labelsize=7);a.set_title(f"ayah {r['a']}",fontsize=9)
plt.tight_layout();plt.savefig(sys.argv[2],dpi=70)
