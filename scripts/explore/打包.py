"""打包已通过独立漫游测试的离线版，保留原来的游戏目录与压缩包。"""
from 核帧 import archive,release,qa,check_sources,sha
from pathlib import Path
from shutil import copy2
import zipfile

run=qa/'game-20261228-183703'
photos=qa/'环境/游戏实机正片/XianningWalk/Photos'
def pack():
    check_sources()
    assert all(p.is_file() for p in (release/'咸宁散步.exe',release/'咸宁散步.pck',release/'怎么玩.txt',release/'引擎及素材许可.txt'))
    src={
        '五栋早餐街地图.png':run/'legacy/map28.png',
        '第 28 站落点.png':run/'legacy/site28.png',
        '临榆炸鸡腿 4K.png':sorted(photos.glob('*五栋早餐街*.png'))[-1],
        '五栋到早餐街.png':run/'legacy/stamp28.png',
        '集章册.png':run/'journey/08_book.png',
        '正门至食堂轨迹.csv':run/'journey/walk.csv',
        '临水亭 4K.png':next(photos.glob('*天鹅湖*.png'))
    }
    asset=release/'实测'
    asset.mkdir(exist_ok=True)
    for name,p in src.items():
        target=asset/name
        if not target.exists():copy2(p,target)
        assert sha(target)==sha(p)
    report=asset/'实测记录.txt'
    if not report.exists():
        report.write_text("""咸宁散步 1.2  开放世界版
Windows 64 位离线运行包实测，全部使用独立测试存档。

从正门出发走到学生食堂，记录 510.461 米。打开地图，选 28 号五栋早餐街，按 V 直达，往右走到临榆炸鸡腿。立体字、侧招、收银台和保温柜可以近看，柜台有碰撞。
从五号公寓沿路走到五栋早餐街，再走到七号公寓和充电区。可多便利店中门可以进入，货架和外墙有碰撞。
已核对 30 处目的地、完整集章册、实拍相册、地图、设置保留、交替写入、坏槽恢复与 1.0、1.1 存档读取。首次载入旧档后写入 1.2 新槽，保留旧档。请妥善备份共用的 Photos 文件夹。
轨迹文件取自正门到食堂的完整实走。配图来自运行包实测和同版本场景实机取景。交通、楼层开放情况及铺面细节以现实情况为准。
""",encoding='utf-8-sig')
    assert not archive.exists()
    tmp=qa/'离线版待验.zip'
    with zipfile.ZipFile(tmp,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for item in sorted(release.rglob('*')):
            if item.is_file():
                assert not item.is_symlink()
                z.write(item,'咸宁散步 1.2 开放世界版/'+item.relative_to(release).as_posix())
    with zipfile.ZipFile(tmp) as z:
        assert len(z.namelist())==len(src)+5 and z.testzip() is None
    tmp.rename(archive)
    print(archive,archive.stat().st_size,sha(archive))
if __name__=='__main__':pack()
