#!/usr/bin/env python3
"""正本 skills/local-qa/runtime/qaloop/ を cloud-qa の runtime/qaloop/ へコピーする。--check は差分の有無だけを調べる。

Skillはディレクトリごと ~/.claude/skills などへコピーして単独で使えるよう、runtimeを同梱する。
編集するのは常に skills/local-qa/runtime/qaloop/ だけにし、このスクリプトで cloud-qa へ同期する。
"""
from __future__ import annotations

import argparse
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'skills' / 'local-qa' / 'runtime' / 'qaloop'
SKILLS = ('cloud-qa',)


def source_files() -> list[Path]:
    return sorted(p.relative_to(SOURCE) for p in SOURCE.rglob('*.py'))


def differences() -> list[str]:
    problems = []
    for skill in SKILLS:
        dest = ROOT / 'skills' / skill / 'runtime' / 'qaloop'
        wanted = set(source_files())
        present = {p.relative_to(dest) for p in dest.rglob('*.py')} if dest.exists() else set()
        for rel in sorted(wanted - present):
            problems.append(f'{skill}: {rel} がありません')
        for rel in sorted(present - wanted):
            problems.append(f'{skill}: {rel} は正本にありません')
        for rel in sorted(wanted & present):
            if not filecmp.cmp(SOURCE / rel, dest / rel, shallow=False):
                problems.append(f'{skill}: {rel} が正本と異なります')
    return problems


def sync() -> None:
    for skill in SKILLS:
        dest = ROOT / 'skills' / skill / 'runtime' / 'qaloop'
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        for rel in source_files():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SOURCE / rel, dest / rel)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--check', action='store_true', help='コピーせず、差分があれば終了コード1')
    a = p.parse_args()
    if a.check:
        problems = differences()
        for line in problems:
            print(line)
        print('同期済み' if not problems else 'python3 scripts/sync_runtime.py で同期してください')
        return 1 if problems else 0
    sync()
    print('skills/cloud-qa/runtime/qaloop を正本（local-qa）から更新しました')
    return 0


if __name__ == '__main__':
    sys.exit(main())
