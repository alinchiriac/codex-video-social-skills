#!/usr/bin/env python3
"""Install either or both portable skills, preserving existing installations."""
import argparse
import os
from pathlib import Path
import shutil

SKILLS=('video-editor','metricool-publish')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--destination',type=Path,help='Skills directory, not an individual skill folder')
    p.add_argument('--skill',action='append',choices=SKILLS,help='Install only selected skill(s); default: both')
    p.add_argument('--link',action='store_true',help='Use source symlinks for development')
    args=p.parse_args()
    root=(args.destination or Path(os.environ.get('CODEX_HOME',str(Path.home()/'.codex')))/'skills').expanduser().resolve()
    sources=Path(__file__).resolve().parent/'skills';choices=list(dict.fromkeys(args.skill or SKILLS))
    for name in choices:
        target=root/name
        if target.exists() or target.is_symlink():
            if target.is_symlink() and target.resolve()==(sources/name).resolve():continue
            p.error(f'{target} already exists; inspect it before replacing it. Use --skill to install another skill separately.')
    root.mkdir(parents=True,exist_ok=True)
    for name in choices:
        source=sources/name;target=root/name
        if target.is_symlink() and target.resolve()==source.resolve():
            print(f'Already linked: {target}');continue
        if args.link:target.symlink_to(source,target_is_directory=True)
        else:shutil.copytree(source,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        print(f'Installed: {target}')


if __name__=='__main__':main()
