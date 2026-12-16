"""Resource bounds around the unchanged v0.5.2 engine."""
import csv
import io
import math
import tempfile
from pathlib import Path

import numpy as np
from powercatordanova.core import load_counts, analyze
from powercatordanova.validation import validate_design

MAX_BYTES = 250_000
MAX_CELLS = 2_000
MAX_WORK = 20_000_000
MAX_ITERATIONS = 50_000
MAX_OBSERVATIONS = 10_000_000

def load_cloud_counts(raw):
    """Check allocation sizes before calling the original desktop parser."""
    if not raw or len(raw)>MAX_BYTES:
        raise ValueError("Choose a nonempty TXT/CSV file up to 250 KB.")
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        text=raw.decode("utf-16")
    else:
        try: text=raw.decode("utf-8-sig")
        except UnicodeDecodeError: text=raw.decode("cp1252")
    lines=[s.strip() for s in text.splitlines() if s.strip()]
    if len(lines)<2: raise ValueError("The frequency table needs a header and data.")
    headers=lines[0].split(",")
    if len(headers) not in (3,4): raise ValueError("Expected three or four comma-separated columns.")
    levels=[set() for _ in headers[:-1]]
    total=0
    for row_no,row in enumerate(lines[1:],2):
        parts=[x.strip() for x in row.split(",")]
        if len(parts)!=len(headers):
            raise ValueError(f"Line {row_no}: wrong number of columns.")
        if any(not v for v in parts[:-1]):
            raise ValueError(f"Line {row_no}: empty factor/category label.")
        v=float(parts[-1])
        if not math.isfinite(v) or not 0<=v<=MAX_OBSERVATIONS or v!=int(v):
            raise ValueError(f"Line {row_no}: expected nonnegative integer frequency within cloud bounds.")
        total+=int(v)
        for level,key in zip(levels,parts[:-1]):level.add(key)
        if total>MAX_OBSERVATIONS or math.prod(map(len,levels))>MAX_CELLS or row_no>MAX_CELLS+1:
            raise ValueError("Table exceeds 2,000 design cells or 10 million observations.")
    # Original parser takes a path. Normalize encoding and delete the transient file.
    with tempfile.TemporaryDirectory(prefix="powercat-") as tmp:
        path=Path(tmp)/"counts.txt"
        path.write_text(text,encoding="utf-8")
        return load_counts(path)

def max_iterations(design):
    return min(MAX_ITERATIONS,MAX_WORK//int(np.prod(design.shape)))

def run_cloud(design, mode, alpha, w, iterations, seed, progress=None):
    pre=validate_design(design,mode)
    if not pre.ready: raise ValueError("; ".join(pre.errors))
    if int(np.prod(design.shape))>MAX_CELLS or int(design.counts.sum())>MAX_OBSERVATIONS:
        raise ValueError("Design exceeds cloud limits.")
    if not 100<=iterations<=max_iterations(design):
        raise ValueError(f"Choose 100–{max_iterations(design):,} iterations for this design.")
    if not math.isfinite(alpha) or not math.isfinite(w) or not 0<alpha<1 or not 0<=w<=100 or not 0<=seed<=2**32-1:
        raise ValueError("Invalid alpha, effect size or seed.")
    # Preserve the original batch size/seed behavior.
    return analyze(design,mode,alpha,w,iterations,seed,progress=progress)

def result_rows(result):
    return [{"Component":key,"Variation":v.get("variation") if v else None,
             "df":v.get("df") if v else None,"SI":v.get("si") if v else None,
             "p-value":result.p_values.get(key),"Critical SI":result.critical.get(key),
             "Power":result.power.get(key)} for key,v in result.observed.items()]

def result_csv(result):
    rows=result_rows(result)
    for row in rows:
        row.update({"Type":result.mode,"Iterations":result.iterations,"Seed":result.seed,
                    "Alpha":result.alpha,"w":result.w,"Status":"Research preview - inference not fully validated"})
    f=io.StringIO(newline="")
    writer=csv.DictWriter(f,fieldnames=list(rows[0]))
    writer.writeheader();writer.writerows(rows)
    return f.getvalue().encode("utf-8-sig")
