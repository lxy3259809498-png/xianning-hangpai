"""仅调整换镜处和实录脚步，沿用既有双片音乐、开场按键、盖章和快门。"""
import json,sys
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
promo=here.parent/'promo'
sys.path.insert(0,str(promo))
from 新版 import mix,rate,run
sound=here/'sound'
sound.mkdir(exist_ok=True)

def packets(data):
    i=0
    while i<len(data):
        assert data[i]==255
        n=((data[i+3]&3)<<11)+(data[i+4]<<3)+(data[i+5]>>5)
        assert n>7 and i+n<=len(data)
        yield data[i:i+n]
        i+=n

def mix_steps(movie):
    game=movie=='game'
    src=promo/'qa/新版'/(movie+'.m4a')
    dest=sound/src.name
    assert not dest.exists()
    steps=json.loads((here/('shots/game' if game else 'shots/lane')/'steps.json').read_text())
    assert steps==sorted(set(steps)) and len(steps)>10
    hz=30 if game else 24
    # 复用原混音里的同一个 put，按相反增益抵消原步点，然后写本轮实录的步点。
    def recut(put):
        if game:
            old=json.loads((promo/'shots/game/steps.json').read_text())
            for seq,sign in ((old,-1.),(steps,1.)):
                for k,f in enumerate(seq):
                    key='grass' if (900<=f<945) else 'stone'
                    put(key,f/hz,sign*(.37 if 330<=f<453 else .46),.16*(-1)**k,1.+.11*np.cos(k*2.45))
        else:
            for k,t in enumerate([11.33,11.81,12.3,12.8,13.31,13.85,38.93,39.41,39.88,40.35,40.87,41.35,41.8]):
                put('stone',t,-.129,.18*(-1)**k,1.+.09*np.cos(k*1.6))
            for k,f in enumerate(steps):
                put('stone',f/hz,.177,.18*(-1)**k,1.+.09*np.cos(k*1.6))
    old=mix(movie,lambda put:None)
    new=mix(movie,recut)
    ref=np.frombuffer(run('-i',src,'-f','f32le','-'),'<f4').reshape(-1,2)
    assert old.shape==new.shape==ref.shape
    # 每 1/8 秒拟合原双遍响度增益，只重新编码有脚步变化的片段。
    x=old.reshape(-1,6000,2)
    g=(x*ref.reshape(x.shape)).sum((1,2))/np.maximum((x*x).sum((1,2)),1.e-8)
    gain=np.interp(np.arange(len(old)),np.arange(len(g))*6000+3000,g)
    revised=ref+(new-old)*gain[:,None]
    peak=float(abs(revised).max())
    assert np.isfinite(revised).all() and peak<.99,peak
    after=list(packets(run('-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-c:a','aac','-b:a','256k','-f','adts','-',data=revised.astype('<f4').tobytes())))
    before=list(packets(run('-i',src,'-c:a','copy','-f','adts','-')))
    assert len(before)==len(after)
    diff=np.nonzero((abs(new-old)>2.e-6).any(1))[0]
    replace=set(k for j in np.unique(diff//1024+1) for k in range(j-3,j+4))
    assert min(replace)>rate*5/1024 and max(replace)<len(before)-3
    raw=b''.join(after[i] if i in replace else b for i,b in enumerate(before))
    last=1024 if game else 512
    bsf=f'aac_adtstoasc,setts=pts=(N-1)*1024/(TB*48000):dts=(N-1)*1024/(TB*48000):duration=if(eq(N\\,{len(before)-1})\\,{last}\\,1024)/(TB*48000)'
    stage=sound/(movie+'-校验.m4a')
    run('-f','aac','-i','pipe:0','-c','copy','-bsf:a',bsf,stage,data=raw)
    test=np.frombuffer(run('-i',stage,'-f','f32le','-'),'<f4').reshape(-1,2)
    assert test.shape==ref.shape and abs(test).max()<1
    assert np.array_equal(test[:5*rate],ref[:5*rate])
    assert run('-i',stage,'-c:a','copy','-f','adts','-')==raw
    stage.rename(dest)
    print(movie,'实录脚步',len(steps),'总包数',len(before),'沿用原包数',len(before)-len(replace),'解码峰值',round(float(abs(test).max()),4),'开头 5 秒逐样本一致')
    print('脚步帧',steps)
if __name__=='__main__':
    for movie in sys.argv[1:] or ['game','campus']:
        assert movie in ('game','campus')
        mix_steps(movie)
