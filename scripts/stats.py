import sys,json,io,concurrent.futures as cf,pyarrow.parquet as pq
sys.path.insert(0,'/tmp/work'); from ov import RF,B,listing
prefix,out=sys.argv[1],sys.argv[2]
def st(a):
    k,sz=a
    for _ in range(3):
        try:
            md=pq.ParquetFile(io.BufferedReader(RF(B+k,sz),buffer_size=1<<20)).metadata
            names=[md.schema.column(i).path for i in range(md.num_columns)];idx={n:i for i,n in enumerate(names)}
            rows=[]
            for g in range(md.num_row_groups):
                rg=md.row_group(g);s=lambda c,w:getattr(rg.column(idx[c]).statistics,w)
                rows.append([g,s('bbox.xmin','min'),s('bbox.ymin','min'),s('bbox.xmax','max'),s('bbox.ymax','max')])
            return [k,sz,rows]
        except Exception as e: err=e
    print('fail',k,err)
files=listing(prefix)
with cf.ThreadPoolExecutor(24) as ex: res=list(ex.map(st,files))
json.dump(res,open(out,'w'));print(len(res))
