set -e
C=$1; BB=$2; mkdir -p /tmp/work/$C; cd /tmp/work
for t in segment water land_use; do python3 pick.py stats_$t.json $BB $C/${t}_rg.json; done
python3 rd.py $C/segment_rg.json id,bbox,geometry,subtype,class,subclass,connectors,access_restrictions $C/seg.parquet
python3 rd.py $C/water_rg.json id,bbox,geometry,subtype,class $C/water.parquet
python3 rd.py $C/land_use_rg.json id,bbox,geometry,subtype,class $C/land_use.parquet
python3 base.py $C $BB
python3 build.py $C $BB
