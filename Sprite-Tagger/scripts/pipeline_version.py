"""Show one archived 95 PC model version, and rerun the latest sheets.

    python3 Sprite-Tagger/scripts/pipeline_version.py --list
    python3 Sprite-Tagger/scripts/pipeline_version.py --version v08-landmark-skel
    python3 Sprite-Tagger/scripts/pipeline_version.py --version v08-landmark-skel --run

Older versions do not rerun from this worktree. Their scripts were replaced by
later rounds. The config names the commit to check out. A mesh file that was
never committed is marked not recorded in that version's models folder.
"""
import argparse
import json
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARCH = os.path.join(ROOT, 'docs', 'model_pipeline', 'iterations')


def versions():
    names = []
    if not os.path.isdir(ARCH):
        return names
    for name in sorted(os.listdir(ARCH)):
        path = os.path.join(ARCH, name, 'config', 'version.json')
        if os.path.isfile(path):
            names.append(name)
    return names


def load(name):
    path = os.path.join(ARCH, name, 'config', 'version.json')
    if not os.path.isfile(path):
        raise SystemExit('no config for %s. Known versions: %s' % (name, ', '.join(versions())))
    return json.load(open(path))


def main():
    p = argparse.ArgumentParser(description='Look up one archived model version.')
    p.add_argument('--list', action='store_true')
    p.add_argument('--version')
    p.add_argument('--run', action='store_true', help='rerun the version, when this worktree still can')
    args = p.parse_args()
    if args.list or not args.version:
        for name in versions():
            print(name)
        return
    cfg = load(args.version)
    print(json.dumps(cfg, indent=1))
    if not args.run:
        return
    cmd = cfg.get('rerun')
    if not cmd:
        print('not recorded as a command that still runs here. Check out %s.' % cfg.get('commit'))
        return
    # only the script named in this version's config, in this repo
    script = os.path.join(ROOT, cmd)
    if not os.path.isfile(script):
        raise SystemExit('missing %s' % script)
    sys.argv = [script]
    runpy.run_path(script, run_name='__main__')


if __name__ == '__main__':
    main()
