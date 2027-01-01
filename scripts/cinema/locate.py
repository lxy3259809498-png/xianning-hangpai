"""以十处校园地标拟合影像坐标，仅校验景观位置，不作工程测量。"""
from pathlib import Path
import json,numpy as np
root=Path(__file__).resolve().parent
marks={'田径场':(0,0,811,443),'网球场':(22,-239,738,664),'门架':(-317,-338,398,625),'校训环岛':(-282,-341,425,647),'教学轴台阶':(-180,-195,575,548),'四栋':(434,-32,1188,642),'五栋':(131,125,964,384),'一栋':(227,46,1031,495),'天鹅湖心岛':(-258,-419,418,733),'文体中心':(123,5,914,475)}
x,y,u,v=np.array(list(marks.values())).T
A=x-1j*y
B=u+1j*v
k=np.vdot(A-A.mean(),B-B.mean())/(abs(A-A.mean())**2).sum()
t=B.mean()-k*A.mean()
error=abs(t+k*A-B)/abs(k)
plaza=((489+741j-t)/k).conjugate()
assert np.median(error)<9 and abs(plaza-(-181-406j))<6
assert json.loads((root/'ref/esri-10.json').read_text('utf8'))['features'][0]['attributes']['SRC_DATE']==20240423
info={'date':20240423,'projection':'EPSG:3857','bbox':[12729477.44,3489386.78,12731307.44,3491216.78],'size':1536,'landmarks':marks,'mean_pixel_per_m':abs(k),'angle_deg':float(np.angle(k,deg=True)),'median_error_m':float(np.median(error)),'max_error_m':float(max(error)),'plaza_estimate':[plaza.real,plaza.imag],'adopted':[-181,-406],'former':[-181,-340]}
(root/'qa/地标校对.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),'utf8')
print('地标',len(marks),'中位偏差 (m)',round(info['median_error_m'],2),'金牛圆场估计',np.round(info['plaza_estimate'],1))
