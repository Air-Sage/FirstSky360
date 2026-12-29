"""Rebuild the editable 06 hand in a clean directory on a Metal Mac.

Run this with the Python environment described in tools/env/hand06-macos.txt.
The two small inputs are tracked in git. No video, release or network required.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'film/work/hand06/stage'
NAME = 'FirstFlight_06_Hand'
INPUTS = {
    'work/model/hand1.npz': 'f868decf6971c54cf1ee70076f9dc7134cf9b1d9aa4f96488d6cddfa476e9a7b',
    'work/studio/sleeve.bin': 'b813ab3a8fcdf61f75c1f6e658ec2a8fc75c9c43e60fc91e5681f4454d88be13',
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(test, reason):
    if not test:
        raise ValueError(reason)


def prepare(temp):
    for rel, expected in INPUTS.items():
        src = STAGE / rel
        checked(src.is_file() and not src.is_symlink() and digest(src) == expected,
                'Input missing or modified: ' + rel)
        (temp / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, temp / rel)
    (temp / 'work/hand').mkdir()
    (temp / 'work/qa').mkdir()
    shutil.copytree(STAGE / 'src/hand06', temp / 'src/hand06',
                    ignore=shutil.ignore_patterns('__pycache__'))
    for filename in ['wardrobe.py', 'm_0base.metal', 'm_4body.metal']:
        shutil.copyfile(STAGE / 'src' / filename, temp / 'src' / filename)


def rebuild(temp, geometry_python):
    env = dict(os.environ)
    for var in ('PYTHONPATH', 'PYTHONOPTIMIZE', 'PYTHONHOME'):
        env.pop(var, None)

    def run(tool, *args):
        exe = geometry_python if tool in ('bake', 'atlas') else sys.executable
        command = [exe, '-Bu', 'src/hand06/' + tool + '.py', 'close', *args]
        subprocess.run(command, cwd=temp, check=True, env=env)

    run('bake')
    run('check_bank', '5')
    hand = temp / 'work/hand/close'
    result = json.loads((hand / 'qa.json').read_text())
    checked(result['tests'] == 726 and not result['self_intersections'], 'Pose validation failed')
    run('atlas', '4096')
    run('atlas', '4096', '--pbr')
    run('studio')
    run('validate_blend')
    run('mobile')
    blender = json.loads((temp / 'work/qa/blender.json').read_text())
    checked(blender['test_poses'] == 66 and blender['max_error_mm'] < .001, 'Blender pose drift')
    exports = temp / 'work/studio'
    glb = exports / (NAME + '.glb')
    original = json.loads((ROOT / 'archive/hands-06.json').read_text())['files']
    glb_ref = next(e['sha256'] for e in original if Path(e['path']).name == glb.name)
    recorded = json.loads((ROOT / 'archive/scene06.json').read_text())['scene']
    cache = {name: digest(hand / name) for name in ('hands.bin', 'opposition.bin', 'skin.bin')}
    matches = {k: v == recorded['assets/wardrobe/' + k]['sha256'] for k, v in cache.items()}
    return {
        'inputs': INPUTS,
        'vertices': result['vertices'], 'quads': result['quads'],
        'tests': result['tests'], 'self_intersections': result['self_intersections'],
        'blender': blender['blender'], 'maps': blender['maps'],
        'reloaded_poses': blender['test_poses'], 'max_error_mm': blender['max_error_mm'],
        'cache_sha256': cache, 'film_cache_identical': matches,
        'glb_sha256': digest(glb), 'glb_identical': digest(glb) == glb_ref,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='Keep both exports and the report in a new directory')
    parser.add_argument('--strict', action='store_true', help='Also require exact release hashes')
    parser.add_argument('--geometry-python', default=sys.executable,
                        help='Interpreter for shape and UV baking. Production used tools/env/render06-macos.txt')
    args = parser.parse_args()
    target = args.out.absolute() if args.out else None
    if target:
        checked(not target.exists() and not target.is_symlink() and target.parent.is_dir(),
                'Choose a new output directory under an existing folder.')
    for module in ('bpy', 'numpy', 'scipy'):
        checked(importlib.util.find_spec(module), 'Install ' + module + ' with tools/env/hand06-macos.txt')
    for program in ('clang++', 'ffmpeg'):
        checked(shutil.which(program), 'Missing ' + program)
    with tempfile.TemporaryDirectory(prefix='firstsky-hand-', dir=target.parent if target else None) as folder:
        temp = Path(folder)
        checked(shutil.disk_usage(temp).free > 512 * 2**20, 'At least 512 MiB free is needed')
        prepare(temp)
        exe = shutil.which(args.geometry_python)
        checked(exe, 'Geometry interpreter not found')
        report = rebuild(temp, os.path.abspath(exe))
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if args.strict:
            checked(all(report['film_cache_identical'].values()) and report['glb_identical'],
                    'Rebuilt data differs from the published version. Check Python, Metal and FFmpeg versions.')
        if target:
            target.mkdir()
            for ext in ('.blend', '.glb'):
                os.link(temp / 'work/studio' / (NAME + ext), target / (NAME + ext))
            with (target / 'rebuild.json').open('x') as out:
                json.dump(report, out, ensure_ascii=False, indent=2)
                out.write('\n')
            print('Created', target)


if __name__ == '__main__':
    main()
