"""在独立虚拟环境重验已交付四片。--stage 检查更新前的待验文件夹。"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from 封装 import codes,here,stage,delivery,names,paths,crc,run
from 核帧 import sha
from mix import ff,fx,rate
from 新版 import timing


def 读取(文件, *参数):
    return subprocess.check_output([ff, '-nostdin', '-v', 'error', '-xerror', '-err_detect','explode', '-i', 文件, *参数])


def 验收(code,base):
    文件,预览=paths(code,base)
    name,原片,片头,正片,母带=names(code)
    游戏 = '游戏篇' in 文件.stem or 文件.stem.startswith('game')
    竖屏 = '竖屏' in 文件.stem or 文件.stem.endswith('V')
    帧率, 时长 = (30, 40) if 游戏 else (24, 60)
    尺寸 = '1080x1920' if 竖屏 else '3840x2160'
    print(文件.name, 文件.stat().st_size, sha(文件),flush=True)
    行 = 读取(文件, '-map', '0', '-c', 'copy', '-f', 'framecrc', '-').decode().splitlines()
    头 = dict(s[1:].split(': ', 1) for s in 行 if s.startswith('#'))
    assert 头['dimensions 0'] == 尺寸 and 头['codec_id 0'] == 'h264'
    assert 头['codec_id 1'] == 'aac' and 头['channel_layout_name 1'] == 'stereo'
    assert 头['tb 1'] == '1/48000' and 头['sample_rate 1'] == '48000'
    分母 = int(头['tb 0'].removeprefix('1/'))
    assert 分母 % 帧率 == 0
    间隔 = 分母 // 帧率
    帧 = sorted(tuple(map(int, s.split(',')[2:4])) for s in 行 if s.startswith('0,'))
    assert 帧 == [(i * 间隔, 间隔) for i in range(帧率 * 时长)], '视频时间戳不连续'
    包 = [s[1:] for s in 行 if s.startswith('1,')]
    原包 = 读取(母带, '-c', 'copy', '-f', 'framecrc', '-').decode().splitlines()
    assert 包 == [s[1:] for s in 原包 if s.startswith('0,')], '音频数据或时间戳不匹配'
    assert int(包[1].split(',')[2]) == 0 and sum(map(int, 包[-1].split(',')[2:4])) == 时长 * rate
    # 整片严格解码，同时取单声道副本作波形比对。
    声音 = np.frombuffer(读取(文件, '-map', '0:v', '-f', 'null', '-',
                        '-map', '0:a', '-ac', '1', '-f', 'f32le', '-'), dtype='<f4')
    assert len(声音) == 时长 * rate and np.isfinite(声音).all()
    print(f'  完整解码通过，H.264 {尺寸}，{len(帧)} 帧，{帧率} 帧/秒，{时长} 秒')
    print(f'  AAC 双声道 48000 Hz，{len(包)} 包与母带逐包校验值和时间戳一致，首尾音画差 0')

    def 核对音效(名称, 秒, 速度=1.):
        # 与原混音相同的变速，在计划点前后各 50 毫秒内寻找相关峰。
        源 = fx[名称][:, 0]
        样本 = np.interp(np.arange(8000) * 速度, np.arange(len(源)), 源)
        起点 = round(秒 * rate) - 2400
        相关 = np.correlate(np.diff(声音[起点:起点+12800]), np.diff(样本).astype('f'))
        assert 相关.argmax() == 2400, (名称, 秒, '偏移采样数', 相关.argmax() - 2400)

    if 游戏:
        步点 = json.loads((here / 'shots/game/steps.json').read_text())
        assert len(步点) == 46 and 步点 == sorted(set(步点))
        for 序, i in enumerate(步点):
            核对音效('grass' if 900<=i<945 else 'stone', i/30, 1+.11*np.cos(序*2.45))
        for i in (240,275,311,330,510,570,623,705,735,765,859,990):
            核对音效('click', i/30, 1.06)
        for i in (183,458):
            核对音效('seal', i/30)
        核对音效('shutter', 28)
        print('  两次盖章（183、458 帧）、快门（840 帧）、12 次操作点击和 46 次脚步均无偏移')
        if 竖屏:
            # 在半尺寸亮度图上逐帧查取景框边界、角标、快门按键和闪光时序。
            数据 = 读取(文件, '-ss', '25.5', '-frames:v', '94', '-vf', 'scale=540:960:flags=area,format=gray', '-f', 'rawvideo', '-')
            取景 = np.frombuffer(数据, np.uint8).reshape(94,960,540)
            assert 取景[:,140:159].max() < 60 and 取景[:,835:].max() < 60
            # 检查原生胶囊所在的正中央，避开变焦前左侧垂下的柳叶。
            assert 取景[:,163:175,190:350].min() > 100, '取景框上缘残留原生提示'
            for y in (178,705):
                for x in (28,480):
                    assert 取景[:,y,x:x+32].min() > 220, '缺少白色取景角标'
            快门键 = 取景[:,777:809,39:71].mean((1,2)) > 100
            assert np.array_equal(快门键, np.arange(765,859) < 844)
            assert 取景[:,295:610,70:480].mean((1,2)).argmax()+765 == 841
            print('  拍照 765—858 共 94 帧，边缘、角标和底部留白通过，841 帧闪光峰值，844 帧切换保存提示')
    else:
        lane=json.loads((here/'shots/lane/steps.json').read_text())
        assert len(lane)==16
        for 序,i in enumerate(lane):
            核对音效('stone',i/24,1+.09*np.cos(序*1.6))
        print('  948—1103 帧实机段 16 次脚步全部无偏移')
        # 食堂前坪和台阶为浅灰铺装，近景树冠不应穿过中央下部。
        宽, 高 = (270,480) if 竖屏 else (480,270)
        数据 = 读取(文件, '-ss', '32.75', '-frames:v', '60', '-vf', f'scale={宽}:{高}:flags=area', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-')
        食堂 = np.frombuffer(数据, np.uint8).reshape(60,高,宽,3).astype('f')
        红, 绿, 蓝 = 食堂[:,int(.61*高):,int(.2*宽):int(.8*宽)].transpose(3,0,1,2)
        绿叶 = ((绿>红*1.15)&(绿>蓝*1.2)&(绿>35)).mean((1,2))
        帧差 = np.abs(np.diff(食堂,axis=0)).mean((1,2,3))
        assert 绿叶.max() < .015, ('中央近树遮挡', 786+绿叶.argmax())
        assert 帧差.min()>0 and 帧差.max()<2*np.median(帧差), '食堂运镜跳变'
        print(f'  食堂 786—845 帧连续，中央下部绿叶最大占比 {绿叶.max():.2%}')


    n=时长*帧率
    start=119 if 游戏 else 108
    def 视频包(q):
        return [s for s in crc(q,'-map','0:v') if s.startswith('0,')]
    # 全部片头压缩包与前版相同，所有后续包仅平移时间戳。再独立核对解码帧。
    画面=[s for s in 行 if s.startswith('0,')]
    assert 画面[:start]==视频包(原片)[:start]
    assert [l.split(',')[4:] for l in 画面[start:]]==[l.split(',')[4:] for l in 视频包(正片)]
    def 前段(q):
        return [l for l in 读取(q,'-map','0:v','-frames:v',str(start),'-f','framecrc','-').splitlines() if l.startswith(b'0,')]
    assert 前段(原片)==前段(文件)
    assert 读取(原片,'-map','0:a','-t','5','-f','f32le','-')==读取(文件,'-map','0:a','-t','5','-f','f32le','-')
    print(f'  已验收 Codex 片头 {start} 帧压缩值、时间戳和解码图像相同，原片头 5 秒音频逐样本相同，正片 {n-start} 帧压缩数据无损')
    wav=fx['click'][:,0]
    for f,s,_ in timing(code.rstrip('V')):
        i=round(f*rate/帧率-480/s)
        pulse=np.diff(np.interp(np.arange(1750)*s,np.arange(len(wav)),wav))
        assert np.correlate(np.diff(声音[i-400:i+2150]),pulse).argmax()==400
    print('  29 个按键、点击模型、按住、松开、开启快速模式波形对齐')
    视频=crc(预览)
    assert len([s for s in 视频 if s.startswith('0,')])==n
    assert [s[1:] for s in 视频 if s.startswith('1,')]==包
    assert f'frame={n}' in 读取(预览,'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-').decode().splitlines()
    print('  全长带声预览严格解码且复用母带通过', 预览.name,sha(预览),flush=True)
    对照帧差(code,预览)

def 对照帧差(code,preview):
    from 分镜 import shots
    tall=code.endswith('V')
    w,h=(108,192) if tall else (192,108)
    raw=读取(preview,'-an','-vf',f'scale={w}:{h}:flags=area,format=gray','-f','rawvideo','-')
    img=np.frombuffer(raw,'u1').reshape(-1,h,w)
    if code.startswith('game'):
        segments=[(128,239,'正门'),(330,458,'金牛路线'),(570,675,'门店'),(768,840,'变焦'),(900,945,'鹿苑'),(945,990,'田径场'),(990,1065,'航拍')]
    else:
        segments=[(max(115,a),min(b,1360),name) for a,b,name,*_ in shots]+[(948,1104,'街道实走')]
    checks=[]
    for a,b,name in segments:
        delta=np.abs(np.diff(img[a:b].astype('int16'),axis=0)).mean((1,2))
        level=img[a:b].mean((1,2))
        assert level.min()>12 and level.max()<239,(name,level.min(),level.max())
        assert delta.max()<50 and delta.min()>0,(name,delta.max(),delta.min())
        checks.append((round(float(delta.max()),2),a+1+int(delta.argmax()),name))
    print('  分镜内逐帧亮度、停帧与跳切检查通过，最大五处平均灰度变化及帧号',sorted(checks,reverse=True)[:5])

if __name__=='__main__':
    area=stage if '--stage' in sys.argv else delivery
    for c in [i for i in sys.argv[1:] if i!='--stage'] or codes:
        验收(c,area)
    print('本轮所选成片全部通过')
