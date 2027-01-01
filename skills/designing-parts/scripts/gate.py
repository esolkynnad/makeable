# /// script
# requires-python = ">=3.10"
# ///
"""Makes the checklist binding. The skill designing-parts starts this as a hook, with the event as JSON on standard input. Nobody calls it by hand.

Before a file is written: no new CAD model of the finished part without a list for its folder, and none while need, concept or design are open.
Rough models carry concept or direction (or the German words) in the name of file or folder. A model file that exists already may be repaired without a list.
Before the session stops: open points send it back to work, unless it waits for the person (checklist.py wait, or the next open point is an ASK).
If a round changes nothing on list and model, the session may stop, so nobody is held forever, and a question in between gets a plain answer. A list belongs to the session that worked on it last."""
import json, os, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import checklist

IMPORTS = re.compile(r"(?:^|[\"';])\s*(?:from|import)\s+(?:build123d|cadquery)\b", re.M)
EXPORTS = re.compile(r"\bexport_(?:step|stl|brep)\b|\bexporters\b|\bexport(?:Step|Stl)\b|\bMesher\(")
CAD_TOOL = re.compile(r"^\s*(?:from\s+cad\s+import\b.*\bmodel\b|import\s+cad\s*(?:$|[,;#]|as\b)|@(?:cad\.)?model\b)", re.M)      # text-to-cad: the file has no export, the tool does it later
READS = re.compile(r"\bimport_(?:step|stl|brep)\b|\bimporters\b|\bimportStep\b")
ROUGH = re.compile(r"(?:^|[\\/])(?:concept|direction|konzept|entw[uü]rf|richtung(?:en)?(?![a-z]))[^\\/]*[\\/]", re.I)
PATH = r"""(?:"([^"]+)"|'([^']+)'|([^\s"';&|)]+))"""
WRITTEN = re.compile(r"(?:>\s*|\btee\s+(?:-a\s+)?|\bcd\s+|open\(\s*|\b(?:Set-Content|Out-File)\s+(?:-(?:Literal|File)?Path\s+)?)" + PATH)
MOVED = re.compile(r"\b(?:cd|Set-Location)\s+" + PATH)


def lists(event):
    """Lists of this session: (note file, folder of the list, content)."""
    session = re.sub(r"[^\w-]", "", event.get("session_id", ""))
    for f in sorted(checklist.open_lists().glob(f"{session}-*")) if session else []:
        kept = json.loads(f.read_text("utf-8").split("\n", 1)[1])
        yield f, pathlib.Path(kept["list"]), kept


def refuse(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}


def script(command, here):
    """The Python file a command writes, None if it cannot be told."""
    path = lambda m: os.path.expanduser(re.sub(r"^/([a-z])/", r"\1:/", "".join(m.groups(""))) if os.name == "nt" else "".join(m.groups("")))     # Git Bash says /c/ for C:/
    for m in WRITTEN.finditer(command):
        if path(m).lower().endswith(".py"):
            way = [path(c) for c in MOVED.finditer(command, 0, m.start())] + [path(m)]
            return None if "$" in "".join(way) else here.joinpath(*way).resolve()


def before_writing(event):
    given = event.get("tool_input", {})
    text = given.get("content") or given.get("command") or ""
    if not (IMPORTS.search(text) and (EXPORTS.search(text) or CAD_TOOL.search(text))):
        return
    here = pathlib.Path(event.get("cwd", "."))
    targets = [given["file_path"]] if given.get("file_path") else ["".join(t) for t in WRITTEN.findall(text)]
    if any(ROUGH.search(t.rstrip("\\/") + "/") for t in targets) or ROUGH.search(str(here) + "/"):
        return
    place = (here / targets[0]).resolve() if given.get("file_path") else here.resolve()
    file = place if given.get("file_path") else script(text, here)
    covered = False
    for _, where, kept in lists(event):
        folder = where.parent
        if folder != place and folder not in place.parents and place not in folder.parents:
            continue
        covered |= file is None or folder in file.parents
        left = checklist.still_open(kept["state"])
        if left and checklist.STAGES.index(left[0]["stage"]) < checklist.STAGES.index(checklist.BUILD):
            now = [i["id"] for i in left if i["stage"] == left[0]["stage"]]
            reason = (f"Too early for the finished model: the stage {left[0]['stage']} is open ({', '.join(now)}). Work on it first, see checklist.py next in {folder}. "
                      "Rough models for concepts go into the folder concept/, models for design directions into directions/. Both are allowed now.")
            return refuse(reason)
    if covered or file and file.exists() or not file and READS.search(text):    # the last one only converts or measures a part that is there
        return
    folder = file.parent if file else place
    if any((p / checklist.STATE.name).exists() for p in (folder, folder.parent)):
        return                                                          # begun in another session
    return refuse(f"No checklist covers {folder.as_posix()}, so this new model of a finished part has to wait. Start the list in the folder of the part, this is one command:\n"
                  f'mkdir -p "{folder.as_posix()}" && cd "{folder.as_posix()}" && uv run "{pathlib.Path(checklist.__file__).resolve().as_posix()}" start --process NAME --rate function=? new=? use=? fit=? looks=?\n'
                  "Rate how hard the job is, 0 to 2 each: start without --rate prints what the numbers mean. The level comes from the facts: --trial for a quick trial, it has three points, --for others, --pieces N, --danger. --goal improve for an existing part, study if nothing is built yet. --process NAME is fdm, sheet, wood, mill, mould, cast, metal, any other name, several with commas, or open. "
                  "An assembly: add --parts N with the number of parts. Then checklist.py next.\n"
                  "Rough models need no list: concepts go into the folder concept/, design directions into directions/.")


def before_stopping(event):
    if any(t.get("status", "running") == "running" for t in event.get("background_tasks") or [] if isinstance(t, dict)):
        return                                                          # it comes back by itself when they are done
    said, stuck = [], []
    for note, where, kept in lists(event):
        s = kept["state"]
        if where.exists():
            s = json.loads(where.read_text("utf-8"))
        with inside(where.parent):
            left, model = checklist.still_open(s), checklist.fingerprint(s["models"])
        if not left:
            continue
        mark = checklist.hashlib.sha256(json.dumps([s["done"], where.exists(), model], sort_keys=True).encode()).hexdigest()
        same, kept["seen"] = kept.get("seen") == mark, mark
        note.write_text(note.read_text("utf-8").split("\n", 1)[0] + "\n" + json.dumps(kept, ensure_ascii=False), "utf-8")
        if where.exists() and s.get("wait") or left[0]["text"].startswith("ASK"):
            continue
        if same:
            stuck.append(f"{len(left)} points of {where} are still open: {', '.join(i['id'] for i in left)}")
            continue
        now = [i for i in left if i["stage"] == left[0]["stage"]]
        said.append((f"{where} was removed while points were open. Bring it back in that folder with checklist.py restore.\n" if not where.exists() else "")
                    + f"The checklist {where} is not finished, {len(left)} points are open. The stage now is {now[0]['stage']}:\n" + "\n".join(f"- {i['id']}: {i['text']}" for i in now))
    if said:
        return {"decision": "block", "reason": "\n\n".join(said) + "\n\nDo these points now and note each one with its result, or skip it with a reason. "
                "If the person has to answer first: checklist.py wait \"the question\", then ask. If nobody can answer, assume, write it down and go on. Tidy up only when nothing is open."}
    if stuck:
        return {"systemMessage": "makeable: " + "; ".join(stuck)}


class inside:
    """The file names in a list count from its own folder."""
    def __init__(self, folder):
        self.folder = folder

    def __enter__(self):
        self.old = pathlib.Path.cwd()
        if self.folder.is_dir():
            checklist.os.chdir(self.folder)

    def __exit__(self, *_):
        checklist.os.chdir(self.old)


if __name__ == "__main__":
    event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    answer = {"PreToolUse": before_writing, "Stop": before_stopping, "SubagentStop": before_stopping}.get(event.get("hook_event_name"), lambda _: None)(event)
    if answer:
        print(json.dumps(answer))
