#!/usr/bin/env python3
"""logq — query a big log through SQLite instead of dumping it into context.

usage: python logq.py <logfile> errors             grouped ERROR/WARN summary (repeats collapsed)
       python logq.py <logfile> around <line> [w]  lines within w (default 5) of a line number
       python logq.py <logfile> grep <pattern>     matching lines only (cap 40)

Works on any text log. Levels are detected by keyword; numbers are normalized
to '#' so repeated messages (different timestamps/ids) group together.
The SQLite db is created next to the log on first use and reused after.
"""
import sqlite3, sys, os, re


def level_of(line):
    if re.search(r"\b(ERROR|FATAL|CRITICAL)\b|Exception|Traceback", line, re.I):
        return "ERROR"
    if re.search(r"\bWARN(ING)?\b", line, re.I):
        return "WARN"
    return "INFO"


def norm(line):  # collapse numbers/ids so repeats group together
    return re.sub(r"\d+", "#", line.strip())[:110]


def ingest(log, db):
    if os.path.exists(db) and os.path.getmtime(db) >= os.path.getmtime(log):
        return
    if os.path.exists(db):
        os.remove(db)
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE log(n INTEGER PRIMARY KEY, level TEXT, line TEXT, norm TEXT)")
    with open(log, errors="replace") as f:
        con.executemany(
            "INSERT INTO log VALUES (?,?,?,?)",
            ((n, level_of(l), l.rstrip()[:400], norm(l)) for n, l in enumerate(f, 1)),
        )
    con.commit()


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return
    log, cmd = sys.argv[1], sys.argv[2]
    db = log + ".db"
    ingest(log, db)
    con = sqlite3.connect(db)
    if cmd == "errors":
        for lvl, nrm, cnt, first, last in con.execute(
            "SELECT level, norm, COUNT(*), MIN(n), MAX(n) FROM log "
            "WHERE level IN ('ERROR','WARN') GROUP BY level, norm "
            "ORDER BY COUNT(*) DESC LIMIT 25"
        ):
            print(f"[{lvl}] x{cnt} (lines {first}-{last}): {nrm}")
    elif cmd == "around":
        n = int(sys.argv[3])
        w = int(sys.argv[4]) if len(sys.argv) > 4 else 5
        for row in con.execute("SELECT n, line FROM log WHERE n BETWEEN ? AND ?", (n - w, n + w)):
            print("%6d  %s" % row)
    elif cmd == "grep":
        rows = list(con.execute("SELECT n, line FROM log WHERE line LIKE ? LIMIT 40", (f"%{sys.argv[3]}%",)))
        for row in rows:
            print("%6d  %s" % row)
        print(f"({len(rows)} shown, cap 40)")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
