"""Validate the source notice inventory and install notices in an onedir build."""
from pathlib import Path
import hashlib, shutil, sys
ROOT=Path(__file__).resolve().parent
DIR=ROOT/'licenses'

def verify():
    readme=(ROOT/'README.md').read_text('utf8')
    for line in (ROOT/'requirements-lock.txt').read_text('utf8').splitlines():
        name,version=line.split('==')
        if not any(f'(licenses/{name}/)' in row and f'| {version} |' in row for row in readme.splitlines()):
            raise ValueError('Missing README entry: '+line)
        if not any(f.is_file() and f.stat().st_size for f in (DIR/name).iterdir()):
            raise ValueError('Missing notice: '+line)
    records=(DIR/'SHA256SUMS').read_text('utf8').splitlines()
    expected={line[66:]:line[:64] for line in records}
    actual={f.relative_to(DIR).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
            for f in DIR.rglob('*') if f.is_file() and f.name!='SHA256SUMS'}
    if expected!=actual: raise ValueError('Unexpected change in third-party notices')
    print('Verified licenses and notices:',len(actual))

def install():
    import importlib.metadata as md
    out=ROOT/'dist'/'CampusLink'
    internal=out/'_internal'
    for line in (ROOT/'requirements-lock.txt').read_text('utf8').splitlines():
        name,version=line.split('==')
        if md.version(name)!=version: raise ValueError('Unexpected version: '+name)
    src=Path(md.distribution('pystray').locate_file('pystray'))
    for name in ['__init__.py','_win32.py','_base.py','_util/win32.py','_util/__init__.py']:
        if (src/name).read_bytes()!=(internal/'pystray'/name).read_bytes():
            raise ValueError('pystray must remain replaceable')
    shutil.copytree(ROOT/'docs',out/'docs',dirs_exist_ok=True)
    shutil.copytree(DIR,out/'licenses',dirs_exist_ok=True)
    for name in ('requirements-lock.txt','requirements.txt','README.md','THIRD_PARTY_NOTICES.md','SECURITY.md','CONTRIBUTING.md','CHANGELOG.md','LICENSE'):
        if (ROOT/name).exists(): shutil.copy2(ROOT/name,out/name)

if __name__=='__main__':
    verify()
    if '--install' in sys.argv: install()
