"""
# @Author: Yullin
# @Date: 2026-12-14
# @Description: 按一台主机刷新 map.json；远端走 rssh.ps1，失败保留旧地图
"""
from datetime import date
from pathlib import Path
import json
import re
import subprocess

from engine import map_inventory

RSSH = Path(__file__).resolve().parent.parent / ".cursor" / "skills" / "tool-remote_link" / "util" / "rssh.ps1"


def _config_from_map(data):
    config = {}
    for key, groups in data.get("scan_groups", {}).items():
        base = {
            "datasets": "data", "projects": "project", "models": "models",
            "docs": "docs", "services": "project", "environments": "environment",
        }[key]
        directory = data.get(base + "_root") or data[base + "_roots"][0]
        config[key] = dict(root=directory, groups=groups, paths=[i["path"] for i in data.get(key, [])])
    return config


def _remote_inventory(root, target, config):
    if not RSSH.is_file():
        raise ValueError("找不到 rssh.ps1，不能裸 ssh")
    payload = Path(map_inventory.__file__).read_text(encoding="utf-8-sig")
    payload += "\nprint(json.dumps(inventory(" + json.dumps(config) + ", remote=True)))\n"
    tmp_dir = root / ".tmp"
    tmp_dir.mkdir(exist_ok=True)
    script = tmp_dir / "map-refresh-remote.sh"
    body = "#!/bin/bash\npython3 -B - <<'PY'\n" + payload + "PY\n"
    script.write_text(body, encoding="utf-8", newline="\n")
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-File", str(RSSH),
             "-HostId", target, "-Script", str(script),
             "-TimeoutSec", "90", "-Retries", "1"],
            capture_output=True, text=True, timeout=120, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("远程核对失败，保留旧地图") from exc
    if result.returncode != 0:
        raise ValueError("远程核对失败，保留旧地图")
    text = (result.stdout or "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("远程核对失败，保留旧地图")
    return json.loads(text[start:end + 1])


def refresh(root, name):
    if not name or not re.fullmatch(r"local|[0-9]+(?:\.[0-9]+){3}", name):
        raise ValueError("指定 local 或已登记的 IP")
    path = root / "workarea" / ("env-" + name) / "map.json"
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    config = _config_from_map(data)
    if name == "local":
        if not config:
            raise ValueError("请先在地图登记 scan_groups")
        report = map_inventory.inventory(config)
    else:
        target = data["connection"]["ssh"]
        if data["host"] != name or not re.fullmatch(r"[\w.-]+@" + re.escape(name), target):
            raise ValueError("SSH 与地图主机不一致")
        report = _remote_inventory(root, target, config)
    for key in config:
        existing = {item["path"]: item for item in data.get(key, [])}
        items = []
        for p, (status, hints) in report.pop(key).items():
            item = existing.get(p, {"path": p, "sources": ["cursor"]})
            item.update(status=status, markers=hints)
            items.append(item)
        data[key] = items
    data["runtime"] = report
    data["indexed_on"] = date.today().isoformat()
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    temp.replace(path)
