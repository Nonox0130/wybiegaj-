import sys,json
st=json.load(open(sys.argv[1]));x0,y0,x1,y1=map(float,sys.argv[2].split(','))
out=[]
for r in st:
    if not r: continue
    k,sz,rows=r;g=[a[0] for a in rows if not(a[3]<x0 or a[1]>x1 or a[4]<y0 or a[2]>y1)]
    if g: out.append([k,sz,g])
json.dump(out,open(sys.argv[3],'w'));print(sys.argv[3],sum(len(o[2]) for o in out),'rg')
