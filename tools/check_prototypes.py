"""Validate the historical source snapshots without writing extracted files."""
from pathlib import Path
import json
import zipfile

from releases import checkpath, dig, matches, require, sha


def verify():
    menu = json.loads(checkpath('archive/prototypes/contents.json').read_text())
    indexed = {e['path']: e for e in matches('prototypes-01', [])}
    bundles = menu['packages']
    require(menu['version'] == 1 and len(bundles) == len(indexed) == 4, 'Unexpected package count')
    require(set(indexed) == {z['path'] for z in bundles}, 'Package names differ')
    seen = set()
    for pack in bundles:
        archive = checkpath(pack['path'])
        entry = indexed[str(archive)]
        require(archive.is_file(), '请先恢复 prototypes-01 文件包 ' + str(archive))
        require(entry['bytes'] == pack['bytes'] == archive.stat().st_size, archive)
        require(entry['sha256'] == pack['sha256'] == sha(archive), archive)
        members = pack['files']
        with zipfile.ZipFile(archive) as z:
            require(z.namelist() == [item['path'] for item in members], archive)
            for item, info in zip(members, z.infolist()):
                name = item['path']
                p = Path(name)
                require(str(p) == name and name.startswith('film/work/'), name)
                require('\\' not in name and all(not d.startswith('.') for d in p.parts), name)
                require(name not in seen and info.external_attr >> 16 == 0o100644, name)
                require(0 < info.file_size == item['bytes'] <= 480 * 1024, name)
                require(dig(z.read(info)) == item['sha256'], name)
                seen.add(name)
        print(f'{archive.name}  {len(members)} 项')
    print(f'校验通过，共 {len(seen)} 个历史源文件。')


if __name__ == '__main__':
    try:
        verify()
    except (ValueError, OSError, zipfile.BadZipFile) as error:
        raise SystemExit(str(error))
