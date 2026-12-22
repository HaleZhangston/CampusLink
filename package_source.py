"""Assemble a source-only archive from an explicit allowlist."""
from pathlib import Path
import hashlib
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent
FILES="""extras.py test_extras.py docs/home.png docs/demo.gif docs/COMPATIBILITY.md .github/ISSUE_TEMPLATE/bug.md .github/ISSUE_TEMPLATE/feature.md history_report.py test_history.py lifecycle.py test_lifecycle.py setup.iss release.ps1 CHANGELOG.md .gitattributes .gitignore .github/workflows/windows.yml README.md SECURITY.md CONTRIBUTING.md
app-icon.ico build.ps1 deep_check.py enable_radio.py engine.py index.html insights.py
login.js main.py monitor.html monitor.js network_check.py requirements-lock.txt
requirements.txt test_engine.py test_insights.py test_release.py test_stability.py traffic.py verify.py
package_source.py notices.py hooks/hook-pystray.py THIRD_PARTY_NOTICES.md""".split()

def package():
    out=ROOT/'release'
    out.mkdir(exist_ok=True)
    files=FILES+(['LICENSE'] if (ROOT/'LICENSE').is_file() else [])
    from notices import verify
    verify()
    files.extend(str(f.relative_to(ROOT)).replace(chr(92),'/') for f in sorted((ROOT/'licenses').rglob('*')) if f.is_file())
    target=out/'CampusLink-source.zip'
    with ZipFile(target,'w',compression=ZIP_DEFLATED) as archive:
        for name in files:
            file=ROOT/name
            if file.is_symlink() or not file.resolve().is_relative_to(ROOT):
                raise ValueError(name)
            archive.write(file,'CampusLink/'+name)
    with ZipFile(target) as archive:
        if archive.testzip() or len(archive.namelist())!=len(files): raise RuntimeError('Archive verification failed')
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix('.sha256').write_text(f'{digest}  {target.name}\n',encoding='ascii')
    print(len(files),'files verified',digest)

if __name__=='__main__': package()

