from pathlib import Path
import json, subprocess, re
from datetime import date
from engine import map_inventory

def refresh(root, name):
    if not name or not re.fullmatch(r"local|[0-9]+(?:\.[0-9]+){3}", name):
        raise ValueError("指定 local 或已登记的 IP")
    path = root / "workarea" / ("env-" + name) / "map.json"
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    config = {}
    for key, groups in data.get("scan_groups", {}).items():
        base = {"datasets":"data","projects":"project","models":"models","docs":"docs",
                "services":"project","environments":"environment"}[key]
        directory = data.get(base+"_root") or data[base+"_roots"][0]
        config[key] = dict(root=directory, groups=groups, paths=[i["path"] for i in data.get(key, [])])
    if name == "local":
        if not config:
            raise ValueError("请先在地图登记 scan_groups")
        report = map_inventory.inventory(config)
    else:
        target = data["connection"]["ssh"]
        if data["host"] != name or not re.fullmatch(r"[\w.-]+@"+re.escape(name), target):
            raise ValueError("SSH 与地图主机不一致")
        script = Path(map_inventory.__file__).read_text(encoding="utf-8-sig")
        script += "\nprint(json.dumps(inventory(" + repr(config) + ", remote=True)))"
        try:
            result = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
                "-o", "ConnectTimeout=7", target, "python3 -B -"], input=script.encode(),
                stdout=subprocess.PIPE, timeout=45, check=True)
        except subprocess.SubprocessError as exc:
            raise ValueError("远程核对失败，保留旧地图") from exc
        report = json.loads(result.stdout)
    for key in config:
        existing = {item["path"]:item for item in data.get(key, [])}
        items = []
        for p, (status, hints) in report.pop(key).items():
            item = existing.get(p, {"path":p, "sources":["codex"]})
            item.update(status=status, markers=hints)
            items.append(item)
        data[key] = items
    data["runtime"] = report
    data["indexed_on"] = date.today().isoformat()
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    temp.replace(path)
