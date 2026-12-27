# Copyright 2026 The ple-harness authors. Apache-2.0.
"""Bounded, read-only structural inspection of confirmed agent-written paths.

No task IDs, expected answers, graders, references, filesystem enumeration, or
network. File-format sanity is *not* engineering correctness. Only paths from
the agent's own confirmed write/edit history are considered; outputs created by
other tools may be absent. Paths are never passed as executable shell text.
"""
import json
import posixpath
import shlex

MAX_PATHS = 16
MAX_PATH_CHARS = 512
MAX_OUTPUT_CHARS = 14000
# The following program runs inside the ordinary allowed task container.
# It never executes an artifact, decompresses a ZIP member, or modifies a file.
CHECKER = r'''
import ast,csv,io,json,os,stat,sys,zipfile
from pathlib import Path
MAX_READ=1024*1024
MAX_ZIP=32*1024*1024
def result(p,status,detail):
    return {"path":p,"status":status,"detail":detail}
def nonfinite(_):
    raise ValueError("non-finite JSON constant")
def inspect(p):
    try: st=os.lstat(p)
    except FileNotFoundError: return result(p,"review","missing since confirmed write")
    except OSError: return result(p,"unknown","stat failed")
    if not stat.S_ISREG(st.st_mode): return result(p,"unknown","not a regular file; not followed")
    if st.st_size==0: return result(p,"review","empty file; verify intended")
    ext=Path(p).suffix.lower()
    try:
        if ext in {".zip",".xlsx",".docx",".pptx"}:
            if st.st_size>MAX_ZIP: return result(p,"unknown","archive beyond safe inspection size")
            with zipfile.ZipFile(p) as z:
                entries=z.infolist()
                if len(entries)>10000: return result(p,"unknown","archive has too many entries")
                names=set(i.filename for i in entries)
                required={".xlsx":{"[Content_Types].xml","xl/workbook.xml"},
                          ".docx":{"[Content_Types].xml","word/document.xml"},
                          ".pptx":{"[Content_Types].xml","ppt/presentation.xml"}}.get(ext,set())
                if not required<=names: return result(p,"review","expected standard package entries absent")
                if not entries: return result(p,"review","empty archive")
            return result(p,"basic_ok","ZIP directory/package structure only; no member content or engineering validation")
        if ext in {".py",".json",".csv",".tsv"} and st.st_size<=MAX_READ:
            with open(p,"r",encoding="utf-8-sig",errors="strict",newline="") as f:
                text=f.read(MAX_READ+1)
            if len(text)>MAX_READ: return result(p,"unknown","read limit reached")
            if ext==".py": ast.parse(text)
            elif ext==".json": json.loads(text,parse_constant=nonfinite)
            else:
                rows=csv.reader(io.StringIO(text),delimiter="\t" if ext==".tsv" else ",",strict=True)
                if next(rows,None) is None: return result(p,"review","no delimited rows")
                for _ in rows: pass
            return result(p,"basic_ok","parsed common text format; values and requirements not checked")
        if ext in {".pdf",".ifc"}:
            with open(p,"rb") as f:
                h=f.read(1024); f.seek(max(0,st.st_size-4096)); tail=f.read(4096)
            if ext==".pdf" and (b"%PDF-" not in h[:1024] or b"%%EOF" not in tail):
                return result(p,"review","PDF header or EOF marker missing")
            if ext==".ifc" and (b"ISO-10303-21;" not in h or b"END-ISO-10303-21;" not in tail):
                return result(p,"review","IFC STEP boundary marker missing")
            return result(p,"basic_ok","boundary markers only; actual format and engineering semantics not verified")
        return result(p,"unknown","nonempty regular file; format not inspected")
    except (ValueError,SyntaxError,UnicodeError,csv.Error,zipfile.BadZipFile):
        return result(p,"review","common-format parser rejected file")
    except (OSError,RuntimeError,MemoryError,NotImplementedError):
        return result(p,"unknown","inspection could not complete")
paths=json.loads(sys.argv[1])
print(json.dumps([inspect(p) for p in paths],ensure_ascii=True,separators=(",",":")))
'''
def select_paths(written,plan_path):
    """Prioritize recent confirmed path operations; exclude the plan file."""
    plan=posixpath.normpath(plan_path)
    paths=[]
    for raw in reversed(tuple(written)):
        if not isinstance(raw,str) or not raw.startswith("/") or len(raw)>MAX_PATH_CHARS:
            continue
        p=posixpath.normpath(raw)
        if p!=plan and p not in paths: paths.append(p)
    return paths[:MAX_PATHS],max(0,len(paths)-MAX_PATHS)
def command(paths):
    if not paths or len(paths)>MAX_PATHS: raise ValueError("bounded path set required")
    return "python3 -c "+shlex.quote(CHECKER)+" "+shlex.quote(json.dumps(paths,ensure_ascii=True))
def summarize(reply,paths,omitted=0):
    if not isinstance(reply,dict) or reply.get("exit_code")!=0 or reply.get("timed_out"):
        return "Read-only artifact audit unavailable; verify files with tools."
    raw=reply.get("output")
    if not isinstance(raw,str) or len(raw)>MAX_OUTPUT_CHARS:
        return "Read-only artifact audit output unavailable or too large; verify files with tools."
    try: rows=json.loads(raw)
    except (TypeError,ValueError): return "Read-only artifact audit returned invalid output; verify files with tools."
    if not isinstance(rows,list) or len(rows)!=len(paths):
        return "Read-only artifact audit identity mismatch; verify files with tools."
    text=["Read-only audit of confirmed write/edit paths (not a complete deliverable inventory or engineering validation):"]
    for p,row in zip(paths,rows):
        if (not isinstance(row,dict) or row.get("path")!=p or row.get("status") not in {"review","basic_ok","unknown"}
            or not isinstance(row.get("detail"),str) or len(row["detail"])>180):
            return "Read-only artifact audit identity mismatch; verify files with tools."
        text.append(f"- {json.dumps(p)}: {row['status']} — {row['detail']}")
    if omitted: text.append(f"- {omitted} additional confirmed paths not inspected due to bound.")
    text.append("Investigate review flags, use actual engineering checks, and explicitly check deliverables produced by other tools. Do not equate basic_ok with correctness.")
    return "\n".join(text)
