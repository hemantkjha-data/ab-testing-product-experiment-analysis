#!/usr/bin/env python3
"""Load data/*.csv into SQLite (in-memory) and run sql/queries.sql. Stdlib only."""
import csv, sqlite3
from pathlib import Path
root = Path(__file__).resolve().parent.parent
con = sqlite3.connect(':memory:')
for cp in sorted((root / 'data').glob('*.csv')):
    with open(cp, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f)); fields = list(rows[0].keys())
    def typ(vals):
        vals = [v for v in vals if v != '']
        try:
            for v in vals: int(v)
            return 'INTEGER'
        except Exception:
            try:
                for v in vals: float(v)
                return 'REAL'
            except Exception: return 'TEXT'
    cols = {c: typ([r[c] for r in rows]) for c in fields}
    con.execute(f"CREATE TABLE {cp.stem} ({', '.join(c + ' ' + cols[c] for c in fields)})")
    for r in rows:
        con.execute(f"INSERT INTO {cp.stem} VALUES ({','.join('?' * len(fields))})",
                    [int(r[c]) if cols[c]=='INTEGER' else float(r[c]) if cols[c]=='REAL' else r[c] for c in fields])
sql = (root / 'sql' / 'queries.sql').read_text(encoding='utf-8')
queries = [q.strip() for q in sql.split(';') if q.strip()]
for i, q in enumerate(queries, 1):
    titles = [ln.strip('# ').strip() for ln in q.splitlines() if ln.strip().startswith('--')]
    print(f"\n=== Q{i}: {' '.join(titles)[:90] if titles else ''} ===")
    cur = con.execute(q)
    print(' | '.join(d[0] for d in cur.description))
    for row in cur.fetchall():
        print(' | '.join(str(x) for x in row))
