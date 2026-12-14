import requests, pyarrow.parquet as pq, io, sys, json, concurrent.futures as cf
B="https://overturemaps-us-west-2.s3.amazonaws.com/"
S=requests.Session(); S.verify=__import__('os').path.expanduser('~/.ccr/ca-bundle.crt')
class RF(io.RawIOBase):
    def __init__(s,url,size): s.url=url;s.size=size;s.pos=0;s.cache={}
    def readable(s): return True
    def seekable(s): return True
    def seek(s,o,w=0):
        s.pos = o if w==0 else (s.pos+o if w==1 else s.size+o); return s.pos
    def tell(s): return s.pos
    def readinto(s,b):
        n=min(len(b),s.size-s.pos)
        if n<=0: return 0
        r=S.get(s.url,headers={'Range':f'bytes={s.pos}-{s.pos+n-1}'}); d=r.content
        b[:len(d)]=d; s.pos+=len(d); return len(d)
def listing(prefix):
    import re
    r=S.get(B+"?list-type=2&prefix="+prefix).text
    return list(zip(re.findall('<Key>([^<]*)',r),map(int,re.findall('<Size>([^<]*)',r))))
BB=tuple(map(float,sys.argv[2].split(","))) if __name__=="__main__" else None
def rgs(k,sz):
    f=pq.ParquetFile(io.BufferedReader(RF(B+k,sz),buffer_size=1<<20))
    md=f.metadata; names=[md.schema.column(i).path for i in range(md.num_columns)]
    idx={n:i for i,n in enumerate(names)}
    out=[]
    for g in range(md.num_row_groups):
        rg=md.row_group(g)
        st=lambda c,w: getattr(rg.column(idx[c]).statistics,w)
        try:
            if st('bbox.xmax','max')<BB[0] or st('bbox.xmin','min')>BB[2] or st('bbox.ymax','max')<BB[1] or st('bbox.ymin','min')>BB[3]: continue
        except Exception as e: pass
        out.append(g)
    return k,sz,out
if __name__=='__main__':
    files=listing(sys.argv[1])
    with cf.ThreadPoolExecutor(16) as ex:
        res=list(ex.map(lambda a:rgs(*a),files))
    json.dump([r for r in res if r[2]],open(sys.argv[3],'w'))
    print([(r[0][-60:],r[2]) for r in res if r[2]])
