"""Instruction-grounded output checkpoint, not a grader or engineering validator.

Only declared task paths; no benchmark metadata, enumeration, or mutation.
An agent declaration is not proof it has identified all instructions correctly.
"""
import json
import math
import posixpath
import shlex
from artifact_audit import parse_manifest, PROTECTED_PREFIXES

MODES = ("files", "message_only", "nonfile")
MAX_PATHS = 32
MAX_BYTES = 64 * 1024
PROBE = r'''
import hashlib,json,os,stat,sys
paths=json.loads(sys.argv[1]); protected=json.loads(sys.argv[2])
rows=[]
for path in paths:
    state="unknown"; signature=None
    try:
        real=os.path.realpath(path)
        if any(real==p or real.startswith(p+"/") for p in protected):
            state="protected"
        else:
            st=os.lstat(path)
            if not stat.S_ISREG(st.st_mode): state="nonregular"
            elif not st.st_size: state="empty"
            else:
                state="present"
                # For small files, compare content. For large files, only
                # bounded metadata; this is not a proof of content change.
                if st.st_size<=4*1024*1024:
                    with open(path,"rb") as f: digest=hashlib.sha256(f.read(4*1024*1024+1)).hexdigest()
                    signature=["sha256",digest,st.st_size]
                else: signature=["metadata",st.st_size,st.st_mtime_ns,st.st_ino]
    except FileNotFoundError: state="missing"
    except OSError: state="unknown"
    rows.append({"path":path,"state":state,"signature":signature})
print(json.dumps(rows,ensure_ascii=True,separators=(",",":")))
'''


def paths_for(mode, paths, workdir, ignored=()):
    if mode not in MODES or not isinstance(paths, list) or len(paths)>MAX_PATHS:
        return None
    if mode != "files":
        return () if not paths else None
    if not paths:
        return None
    out = parse_manifest(json.dumps(paths, ensure_ascii=True), workdir)
    ignored = {posixpath.normpath(p) for p in ignored}
    if out is None or not out or any(p in ignored for p in out):
        return None
    return tuple(out)


def command(paths):
    if not paths or len(paths)>MAX_PATHS:
        raise ValueError("bounded nonempty file list required")
    return "python3 -c " + shlex.quote(PROBE) + " " + shlex.quote(json.dumps(paths)) + " " + shlex.quote(json.dumps(PROTECTED_PREFIXES))


def parse_probe(reply, paths):
    if not isinstance(reply,dict) or reply.get("exit_code")!=0 or reply.get("timed_out") or reply.get("truncated"):
        return None
    raw=reply.get("output")
    if not isinstance(raw,str) or len(raw)>MAX_BYTES: return None
    try: rows=json.loads(raw)
    except (ValueError,TypeError): return None
    if not isinstance(rows,list) or len(rows)!=len(paths): return None
    out={}
    for path,row in zip(paths,rows):
        if not isinstance(row,dict) or row.get("path")!=path: return None
        state=row.get("state"); sig=row.get("signature")
        if state not in {"missing","empty","nonregular","protected","unknown","present"}: return None
        if state=="present":
            if not isinstance(sig,list) or not sig: return None
            if sig[0]=="sha256":
                if len(sig)!=3 or not isinstance(sig[1],str) or len(sig[1])!=64 or type(sig[2]) is not int: return None
            elif sig[0]=="metadata":
                if len(sig)!=4 or any(type(x) is not int for x in sig[1:]): return None
            else: return None
        elif sig is not None: return None
        out[path]=(state,sig)
    return out


class DeliveryGate:
    def __init__(self):
        self.mode=None
        self.baseline={}
        self.paths=()

    def new_paths(self, mode, paths):
        if self.mode=="files" and mode!="files": return None
        if self.mode=="files" and not set(self.paths)<=set(paths): return None
        return tuple(p for p in paths if p not in self.baseline)

    def register(self, mode, paths, snapshot):
        new=self.new_paths(mode,paths)
        if new is None or not isinstance(snapshot,dict) or set(snapshot)!=set(new): return False
        if any(snapshot[p][0] in {"unknown","nonregular","protected"} for p in new): return False
        self.mode=mode;self.paths=tuple(paths);self.baseline.update(snapshot)
        return True

    def assess(self, current):
        if self.mode is None: return False, {"contract":"missing"}
        if self.mode!="files": return True, {} # explicitly declared; not independent verification
        if current is None or set(current)!=set(self.paths): return False,{"check":"unavailable"}
        issues={}
        for p in self.paths:
            status,sig=current[p]
            if status!="present": issues[p]=status
            elif self.baseline[p][0]=="present" and self.baseline[p][1]==sig: issues[p]="unchanged_since_declaration"
        return not issues,issues


def incomplete_summary():
    return ("Delivery completion could not be verified before the run ended. "
            "Any existing work is partial or unverified; I cannot claim that the requested files "
            "are complete or engineering-correct.")


def recovery_budget(time_left, finish_margin):
    """Bound recovery without spending the reserved finalization margin.

    Return seconds and model turns, or (0, 0) for insufficient time.
    The extra recovery budget is for real tool-driven corrective work;
    a second unsupported final answer still fails closed.
    """
    if not math.isfinite(finish_margin) or finish_margin < 0:
        return 0, 0
    if time_left is None:
        return 300, 12
    if not math.isfinite(time_left):
        return 0, 0
    usable = time_left - finish_margin
    if usable < 90:
        return 0, 0
    return min(usable, max(180, min(900, 0.2 * usable))), 12
