"""Write release.toml and index.toml for the root image in DIRECTORY, with account USER (Orchard's schema 2)."""
import hashlib
import json
from pathlib import Path
import sys
import time

directory = Path(sys.argv[1])
user = sys.argv[2]


def receipt(path):
    return {'file': path.name, 'bytes': path.stat().st_size,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def table(name, row):
    return f'\n[{name}]\n' + ''.join(f'{k} = {json.dumps(v)}\n' for k, v in row.items())


root = json.loads((directory / 'root-image.json').read_text())
root_map = root.pop('map')
release = directory / 'release.toml'
release.write_text(
    'schema = 2\nkind = "orchard.install"\ndistro = "lix"\nname = "lix"\n'
    f'version = "{time.strftime("%Y%m%d.%H%M")}"\narchitecture = "aarch64"\n'
    + table('install', {'default_root': '/lix', 'base': 'apk', 'ready': '/run/orchard-ready',
                        'minimum_bytes': 4_000_000_000, 'recommended_bytes': 8_000_000_000})
    + table('install.account', {'user': user, 'password': True, 'pin': False, 'passwordless_sudo': False})
    + table('root', root) + table('root.map', root_map) + table('logo', receipt(directory / 'logo.bin')))
(directory / 'index.toml').write_text(
    'schema = 2\nkind = "orchard.index"\ndistro = "lix"\n' + table('release', receipt(release)))
