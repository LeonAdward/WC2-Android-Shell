from hashlib import sha256
from zipfile import ZIP_DEFLATED

def write_backup(base, dest):
    digest = sha256()
    names = sorted(k for k in base.namelist() if k.startswith('assets/') and k.endswith('.json'))
    assert len(names) == 682
    for name in names:
        data = base.read(name)
        backup = 'assets/backup69/' + name[7:-5] + '.dat'
        digest.update(backup.encode() + b'\0' + sha256(data).digest())
        dest.writestr(backup, data, ZIP_DEFLATED)
    return digest.hexdigest()
