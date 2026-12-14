import pyarrow.parquet as pq, shapely, numpy as np, json, math, collections, os, sys
CITY=sys.argv[1]
t=pq.read_table(f'/tmp/work/{CITY}/seg.parquet').to_pandas()
t=t[t.subtype=='road']
X0,Y0,X1,Y1=map(float,sys.argv[2].split(','))
ok={'footway','path','pedestrian','cycleway','track','living_street','residential','unclassified','tertiary','secondary','primary','service','bridleway','unknown'}
def keep(r):
    c=r['class']
    if c not in ok: return False
    if c=='footway' and r['subclass'] in ('sidewalk','crosswalk'): return False
    if c=='service' and r['subclass'] in ('driveway','parking_aisle'): return False
    ar=r['access_restrictions']
    if ar is not None:
        for a in ar:
            m=(a.get('when') or {}).get('mode')
            if a['access_type']=='allowed' and m is not None and 'foot' in list(m): return True
        for a in ar:
            w=a.get('when') or {}
            conds={k:v for k,v in w.items() if v is not None}
            if a['access_type']=='denied' and a.get('between') is None:
                if not conds: return False
                if set(conds)=={'mode'} and 'foot' in list(conds['mode']): return False
    return True
t=t[t.apply(keep,axis=1)]
geoms=shapely.from_wkb(t.geometry.values)
CLS={'primary':3,'secondary':3,'tertiary':2,'residential':1,'living_street':1,'unclassified':1,'service':1,'unknown':1}
ky=111320.0; kx=111320*math.cos(math.radians((Y0+Y1)/2))
node_xy={}; edges=[]
enames=[]
def pname(n):
    try: return (n or {}).get('primary')
    except Exception: return None
for g,conn,c,nmv in zip(geoms,t.connectors.values,t['class'].values,t.names.values):
    nm=pname(nmv)
    co=np.asarray(g.coords)
    if not ((co[:,0]>X0)&(co[:,0]<X1)&(co[:,1]>Y0)&(co[:,1]<Y1)).all(): continue
    d=np.r_[0,np.cumsum(np.hypot(np.diff(co[:,0])*kx,np.diff(co[:,1])*ky))]; L=d[-1]
    if L==0: continue
    cs=sorted([(x['at'],x['connector_id']) for x in conn])
    for (a0,c0),(a1,c1) in zip(cs,cs[1:]):
        s0,s1=a0*L,a1*L
        if s1-s0<0.01: continue
        inner=[i for i in range(len(co)) if s0<d[i]<s1]
        p0=(np.interp(s0,d,co[:,0]),np.interp(s0,d,co[:,1])); p1=(np.interp(s1,d,co[:,0]),np.interp(s1,d,co[:,1]))
        node_xy.setdefault(c0,p0); node_xy.setdefault(c1,p1)
        pts=[p0]+[tuple(co[i]) for i in inner]+[p1]
        edges.append([c0,c1,s1-s0,pts,CLS.get(c,0)]); enames.append(nm)
# largest component
adj=collections.defaultdict(list)
for i,(a,b,*_) in enumerate(edges): adj[a].append(b); adj[b].append(a)
seen={};comp=0;sizes=[]
for n in adj:
    if n in seen: continue
    st=[n];seen[n]=comp;cnt=0
    while st:
        u=st.pop();cnt+=1
        for v in adj[u]:
            if v not in seen: seen[v]=comp;st.append(v)
    sizes.append(cnt);comp+=1
big=int(np.argmax(sizes)); keep_i=[i for i,e in enumerate(edges) if seen[e[0]]==big]; edges=[edges[i] for i in keep_i]; enames=[enames[i] for i in keep_i]
print('edges',len(edges),'comp',sizes[big])
# contract degree-2 nodes
deg=collections.Counter()
for a,b,*_ in edges: deg[a]+=1; deg[b]+=1
inc=collections.defaultdict(list)
for i,e in enumerate(edges): inc[e[0]].append(i); inc[e[1]].append(i)
used=[False]*len(edges); out=[]; onames=[]
def walk(start,ei):
    pts=[];L=0;cur=start;cls=edges[ei][4]
    while True:
        used[ei]=True; a,b,l,p,c=edges[ei]
        if a==cur: nxt=b; seg=p
        else: nxt=a; seg=p[::-1]
        pts+= seg if not pts else seg[1:]; L+=l; cls=max(cls,c)
        if deg[nxt]!=2 or nxt==start or edges[ei][4]!=c: break
        cand=[j for j in inc[nxt] if not used[j]]
        if not cand: break
        if edges[cand[0]][4]!=c or enames[cand[0]]!=enames[ei]: break
        cur=nxt; ei=cand[0]
    return start,nxt,L,pts,cls
for n in inc:
    if deg[n]!=2:
        for ei in inc[n]:
            if not used[ei]: onames.append(enames[ei]); out.append(walk(n,ei))
for ei in range(len(edges)):
    if not used[ei]: onames.append(enames[ei]); out.append(walk(edges[ei][0],ei))
print('contracted',len(out))
ids={};nodes=[]
def nid(c,p):
    if c not in ids: ids[c]=len(nodes); nodes.append(p)
    return ids[c]
Q=1e5
E=[];
NM=[];NMI={}
for (a,b,L,pts,cls),nm in zip(out,onames):
    ls=shapely.LineString(pts).simplify(0.00002)
    pp=list(ls.coords)
    ia=nid(a,pts[0]); ib=nid(b,pts[-1])
    mid=[[round((x-X0)*Q),round((y-Y0)*Q)] for x,y in pp[1:-1]]
    flat=[]; 
    for m in mid: flat+=m
    if nm and nm not in NMI: NMI[nm]=len(NM); NM.append(nm)
    E.append([ia,ib,round(L,1),cls,flat])
    E[-1].append(None); E[-1].append(NMI[nm] if nm else -1)
from shapely.strtree import STRtree
bj=json.load(open(f'/tmp/work/{CITY}/base.json'))
dec=lambda f:[(X0+f[i]/Q,Y0+f[i+1]/Q) for i in range(0,len(f),2)]
gp=[shapely.Polygon(dec(r)) for r in bj['green'] if len(r)>=8];gp=[p if p.is_valid else p.buffer(0) for p in gp]
wg=[shapely.Polygon(dec(r)) for r in bj['water'] if len(r)>=8]+[shapely.LineString(dec(r)) for r in bj['river'] if len(r)>=4]
wg=[p if p.is_valid else p.buffer(0) for p in wg]
gt=STRtree(gp);wt=STRtree(wg)
D=60/111320
for e,(a,b2,L,pts,cls) in zip(E,out):
    mid=shapely.LineString(pts).interpolate(0.5,normalized=True)
    f=0
    if len(gt.query(mid,predicate='intersects')): f|=1
    if len(wt.query(mid,predicate='dwithin',distance=D)): f|=2
    e[5]=f
print('flags',sum(e[5]&1 for e in E),sum(e[5]&2>0 for e in E))
N=[]
for x,y in nodes: N+= [round((x-X0)*Q),round((y-Y0)*Q)]
json.dump({'x0':X0,'y0':Y0,'q':Q,'n':N,'e':E,'nm':NM},open(f'/tmp/work/{CITY}/graph.json','w'),separators=(',',':'))
import os; print(len(nodes),os.path.getsize(f'/tmp/work/{CITY}/graph.json'))
