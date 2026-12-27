"""Local portfolio demo. No real payment processing or private data."""
import csv, io, json, os, random, sqlite3
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from .engine import Record, reconcile

DB = Path(os.getenv("RECON_DB", "data/demo.sqlite3"))
STATIC = Path(__file__).parent / "static"
@contextmanager
def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def init():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS reconciliation(id TEXT PRIMARY KEY, reference TEXT, currency TEXT,
        expected INTEGER, received INTEGER, variance INTEGER, status TEXT, payment_ids TEXT,
        review TEXT DEFAULT 'open', note TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, event_at TEXT,
        record_id TEXT, action TEXT, note TEXT);
        """)
        if con.execute("SELECT COUNT(*) FROM reconciliation").fetchone()[0]: return
        rng = random.Random(42)
        invoices, payments = [], []
        for i in range(1, 181):
            ref = f"INV-{i:04}"
            amt = rng.randrange(12000, 1500000)
            invoices.append(Record(ref,ref,"USD",amt))
            kind = rng.choices(["match","under","over","none"], [78,12,5,5])[0]
            if kind == "none": continue
            paid = amt if kind == "match" else amt - rng.randrange(100, min(amt, 10000)) if kind == "under" else amt + rng.randrange(100, 9000)
            if i%5==0:
                payments.extend([Record(f"P-{i}-A", ref, "USD", paid//2),Record(f"P-{i}-B",ref,"USD",paid-paid//2)])
            else: payments.append(Record(f"P-{i}",ref,"USD",paid))
        for i in range(1,6):
            payments.append(Record(f"PX-{i}",f"UNKNOWN-{i}","USD",rng.randrange(5000,40000)))
        for row in reconcile(invoices,payments):
            con.execute("INSERT INTO reconciliation(id,reference,currency,expected,received,variance,status,payment_ids,review) VALUES(?,?,?,?,?,?,?,?,?)",
                (row["id"],row["reference"],row["currency"],row["expected"],row["received"],row["variance"],row["status"],json.dumps(row["payment_ids"]),"not_required" if row["status"]=="matched" else "open"))

@asynccontextmanager
async def lifespan(app):
    init()
    yield
app=FastAPI(title="ClearLedger | Finance Reconciliation Demo",version="1.0.0",lifespan=lifespan)
@app.get("/",include_in_schema=False)
def home(): return FileResponse(STATIC/"index.html")

@app.get("/api/records")
def records():
    with db() as con:
        return [dict(r) | {"payment_ids":json.loads(r["payment_ids"])} for r in con.execute("SELECT * FROM reconciliation ORDER BY ABS(variance) DESC,id")]

@app.get("/api/summary")
def summary():
    rows=records()
    return {"records":len(rows),"matched":sum(r["status"]=="matched" for r in rows),
            "expected":sum(r["expected"] for r in rows),"received":sum(r["received"] for r in rows),
            "open":sum(r["review"]=="open" for r in rows),
            "open_exposure":sum(abs(r["variance"]) for r in rows if r["review"]=="open"),
            "statuses":{s:sum(r["status"]==s for r in rows) for s in ("matched","underpaid","overpaid","unpaid","unmatched")}}

class Review(BaseModel):
    note: str=Field(min_length=3,max_length=500)

@app.post("/api/records/{record_id}/review")
def review(record_id:str, payload:Review):
    note=payload.note.strip()
    if len(note)<3: raise HTTPException(422,"Provide a review note")
    with db() as con:
        r=con.execute("SELECT review FROM reconciliation WHERE id=?",(record_id,)).fetchone()
        if not r: raise HTTPException(404,"Record not found")
        changed=con.execute("UPDATE reconciliation SET review='reviewed',note=? WHERE id=? AND review='open'",(note,record_id)).rowcount
        if not changed: raise HTTPException(409,"Only open exceptions can be reviewed")
        con.execute("INSERT INTO audit(event_at,record_id,action,note) VALUES(?,?,?,?)",
                    (datetime.now(timezone.utc).isoformat(),record_id,"reviewed",note))
    return {"status":"reviewed","record_id":record_id}

@app.get("/api/audit")
def audit():
    with db() as con: return [dict(r) for r in con.execute("SELECT * FROM audit ORDER BY id DESC")]

@app.get("/api/export")
def export():
    rows=records()
    f=io.StringIO()
    keys=["id","reference","currency","expected","received","variance","status","review","note"]
    writer=csv.DictWriter(f,fieldnames=keys,extrasaction="ignore");writer.writeheader()
    for r in rows:
        # Free-text review notes may start with spreadsheet formula characters.
        r["note"]="'"+r["note"] if r["note"].lstrip().startswith(("=","+","-","@")) else r["note"]
        writer.writerow(r)
    return StreamingResponse(iter([f.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=reconciliation_cents.csv"})
