import json,math,io,sys,os,requests,numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
S=requests.Session();S.verify=os.path.expanduser('~/.ccr/ca-bundle.crt')
Z=14;N=2**Z;cache={}
def tile(x,y):
    if (x,y) not in cache:
        r=S.get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png');a=np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB')).astype(np.float64)
        cache[(x,y)]=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
    return cache[(x,y)]
def px(lon,lat):
    x=(lon+180)/360*N*256;y=(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*N*256;return x,y
for c in sys.argv[1:]:
    g=json.load(open(f'/tmp/work/{c}/graph.json'));n=g['n'];X0,Y0,Q=g['x0'],g['y0'],g['q']
    pts=[px(X0+n[i]/Q,Y0+n[i+1]/Q) for i in range(0,len(n),2)]
    need={(int(x//256),int(y//256)) for x,y in pts}|{(int((x+1)//256),int((y+1)//256)) for x,y in pts}
    with ThreadPoolExecutor(16) as ex: list(ex.map(lambda t:tile(*t),need))
    def at(X,Y):
        tx,ty=int(X//256),int(Y//256);return tile(tx,ty)[int(Y)%256,int(X)%256]
    out=[]
    for x,y in pts:
        x-=.5;y-=.5;x0,y0=math.floor(x),math.floor(y);fx,fy=x-x0,y-y0
        v=at(x0,y0)*(1-fx)*(1-fy)+at(x0+1,y0)*fx*(1-fy)+at(x0,y0+1)*(1-fx)*fy+at(x0+1,y0+1)*fx*fy
        out.append(round(v*10))
    json.dump(out,open(f'/home/user/trasy/data/{c}-ele.json','w'),separators=(',',':'))
    a=np.array(out)/10;print(c,len(need),'tiles',a.min(),a.max(),os.path.getsize(f'/home/user/trasy/data/{c}-ele.json'))
