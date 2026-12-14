import pyarrow.parquet as pq, shapely, json, os, sys
CITY=sys.argv[1];BBX=list(map(float,sys.argv[2].split(',')))
X0,Y0,Q=BBX[0],BBX[1],1e5
box=shapely.box(*BBX)
def enc(g):
    out=[]
    polys=[g] if g.geom_type=='Polygon' else list(getattr(g,'geoms',[]))
    for p in polys:
        if p.geom_type!='Polygon' or p.area<2e-8: continue
        out.append([v for x,y in p.exterior.coords for v in (round((x-X0)*Q),round((y-Y0)*Q))])
    return out
res={'water':[],'green':[],'river':[]}
t=pq.read_table(f'/tmp/work/{CITY}/water.parquet').to_pandas()
for g,sub,c in zip(shapely.from_wkb(t.geometry.values),t.subtype,t['class']):
    if not g.intersects(box): continue
    g=g.intersection(box).simplify(0.00004)
    if g.geom_type in('LineString','MultiLineString'):
        if c in('river','canal'):
            for l in ([g] if g.geom_type=='LineString' else g.geoms): res['river'].append([v for x,y in l.coords for v in (round((x-X0)*Q),round((y-Y0)*Q))])
    elif c not in('swimming_pool','sewage','wastewater','fish_pass'): res['water']+=enc(g)
t=pq.read_table(f'/tmp/work/{CITY}/land_use.parquet').to_pandas()
G={'park','dog_park','grave_yard','meadow','track','pitch','allotments','orchard','garden'}
for g,sub,c in zip(shapely.from_wkb(t.geometry.values),t.subtype,t['class']):
    if c in G and g.intersects(box):
        res['green']+=enc(g.intersection(box).simplify(0.00004))
json.dump(res,open(f'/tmp/work/{CITY}/base.json','w'),separators=(',',':'))
print({k:len(v) for k,v in res.items()},os.path.getsize(f'/tmp/work/{CITY}/base.json'))
