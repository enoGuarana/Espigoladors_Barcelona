import csv
import io
import json
import math
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from domain import FIELDS, LEGACY_VALUES, validate_business

def validate(row):
    clean = {}
    for key, label, kind, options in FIELDS:
        value = row.get(key, '')
        value = LEGACY_VALUES.get(key, {}).get(value, value) if isinstance(value, str) else value
        try:
            if kind == 'number':
                value = float(value)
                if not math.isfinite(value) or not options[0] <= value <= options[1]:
                    raise ValueError()
            elif kind == 'date':
                value = date.fromisoformat(str(value)).isoformat()
            else:
                value = str(value).strip()
                if not value or len(value) > 200 or (kind == 'select' and value not in options):
                    raise ValueError()
        except (ValueError, TypeError):
            raise ValueError(f'{label}: invalid value.') from None
        clean[key] = value
    validate_business(clean)
    return clean

@contextmanager
def connection():
    path = Path(os.environ.get('APP_DB', Path(__file__).parent / 'data' / 'operations.sqlite3'))
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=15)
    try:
        con.execute('CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at TEXT NOT NULL)')
        con.execute('CREATE TABLE IF NOT EXISTS images (record_id TEXT, role TEXT, content BLOB NOT NULL, PRIMARY KEY(record_id,role))')
        with con:
            yield con
    finally:
        con.close()

def records():
    with connection() as con:
        return [dict(validate(json.loads(payload)), id=key, updated_at=stamp) for key, payload, stamp in con.execute('SELECT id,payload,updated_at FROM records ORDER BY updated_at DESC,id')]

def save_batch(items, replace=False):
    checked = [(key, validate(row)) for key, row in items]
    count = 0
    with connection() as con:
        for key, row in checked:
            sql = ('INSERT OR REPLACE' if replace else 'INSERT OR IGNORE') + ' INTO records VALUES (?,?,?)'
            count += con.execute(sql, (key, json.dumps(row, ensure_ascii=False), datetime.now(timezone.utc).isoformat())).rowcount
    return count

def save_image(record_id, role, content):
    from PIL import Image, ImageOps
    if role not in ('original', 'result') or len(content) > 8 * 1024 * 1024:
        raise ValueError('Invalid image or file larger than 8 MB.')
    try:
        with Image.open(io.BytesIO(content)) as source:
            if source.width * source.height > 20_000_000:
                raise ValueError('Image exceeds 20 megapixels.')
            image = ImageOps.exif_transpose(source).convert('RGB')
            image.thumbnail((1600, 1600))
            output = io.BytesIO()
            image.save(output, format='JPEG', quality=90)
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError('Upload a valid image file.') from exc
    with connection() as con:
        if not con.execute('SELECT 1 FROM records WHERE id=?', (record_id,)).fetchone():
            raise ValueError('Activity not found.')
        con.execute('INSERT OR REPLACE INTO images VALUES (?,?,?)', (record_id, role, output.getvalue()))

def get_image(record_id, role):
    with connection() as con:
        row = con.execute('SELECT content FROM images WHERE record_id=? AND role=?', (record_id, role)).fetchone()
        if row is None and role == 'result':
            row = con.execute('SELECT content FROM images WHERE record_id=? AND role=?', (record_id, 'resultado')).fetchone()
        return row[0] if row else None

def export_csv(rows):
    output = io.StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=[f[0] for f in FIELDS])
    writer.writeheader()
    for row in rows:
        values = {}
        for key, _, _, _ in FIELDS:
            value = row[key]
            if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
                value = "'" + value
            values[key] = value
        writer.writerow(values)
    return output.getvalue().encode('utf-8-sig')
