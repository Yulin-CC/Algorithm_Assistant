"""
# @Author: Yullin
# @Date: 2026-12-14
# @Description: 在当前助手根检查公共组件，显式发布、应用、登记或恢复。默认只读。
# @Command: py -3 ../shared/tools/sync.py check
"""
import argparse
import difflib
import hashlib
import json
import re
import tempfile
from pathlib import Path

CENTER = Path(__file__).resolve().parents[1]
REPOS = ('cursor','dsh','codex')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2)+'\n').encode()


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def put(path, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(blob)
    Path(f.name).replace(path)


def version(v):
    require(re.fullmatch(r'(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}',v),'版本格式应为 1.0.0')
    return tuple(map(int,v.split('.')))


def component(key):
    require(re.fullmatch('[a-z][a-z0-9-]*',key),'无效组件名')
    spec = read(CENTER/'registry.json')[key]
    files = spec['files']
    require(spec['kind'] in ('code','feature') and bool(files)==(spec['kind']=='code'),'功能包文件表应为空，代码包须列出文件')
    require(len({s.casefold() for s in files})==len(files),'路径重复')
    for s in files:
        require(re.fullmatch(r'engine/(?:(?:tools|buildenv|server/util)/(?:[\w.-]+/)*)?[\w-]+\.(py|md)',s)
                and not any(p.startswith('.') for p in s.split('/')),'拒绝同步 '+s)
    return spec


def snapshot(root, files):
    result = {}
    for s in files:
        path = root/s
        require(path.resolve()==path.absolute() and path.is_file(),'文件缺失或为链接 '+s)
        result[s] = path.read_bytes()
    return result


def hashes(blobs):
    return {k:digest(v) for k,v in blobs.items()}


def versions(key):
    folder = CENTER/'updates'/key
    return sorted([p.name for p in folder.glob('*') if (p/'manifest.json').is_file()],key=version)


def package(key,v):
    version(v)
    spec = component(key)
    folder = CENTER/'updates'/key/v
    m = read(folder/'manifest.json')
    blobs = snapshot(folder,spec['files'])
    require((key,v,spec['kind'])==(m['component'],m['version'],m['kind']) and hashes(blobs)==m['files']
            and digest((folder/'UPDATE.md').read_bytes())==m['notes'],'包校验失败')
    return blobs


def publish(root,key,v,notes):
    spec = component(key)
    history = versions(key)
    require(not history or version(v)>version(history[-1]),'已发布版本禁止覆盖或降级')
    version(v)
    data = snapshot(root,spec['files'])
    require(notes and notes.suffix=='.md' and notes.resolve().parent==(CENTER/'components'/key).resolve(),'请指定 components/组件名/ 下审核过的 Markdown')
    doc = notes.read_bytes()
    require(doc.decode('utf-8-sig').strip(),'更新说明为空')
    dest = CENTER/'updates'/key/v
    manifest = dict(component=key,version=v,kind=spec['kind'],source=root.name,files=hashes(data),notes=digest(doc))
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CENTER) as tmp:
        stage = Path(tmp)/'package'
        for s,b in data.items():
            put(stage/s,b)
        put(stage/'UPDATE.md',doc)
        put(stage/'manifest.json',encode(manifest))
        require(not dest.exists(),'发布目录已存在')
        stage.rename(dest)
    print('已发布',key,v)


def transaction(changes):
    done = []
    try:
        for path,old,new in changes:
            require((path.read_bytes() if path.exists() else None)==old,'发生并发变更 '+str(path))
            put(path,new)
            done.append((path,old,new))
    except Exception:
        for path,old,new in reversed(done):
            if path.read_bytes()==new:
                if old is None:
                    path.unlink()
                else:
                    put(path,old)
        raise


def operate(root,mode,key,v=None,evidence=None):
    spec = component(key)
    history = versions(key)
    if not history and mode=='check':
        print(root.name,key,'未发布')
        return
    require(history,'组件尚未发布')
    v = v or history[-1]
    upstream = package(key,v)
    files = spec['files']
    local = snapshot(root,files)
    state = CENTER/'status'/root.name/(key+'.json')
    old = state.read_bytes() if state.exists() else None
    record = json.loads(old) if old else {}
    base = record.get('version')
    clean = record.get('files')==hashes(local)
    same = local==upstream
    if mode=='check':
        status = '未登记' if not base else '本地已修改' if not clean else '待更新' if base!=v else '已登记'
        print(root.name,key,base or '-', '最新',v,status,('一致' if same else '存在差异') if files else '流程适配',record.get('evidence',''))
        return
    if mode=='diff':
        print((CENTER/'updates'/key/v/'UPDATE.md').read_text(encoding='utf-8-sig'))
        for s in files:
            print(''.join(difflib.unified_diff(local[s].decode().splitlines(True),upstream[s].decode().splitlines(True),s,v+'/'+s)))
        return
    backup = root/'.tmp'/'shared-sync'/key/v
    if mode=='rollback':
        info = read(backup/'restore.json')
        require(base==v and clean and same,'当前内容已变化，需手工合并')
        saved = snapshot(backup,files)
        require(hashes(saved)==info['files'] and info['files']==info['previous']['files'],'备份校验失败')
        transaction([(root/s,local[s],saved[s]) for s in files]+[(state,old,encode(info['previous']))])
        print('已恢复',key,info['previous']['version'])
        return
    require(not base or version(v)>=version(base),'请用 rollback 恢复')
    entry = dict(version=v,files=hashes(upstream),evidence='待验收')
    if mode=='accept':
        require(evidence and evidence.strip(),'请记录实际验收结果')
        entry.update(files=hashes(local),evidence=evidence,adapted=not same)
        put(state,encode(entry))
        print('已登记',key,v)
        return
    require(files,'流程包请按说明适配并验收')
    if same:
        print('内容一致，无需写入')
        return
    require(base and clean and local==package(key,base) and base!=v,'存在本地差异或缺少可信基线，先 diff 手工适配')
    if backup.exists():
        require(snapshot(backup,files)==local and read(backup/'restore.json')['previous']==record,'已有不同备份')
    else:
        backup.mkdir(parents=True)
        for s,b in local.items():
            put(backup/s,b)
        put(backup/'restore.json',encode(dict(previous=record,files=hashes(local))))
    transaction([(root/s,local[s],upstream[s]) for s in files]+[(state,old,encode(entry))])
    print('已应用，待验收',key,v)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',nargs='?',default='check',choices=['check','matrix','diff','publish','apply','accept','rollback'])
    parser.add_argument('key',nargs='?')
    parser.add_argument('version',nargs='?')
    parser.add_argument('--notes',type=Path)
    parser.add_argument('--evidence')
    a=parser.parse_args()
    root=Path.cwd().resolve()
    try:
        require(root.parent==CENTER.parent and root.name in REPOS,'请在当前助手根执行')
        if a.mode in ('check','matrix'):
            for name in REPOS if a.mode=='matrix' else [root.name]:
                for key in [a.key] if a.key else read(CENTER/'registry.json'):
                    operate(root.parent/name,'check',key)
        else:
            require(a.key and (a.version or a.mode=='diff'),'请指定组件及版本')
            if a.mode=='publish':
                publish(root,a.key,a.version,a.notes)
            else:
                operate(root,a.mode,a.key,a.version,a.evidence)
    except (ValueError,KeyError,OSError,TypeError) as exc:
        parser.error(str(exc))


if __name__=='__main__':
    main()
