"""
# @Author: Yullin
# @Date: 2026-12-14
# @Description: 只读核对已登记根下一层；可在本机跑，也可经 stdin 在 Linux 上跑
"""
from pathlib import Path
import platform
import subprocess


def inventory(config, remote=False):
    result = {}
    if remote and platform.system() == "Linux":
        result["gpu"] = subprocess.check_output([
            "nvidia-smi", "--query-gpu=name,memory.total,driver_version",
            "--format=csv,noheader"]).decode().strip().splitlines()
        result["cuda"] = str(Path("/usr/local/cuda").resolve()) if Path("/usr/local/cuda").exists() else ""
        result["toolkits"] = sorted(p.name for p in Path("/usr/local").glob("cuda-*"))
        result["python"] = platform.python_version()
    for key in ("datasets", "projects", "docs", "services", "models", "environments"):
        if key not in config:
            continue
        root = Path(config[key]["root"])
        if not root.is_dir():
            raise ValueError("根目录不可访问 " + str(root))
        paths = set(config[key]["paths"])
        for folder in config[key]["groups"]:
            if Path(folder).is_absolute() or ".." in Path(folder).parts:
                raise ValueError("无效目录范围")
            group = root / folder
            if group.is_dir():
                paths.update(p.relative_to(root).as_posix() for p in group.iterdir()
                             if not p.name.startswith(".") and (p.is_dir() or p.suffix in (".pt", ".onnx", ".sh")))
        entries = result[key] = {}
        for name in sorted(paths):
            p = root / name
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("无效相对路径")
            status = "目录" if p.is_dir() else "文件" if p.is_file() else "未找到"
            hints = []
            if status == "目录":
                markers = {
                    "datasets": ["A", "B", "images", "json", "jsons", "jsons-bbox", "labels", "label", "annotations", "TrainSet", "TestSet"],
                    "projects": ["0-Agent-demo", "0-QuickStart", "2-vllm", "train.py", "val.py", "predict.py", "test.py", "SKILL.md"],
                    "models": ["config.json", "model.safetensors.index.json", "model.safetensors"],
                    "environments": ["pyvenv.cfg", "conda-meta", "bin/python"],
                }
                hints = [k for k in markers.get(key, []) if (p / k).exists()]
                if key == "environments":
                    hints.extend(x.name for x in (p / "lib").glob("python3.*") if x.is_dir() and not x.is_symlink())
            entries[name] = [status, hints]
    return result
