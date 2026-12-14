import sys,json,io,pyarrow.parquet as pq,pyarrow as pa
sys.path.insert(0,'/tmp/work'); from ov import RF,B
spec=json.load(open(sys.argv[1])); cols=sys.argv[2].split(','); tabs=[]
for k,sz,g in spec:
    f=pq.ParquetFile(io.BufferedReader(RF(B+k,sz),buffer_size=4<<20))
    tabs.append(f.read_row_groups(g,columns=cols))
t=pa.concat_tables(tabs); pq.write_table(t,sys.argv[3]); print(t.num_rows)
