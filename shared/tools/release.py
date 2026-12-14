"""
# @Author: Yullin
# @Date: 2026-12-14
# @Description: 从显式路径生成增量包，在独立副本验证并按授权发布。默认不写发布仓。
# @Command: py -3 shared/tools/release.py --help
"""
import argparse
import hashlib
import json
import ipaddress
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

TEAMS = ("cursor", "dsh", "codex", "shared")
REMOTE = "https://github.com/Yulin-CC/Algorithm_Assistant.git"
BLOCK = {"workarea","customer","config","ledger","status","runs","logs","node_modules","__pycache__","weights","checkpoints"}
SENSITIVE = re.compile(
    r"(?i)(?:/(?:home|Users)/|[a-z]:[\\/]Users[\\/])(?!user[/\\]|example[/\\])[\w.-]+"
    r"|(?:gh[pousr]_|github_pat_|hf_|sk-)[a-z0-9_-]{15,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY|https?://[^/\s:@]+:[^/\s@]+@"
    r"|(?:password|api[_-]?key|token|secret)[\x22\x27]?\s*[:=]\s*[\x22\x27][^\s\x22\x27]{8,}"
)


def require(test, message):
    if not test:
        raise ValueError(message)


def git(root, *args):
    proc = subprocess.run(["git","-c","http.version=HTTP/1.1",*args], cwd=root,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90,
                          env=dict(os.environ,GIT_TERMINAL_PROMPT="0"))
    require(proc.returncode == 0, "Git 操作失败，请检查仓库和连接 " + args[0])
    return proc.stdout.decode("utf8").strip()


def validate(name):
    pieces = name.split("/")
    require(name=="README.md" or (
        len(pieces)>1 and pieces[0] in TEAMS and
        all(re.fullmatch(r"[\w.-]+",s) and s not in (".","..") and not s.endswith(".")
            and (not s.startswith(".") or s in (".cursor",".dsh",".agents",".skill"))
            and s.lower() not in BLOCK for s in pieces)
        and pieces[-1].lower() not in ("room.md","secrets.md","online.json","map.json")
        and not pieces[-1].lower().startswith(("handoff-","ops-watch"))
        and (Path(name).suffix in (".md",".mdc",".py",".sh",".ps1")
             or name in ("shared/registry.json","codex/engine/requirements.txt"))),
        "路径不在发布范围 " + name)


def private_address(line):
    for value in re.findall(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])",line):
        try:
            ip=ipaddress.IPv4Address(value)
        except ValueError:
            continue
        if not (ip.is_loopback or ip.is_unspecified or value.startswith(("192.0.2.","198.51.100.","203.0.113."))):
            return True
    return False


def inspect(name, blob):
    validate(name)
    require(0<len(blob)<=2_000_000 and b"\x00" not in blob,"空文件、二进制或超限 "+name)
    for no,line in enumerate(blob.decode("utf-8-sig").splitlines(),1):
        require(not SENSITIVE.search(line) and not private_address(line),f"疑似私密内容 {name} 第 {no} 行，请在发布副本脱敏")


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def baseline(root):
    require(Path(git(root,"rev-parse","--show-toplevel")).resolve()==root.resolve(),"不是 Git 根目录")
    require(git(root,"branch","--show-current")=="main" and not git(root,"status","--porcelain"),"需要干净的 main")
    head=git(root,"rev-parse","HEAD")
    files={}
    for item in git(root,"ls-tree","-r","-z",head).split("\0"):
        if item:
            info,path=item.split("\t",1)
            files[path]=info.split()[2]
    return {"base":head,"files":files}


def pack(root, index, names, out):
    require(names and len(set(n.casefold() for n in names))==len(names),"清单为空或路径重复")
    changes={}
    for name in names:
        validate(name)
        path=root/name
        require(path.resolve()==path.absolute() and path.is_file(),"文件不存在或经过链接 "+name)
        blob=path.read_bytes()
        if not (name.endswith(("/map_inventory.py","/map_refresh.py")) or name.startswith("shared/updates/")):
            blob=blob.replace(b"\r\n",b"\n")
        oid=hashlib.sha1(b"blob "+str(len(blob)).encode()+b"\0"+blob).hexdigest()
        if oid==index["files"].get(name):
            continue
        inspect(name,blob)
        changes[name]=blob
    require(changes,"没有增量")
    meta=dict(base=index["base"],files={n:sha(b) for n,b in changes.items()})
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json",json.dumps(meta))
        for name,blob in changes.items():
            z.writestr(name,blob)
    print("包 SHA256",sha(out.read_bytes()),"跳过",len(names)-len(changes),*changes)


def unpack(path, checksum):
    require(sha(path.read_bytes())==checksum,"传输校验失败")
    with zipfile.ZipFile(path) as z:
        require(all(i.file_size<=2_000_000 for i in z.infolist()),"包内文件超限")
        meta=json.loads(z.read("manifest.json"))
        files=meta["files"]
        require(files and sorted(z.namelist())==sorted(["manifest.json",*files]),"清单不符")
        result={}
        for name,digest in files.items():
            blob=z.read(name)
            inspect(name,blob)
            require(sha(blob)==digest,"文件校验失败 "+name)
            result[name]=blob
    return meta["base"],result


def test_tree(root):
    for team in ("codex","shared"):
        subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","tests"],
                       cwd=root/team,check=True,timeout=180)
    for team in TEAMS[:3]:
        args=["assistant.py","map","list"] if team=="codex" else ["-m","engine.workspace_map","list"]
        subprocess.run([sys.executable,"-B",*args],cwd=root/team,check=True,timeout=45)
    subprocess.run([sys.executable,"-B","../shared/tools/sync.py","matrix"],cwd=root/"codex",check=True,timeout=45)


def remote(root):
    require(git(root,"remote","get-url","--all","github")==REMOTE and
            git(root,"remote","get-url","--push","--all","github")==REMOTE,"发布目标不符")
    refs=git(root,"ls-remote","github","refs/heads/main","refs/tags/v*")
    return {line.split()[1]:line.split()[0] for line in refs.splitlines()}


def prepare(root, base, changes, stage, message):
    require(baseline(root)["base"]==base,"基线变化，重新生成增量包")
    require(not stage.exists() and not stage.resolve().is_relative_to(root.resolve()),"候选目录须在仓外且不存在")
    inspect("README.md",message.encode())
    git(root,"clone","--quiet","--no-local","--single-branch","--branch","main",str(root),str(stage))
    require(git(stage,"rev-parse","HEAD")==base,"克隆期间基线变化")
    for key in ("user.name","user.email"):
        git(stage,"config",key,git(root,"config",key))
    git(stage,"remote","add","github",REMOTE)
    for name,blob in changes.items():
        inspect(name,blob)
        p=stage/name
        require(p.resolve()==p.absolute(),"拒绝链接")
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(blob)
    git(stage,"add","--",*changes)
    actual=git(stage,"diff","--cached","--name-only","-z").strip("\0").split("\0")
    require(set(actual)==set(changes),"暂存清单不符，请排除仅换行差异")
    git(stage,"diff","--cached","--check")
    print(git(stage,"diff","--cached","--stat"))
    git(stage,"commit","-qm",message)
    test_tree(stage)
    (stage/".git"/"release-verified").write_text(git(stage,"rev-parse","HEAD"))
    require(not git(stage,"status","--porcelain"),"测试后存在变更")
    print("候选已验证",git(stage,"rev-parse","HEAD"))


def publish(root, stage, commit, tag):
    base=baseline(root)["base"]
    require(baseline(stage)["base"]==commit and git(stage,"rev-parse","HEAD^")==base,"候选或基线已变化")
    require(len(git(stage,"rev-list","--parents","-1","HEAD").split())==2,"仅支持单次普通提交")
    require((stage/".git"/"release-verified").read_text()==commit,"候选缺少通过测试的记录")
    for name in git(stage,"diff","--name-only","-z",base,commit).strip("\0").split("\0"):
        validate(name)
        if (stage/name).exists():
            inspect(name,(stage/name).read_bytes())
    refs=remote(stage)
    require(remote(root)==refs and refs.get("refs/heads/main")==base,"线上基线不符")
    targets=["HEAD:refs/heads/main"]
    if tag:
        require(re.fullmatch(r"v\d+\.\d+\.\d+",tag) and "refs/tags/"+tag not in refs,"标签不可用")
        git(stage,"tag","-a",tag,"-m",tag+" "+git(stage,"log","-1","--format=%s"))
        targets.append("refs/tags/"+tag)
    git(stage,"push","--atomic","github",*targets)
    print("已推送，核对远端",commit)
    check=remote(stage)
    require(check.get("refs/heads/main")==commit and (not tag or check.get("refs/tags/"+tag+"^{}")==commit),"核验未通过，请先查远端")
    require(baseline(root)["base"]==base,"线上已更新，中转仓变化，请手工核对")
    git(root,"fetch","--no-tags",str(stage),"main",*(["refs/tags/"+tag+":refs/tags/"+tag] if tag else []))
    git(root,"merge","--ff-only",commit)
    print("发布完成",commit,tag or "")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="mode",required=True)
    sub.add_parser("index")
    sub.add_parser("verify")
    sub.add_parser("notes")
    p=sub.add_parser("revert")
    p.add_argument("commit")
    p.add_argument("stage",type=Path)
    p=sub.add_parser("pack")
    p.add_argument("index",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("files",nargs="+")
    p=sub.add_parser("prepare")
    p.add_argument("bundle",type=Path)
    p.add_argument("sha256")
    p.add_argument("stage",type=Path)
    p.add_argument("message")
    p=sub.add_parser("publish")
    p.add_argument("stage",type=Path)
    p.add_argument("commit")
    p.add_argument("--tag")
    a=parser.parse_args()
    root=Path.cwd()
    try:
        if a.mode=="index":
            print(json.dumps(baseline(root)))
        elif a.mode=="revert":
            index=baseline(root)
            require(index["base"]==a.commit,"仅自动撤回当前 main 顶部普通提交")
            stage=a.stage.resolve()
            require(not stage.exists() and not stage.is_relative_to(root),"请指定仓外新目录")
            git(root,"clone","--quiet","--no-local","--single-branch","--branch","main",str(root),str(stage))
            require(git(stage,"rev-parse","HEAD")==a.commit,"基线变化")
            for key in ("user.name","user.email"):
                git(stage,"config",key,git(root,"config",key))
            git(stage,"remote","add","github",REMOTE)
            git(stage,"revert","--no-edit",a.commit)
            test_tree(stage)
            head=baseline(stage)["base"]
            (stage/".git"/"release-verified").write_text(head)
            print("回退候选已验证",head)
        elif a.mode=="notes":
            tags=git(root,"tag","--merged","HEAD","--list","v*","--sort=-version:refname").splitlines()
            rev=tags[0]+"..HEAD" if tags else "HEAD"
            print(git(root,"log","--format=- %s (%h)",rev))
        elif a.mode=="verify":
            print(json.dumps(remote(root)))
        elif a.mode=="pack":
            pack(root,json.loads(a.index.read_text(encoding="utf-8-sig")),a.files,a.out)
        elif a.mode=="prepare":
            prepare(root,*unpack(a.bundle,a.sha256),a.stage.resolve(),a.message)
        else:
            publish(root,a.stage.resolve(),a.commit,a.tag)
    except (ValueError,OSError,KeyError,subprocess.SubprocessError,zipfile.BadZipFile) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
