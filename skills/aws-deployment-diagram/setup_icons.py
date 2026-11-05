"""AWS Architecture Icons のパッケージから、この skill で使うアイコンを icons/ にコピーする。

アイコンは AWS の素材で再配布が認められていないため、リポジトリには含めていない。
各自で https://aws.amazon.com/architecture/icons/ からパッケージ（zip）をダウンロードし、このスクリプトで取り込む。

使い方:
    python3 setup_icons.py <パッケージの zip または展開したディレクトリ>

コピーするのは icons.json に載っているファイルだけ。パッケージの版によってファイル名が変わっていて
見つからないものがあれば一覧を表示する（そのアイコンを使う図はエラーになるので、icons.json を直す）。
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import zipfile

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_DIR = os.path.join(SKILL_DIR, "icons")


def wanted_files() -> set[str]:
    with open(os.path.join(SKILL_DIR, "icons.json"), encoding="utf-8") as f:
        icons = json.load(f)["icons"]
    names = set()
    for spec in icons.values():
        for k in ("file", "light", "dark"):
            if spec.get(k):
                names.add(spec[k])
    return names


def skip(path: str) -> bool:
    # macOS や Windows が付ける付随ファイルは使わない
    return "__MACOSX" in path or path.endswith(":Zone.Identifier") or os.path.basename(path).startswith("._")


def from_dir(src: str, names: set[str]) -> set[str]:
    found = set()
    for root, _, files in os.walk(src):
        for fn in files:
            path = os.path.join(root, fn)
            if fn in names and fn not in found and not skip(path):
                shutil.copyfile(path, os.path.join(ICON_DIR, fn))
                found.add(fn)
    return found


def from_zip(src: str, names: set[str]) -> set[str]:
    found = set()
    with zipfile.ZipFile(src) as z:
        for info in z.infolist():
            fn = os.path.basename(info.filename)
            if info.is_dir() or fn not in names or fn in found or skip(info.filename):
                continue
            with z.open(info) as r, open(os.path.join(ICON_DIR, fn), "wb") as w:
                shutil.copyfileobj(r, w)
            found.add(fn)
    return found


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = os.path.expanduser(sys.argv[1])
    names = wanted_files()
    os.makedirs(ICON_DIR, exist_ok=True)
    if os.path.isdir(src):
        found = from_dir(src, names)
    elif zipfile.is_zipfile(src):
        found = from_zip(src, names)
    else:
        sys.exit(f"パッケージが見つかりません: {src}")

    print(f"{len(found)} / {len(names)} 個のアイコンを {ICON_DIR} にコピーしました")
    missing = sorted(names - found)
    if missing:
        print("見つからなかったファイル（パッケージの版でファイル名が変わった可能性があります。icons.json を直してください）:")
        for fn in missing:
            print(f"  {fn}")
        sys.exit(1)


if __name__ == "__main__":
    main()
