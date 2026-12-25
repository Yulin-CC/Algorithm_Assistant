"""
# @Author: Yullin
# @Date: 2026-12-17
# @Description: 只读列出个人偏好目录或指定章节，未启用时拒绝读取。
# @Command: py -3 engine/personal.py --section 文档习惯
"""
import argparse
from pathlib import Path
import re
import sys


def personal(root, section=None):
    marker = root / "workarea/personal.enabled"
    if not marker.is_file() or marker.read_text(encoding="utf8").strip() != "v1":
        raise ValueError("本端未启用个人中心")
    path = root.parent / "personal/habits.md"
    if path.resolve() != path.absolute() or not path.is_file():
        raise ValueError("个人偏好缺失或路径重定向")
    parts = re.split(r"^##[ \t]+(.+)$", path.read_text(encoding="utf-8-sig"), flags=re.M)
    titles = [name.strip() for name in parts[1::2]]
    if not titles or len(set(titles)) != len(titles):
        raise ValueError("偏好章节缺失或重名")
    if section is None:
        return "\n".join(titles)
    if section not in titles:
        raise ValueError("未找到指定章节")
    return "## " + section + "\n" + parts[2 + titles.index(section) * 2].strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--section", help="仅显示指定的二级标题及正文")
    args = parser.parse_args()
    if sys.platform == "win32" and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(personal(Path(__file__).resolve().parents[1], args.section))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
