import sqlite3
import sys

DB = 'db.sqlite3'

def main():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    print('manje_series table info:')
    rows = list(cur.execute("PRAGMA table_info('manje_series')"))
    for r in rows:
        print(r)
    conn.close()

if __name__ == '__main__':
    main()
