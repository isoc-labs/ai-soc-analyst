"""Preserve a native PNG and its capture receipt before a session expires.
Private storage only. Byte checks do not authenticate the source or its claims.
"""
import argparse
import hashlib
import io
import json
import os
import re
import stat
import zipfile
from datetime import datetime
from pathlib import Path
from PIL import Image

NAMES = ('original.png', 'capture_receipt.json')


def check(data, receipt):
    # Accept the capture metadata object from the authorized source, not a preview.
    if not isinstance(receipt, dict):
        raise ValueError('Capture metadata must be an object')
    for key in ('id', 'site_id', 'source_url', 'captured_at', 'sha256'):
        if not isinstance(receipt.get(key), str) or not receipt[key].strip():
            raise ValueError('Missing capture metadata: ' + key)
    if not re.fullmatch(r'[a-f0-9]{64}', receipt['sha256']):
        raise ValueError('Invalid source SHA-256')
    when = datetime.fromisoformat(receipt['captured_at'].replace('Z', '+00:00'))
    if when.utcoffset() is None:
        raise ValueError('Capture time requires a timezone')
    if receipt.get('mime_type') != 'image/png':
        raise ValueError('Original PNG required')
    if type(receipt.get('bytes')) is not int or receipt['bytes'] != len(data):
        raise ValueError('Capture byte count mismatch')
    if hashlib.sha256(data).hexdigest() != receipt['sha256']:
        raise ValueError('Capture digest mismatch')
    with Image.open(io.BytesIO(data)) as image:
        if image.format != 'PNG' or image.size != (receipt.get('width'), receipt.get('height')):
            raise ValueError('Capture format or dimensions mismatch')
        image.verify()
    with Image.open(io.BytesIO(data)) as image:
        image.load()
    return receipt['sha256']


def verify(archive):
    with zipfile.ZipFile(archive) as z:
        if sorted(z.namelist()) != sorted(NAMES):
            raise ValueError('Unexpected or duplicate archive member')
        if z.testzip() is not None:
            raise ValueError('Archive integrity failure')
        receipt = json.loads(z.read(NAMES[1]))
        return check(z.read(NAMES[0]), receipt)


def pack(png, metadata, archive):
    png, metadata, archive = map(Path, (png, metadata, archive))
    data, raw = png.read_bytes(), metadata.read_bytes()
    expected = check(data, json.loads(raw))
    # Refuse to overwrite an existing evidence archive; use private permissions.
    fd = os.open(archive, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'wb') as output, zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, contents in zip(NAMES, (data, raw)):
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | 0o600) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, contents)
        if verify(archive) != expected:
            raise ValueError('Archive readback mismatch')
    except BaseException:
        archive.unlink()
        raise
    return expected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='command', required=True)
    c = commands.add_parser('pack')
    c.add_argument('png', type=Path)
    c.add_argument('metadata', type=Path)
    c.add_argument('archive', type=Path)
    v = commands.add_parser('verify')
    v.add_argument('archive', type=Path)
    a = p.parse_args()
    print(pack(a.png, a.metadata, a.archive) if a.command == 'pack' else verify(a.archive))


if __name__ == '__main__':
    main()
