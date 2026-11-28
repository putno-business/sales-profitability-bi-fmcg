"""
03_run_tests.py
---------------
Menjalankan data quality tests dari tests/schema.yml (generic tests ala dbt) dan tests/singular/*.sql.
Setiap test diterjemahkan menjadi query yang mengembalikan BARIS GAGAL. 0 baris = PASS.
Hasil: reports/data_test_results.csv. Exit code 1 jika ada test severity=error yang gagal.
"""
from pathlib import Path
import sqlite3
import sys
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "ncg_warehouse.db"


def q(v):
    return "'" + str(v).replace("'", "''") + "'"


def compile_test(model, column, test):
    name, args = (test, {}) if isinstance(test, str) else next(iter(test.items()))
    args = args or {}
    sev = args.get("severity", "error")
    if name == "unique":
        sql = f"SELECT {column} FROM {model} WHERE {column} IS NOT NULL GROUP BY {column} HAVING COUNT(*) > 1"
    elif name == "not_null":
        sql = f"SELECT * FROM {model} WHERE {column} IS NULL"
    elif name == "accepted_values":
        sql = f"SELECT * FROM {model} WHERE {column} NOT IN ({', '.join(q(v) for v in args['values'])})"
    elif name == "relationships":
        sql = (f"SELECT a.{column} FROM {model} a LEFT JOIN {args['to']} b ON a.{column} = b.{args['field']} "
               f"WHERE a.{column} IS NOT NULL AND b.{args['field']} IS NULL")
    elif name == "expression_is_true":
        sql = f"SELECT * FROM {model} WHERE NOT ({args['expression']})"
    elif name == "unique_combination_of_columns":
        cols = ", ".join(args["columns"])
        sql = f"SELECT {cols} FROM {model} GROUP BY {cols} HAVING COUNT(*) > 1"
    else:
        raise ValueError(f"unknown test {name}")
    label = f"{name}({model}{'.' + column if column else ''}{': ' + args.get('expression', '') if 'expression' in args else ''})"
    return label, sql, sev


spec = yaml.safe_load((ROOT / "tests" / "schema.yml").read_text())
tests = []
for m in spec["models"]:
    for t in m.get("tests", []):
        tests.append(compile_test(m["name"], None, t))
    for col in m.get("columns", []):
        for t in col.get("tests", []):
            tests.append(compile_test(m["name"], col["name"], t))
for f in sorted((ROOT / "tests" / "singular").glob("*.sql")):
    body = f.read_text()
    sev = "warn" if body.startswith("-- severity: warn") else "error"
    tests.append((f"singular({f.stem})", body, sev))

rows = []
with sqlite3.connect(DB) as con:
    for label, sql, sev in tests:
        n = con.execute(f"SELECT COUNT(*) FROM ({sql.rstrip().rstrip(';')})").fetchone()[0]
        status = "PASS" if n == 0 else ("WARN" if sev == "warn" else "FAIL")
        rows.append({"test": label, "severity": sev, "failing_rows": n, "status": status})
        print(f"  {status:4s}  {label}" + (f"  ({n} baris)" if n else ""))

res = pd.DataFrame(rows)
res.to_csv(ROOT / "reports" / "data_test_results.csv", index=False)
summary = res.status.value_counts().to_dict()
print(f"\n{len(res)} tests: {summary}")
sys.exit(1 if summary.get("FAIL") else 0)
