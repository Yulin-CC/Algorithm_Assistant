"""
# @Author: Yullin
# @Date: 2026-12-21
# @Description: 从公共模板构建双端静态资源包，校验并安装到指定 web 目录。只改受管文件。
# @Command: py -3 bundle.py build 1.0.0 OUT.zip
"""
import argparse
import io
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

FILES = ("review.html", "editor.html", "theme.css")
HOSTS = ("assistant", "platform")
PIN = "visual-version.json"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def render(source, host):
    active, output = None, []
    for line in source.splitlines(keepends=True):
        if line.startswith("@@"):
            tag = line.strip()[2:]
            if tag in HOSTS and active is None:
                active = tag
            elif tag == "end" and active:
                active = None
            else:
                raise ValueError("模板指令异常")
        elif active in (None, host):
            output.append(line)
    if active:
        raise ValueError("模板未闭合")
    return "".join(output).replace("@@no-newline\n", "").encode("utf8")


def build(version, target):
    if not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", version):
        raise ValueError("需要三段版本号")
    src = Path(__file__).with_name("templates")
    sources = {n: (src/(n+".in")).read_text(encoding="utf8") for n in FILES}
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as bundle:
        for host in HOSTS:
            files = {n: render(s, host) for n,s in sources.items()}
            pin = dict(version=version, api=1, host=host,
                       hashes={n:digest(b) for n,b in files.items()},
                       sources={n:digest(s.encode()) for n,s in sources.items()})
            for name,data in files.items():
                bundle.writestr(host+"/"+name, data)
            bundle.writestr(host+"/"+PIN, json.dumps(pin, indent=2))
    with target.open("xb") as stream:
        stream.write(buffer.getvalue())
    print(version, digest(target.read_bytes()))


def normalized(data):
    return data.replace(b"\r\n", b"\n")


def install(bundle, host, web, checksum, apply=False):
    if digest(bundle.read_bytes()) != checksum:
        raise ValueError("包校验失败")
    with ZipFile(bundle) as z:
        data = {n:z.read(host+"/"+n) for n in (*FILES,PIN)}
    pin = json.loads(data[PIN])
    if pin["host"] != host or pin["api"] != 1 or pin["hashes"] != {n:digest(data[n]) for n in FILES}:
        raise ValueError("资源或接口版本不匹配")
    if web.is_symlink() or getattr(web, "is_junction", lambda: False)():
        raise ValueError("需要普通 web 目录")
    for n in data:
        if (web/n).is_symlink():
            raise ValueError("目标文件为链接")
    before = {n:(web/n).read_bytes() for n in data if (web/n).exists()}
    previous = json.loads(before[PIN]) if PIN in before else None
    if previous and (previous["host"] != host or any(n not in before for n in FILES)):
        raise ValueError("目标端或已安装文件不匹配")
    expected = (previous or pin)["hashes"]
    for n in FILES:
        if n in before and digest(normalized(before[n])) != expected[n]:
            raise ValueError("发现本地变更，先核对 " + n)
    changes = [n for n in data if n not in before or normalized(before[n]) != data[n]]
    print(host, (previous or {}).get("version"), "->", pin["version"], changes)
    if not apply or not changes:
        return
    web.mkdir(parents=True, exist_ok=True)
    archive = web / ".visual-history"
    if archive.is_symlink() or getattr(archive, "is_junction", lambda: False)():
        raise ValueError("备份目录不能为链接")
    with tempfile.TemporaryDirectory(dir=web) as temp:
        stage = Path(temp)
        for n in changes:
            content = data[n]
            if n in FILES and n in before:
                archive.mkdir(exist_ok=True)
                backup = archive / digest(normalized(before[n]))
                if not backup.exists():
                    with backup.open("xb") as stream:
                        stream.write(before[n])
                restored = archive / digest(data[n])
                if restored.is_file():
                    content = restored.read_bytes()
                    if normalized(content) != data[n]:
                        raise ValueError("本机备份校验失败")
            (stage/n).write_bytes(content)
        written = []
        try:
            for n in changes:
                dest = web/n
                if (dest.read_bytes() if dest.exists() else None) != before.get(n):
                    raise ValueError("安装期间目标发生变化")
                os.replace(stage/n, dest)
                written.append(n)
        except Exception:
            for n in reversed(written):
                if n in before:
                    (web/n).write_bytes(before[n])
                else:
                    (web/n).unlink()
            raise


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(required=True)
    make = sub.add_parser("build")
    make.add_argument("version")
    make.add_argument("target", type=Path)
    make.set_defaults(func=build)
    put = sub.add_parser("install")
    put.add_argument("bundle", type=Path)
    put.add_argument("host", choices=HOSTS)
    put.add_argument("web", type=Path)
    put.add_argument("checksum")
    put.add_argument("--apply", action="store_true")
    put.set_defaults(func=install)
    args = vars(cli.parse_args())
    func = args.pop("func")
    func(**args)
