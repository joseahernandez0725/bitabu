"""Command line: `bitabu build`, `bitabu stale`, `bitabu context`, `bitabu mcp`, `bitabu query`, `bitabu stats`."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import (brief, clashes, coord, demo, graph_html, hooks, mail, measure, queries, review, rules, spec_edit, stages, sync,
               whatif, worklog, writer)
from .build import build, default_graph
from .relate_client import Relate, RelateError

STATS = """
MATCH (n) UNWIND labels(n) AS label
RETURN label, count(*) AS nodes ORDER BY label
"""


def coord_command(repo: Path, graph: Path, args) -> int:
    if args.cmd == "claims":
        print(coord.format_board(coord.board(repo)))
        return 0
    session = args.session or f"cli-{writer.machine_name()}"
    if args.cmd == "claim":
        try:
            print(brief.take(repo, graph, session, args.task, args.files))
        except writer.LogError as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return 1
    elif args.cmd == "verify":
        text, ok = brief.verify_session(repo, graph, session, args.task)
        print(text)
        return 0 if ok else 1
    elif args.files:
        n = coord.release(repo, session, args.files)
        print(f"released {n} claim{'' if n == 1 else 's'} of {session}")
    else:
        # no files: this session is done, so it leaves the board too (a terminal has no session-end hook)
        n = len(coord.end(repo, session))
        print(f"released {n} claim{'' if n == 1 else 's'} of {session}; it left the board")
    return 0


def spec_command(repo: Path, args) -> int:
    try:
        if args.spec_cmd == "show":
            print(spec_edit.item_text(repo, args.kind, args.key))
        elif args.spec_cmd == "propose":
            w = spec_edit.propose_change(repo, args.kind, args.key, args.new, args.why, args.old, args.evidence)
            print(f"proposed {w.id} in {w.stage}\n  approve: bitabu spec apply {w.id}"
                  f"\n  turn down: bitabu spec reject {w.id}")
        elif args.spec_cmd == "pending":
            rows = [e for e in writer.pending(repo) if e.type == "change"]
            print(f"{len(rows)} spec changes waiting" + ("" if rows else "."))
            for e in rows:
                print(spec_edit.format_change(e))
        elif args.spec_cmd == "apply":
            for key in args.ids:
                entry_id, path = spec_edit.apply_change(repo, key)
                print(f"applied {entry_id}\n  {path} changed; commit it together with the log entry")
        else:
            for key in args.ids:
                print(f"rejected {spec_edit.reject_change(repo, key)}")
    except writer.LogError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    return 0


def stage_command(repo: Path, args) -> int:
    try:
        if args.stage_cmd == "status":
            print(stages.status(repo))
        elif args.stage_cmd == "open":
            w = stages.open_stage(repo, args.name, args.goal, routes=args.routes)
            print(f"opened {w.stage}\n  {w.path}")
        else:
            r = stages.close_stage(repo, args.name)
            if r.opened_by:
                print(f"note: {r.stage} was opened on {r.opened_by}, not on this machine")
            if r.drafted:
                print(f"draft written: {r.doc}\n  review it, fill in what only you know, remove the draft line,"
                      f"\n  then run `bitabu stage close` again to close {r.stage}.")
                if args.commit:
                    print("  nothing committed: the stage is not closed yet")
                    return 1
            elif r.problems:
                print(f"{r.stage} not closed; {r.doc} needs:")
                print("\n".join(f"  - {p}" for p in r.problems))
                if any("which does not exist" in p for p in r.problems):
                    print("  a file of another repository is written with its name: `other-repo:src/file.py`")
                return 1
            else:
                print(f"closed {r.stage}\n  snapshot: {r.doc}\n  entry: {r.entry}")
                if r.released:
                    print(f"  released {r.released} claim{'' if r.released == 1 else 's'} taken during the stage")
                if args.commit:
                    sha, left = stages.commit_close(repo, r)
                    print(f"  committed {sha}" + (f"; {left} other uncommitted changes were left out" if left else ""))
                else:
                    print("  commit both together; then open the next stage.")
    except writer.LogError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    return 0


def log_command(repo: Path, args) -> int:
    try:
        if args.log_cmd == "propose":
            w = writer.propose(repo, args.type, args.text, args.why, args.affects, args.supersedes,
                               args.topic, args.stage, about=args.about)
            print(f"proposed {w.id} in {w.stage}\n  {w.path}")
            for note in w.notes:
                print(f"  note: {note}")
            print(f"  approve it with: bitabu log confirm {w.id}")
            return 0
        if args.log_cmd == "confirm":
            for key in args.ids:
                print(f"confirmed {writer.confirm(repo, key)}")
            return 0
        if args.log_cmd == "pending":
            rows = writer.pending(repo)
            print(f"{len(rows)} waiting for approval" + ("" if rows else "."))
            for e in rows:
                print(f"- {e.id} ({e.type}, {e.stage})\n  {e.title[:140]}")
            return 0
    except writer.LogError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    if args.log_cmd == "check":
        wl, issues = worklog.check(repo)
        print(worklog.format_check(wl, issues, verbose=args.verbose))
        return 1 if any(i.level == "error" for i in issues) else 0
    wl = worklog.load(repo)
    for e in sorted(wl.entries.values(), key=lambda e: (e.stage, e.type, e.id)):
        if (args.type and e.type != args.type) or (args.stage and e.stage != args.stage):
            continue
        if not args.all and not wl.current(e.id):
            continue
        mark = "" if wl.current(e.id) else " (superseded)"
        print(f"{e.stage:10} {e.type:9} {e.status:9} {e.id}{mark}\n{'':30}{e.title[:110]}")
        for path in e.affects:
            now = wl.resolve(path)
            print(f"{'':30}affects {path}" + (f" -> now {now} (renamed)" if now != path else ""))
    return 0


# Typographic characters in the answers, and their plain forms for output that is not UTF-8: on Windows a pipe or a
# file gets the ANSI code page, and Git Bash or PowerShell then read it in another one ("—" came out as "�").
PLAIN = str.maketrans({"—": "-", "–": "-", "…": "...", "→": "->", "·": "-", "×": "x", "“": '"', "”": '"', "’": "'"})


class _Plain:
    """stdout that writes the plain forms; everything else passes through."""
    def __init__(self, stream):
        self._s = stream

    def write(self, text: str) -> int:
        return self._s.write(text.translate(PLAIN))

    def __getattr__(self, name):
        return getattr(self._s, name)


def plain_output_if_needed(cmd: str) -> None:
    enc = (getattr(sys.stdout, "encoding", "") or "").lower().replace("-", "").replace("_", "")
    if enc != "utf8" and cmd not in ("mcp", "hook", "query"):   # those speak JSON: their text is data, left as is
        sys.stdout = _Plain(sys.stdout)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bitabu", description="BitaBu: plan, record, coordinate. Organized work for AI agents, on Relate.")
    parser.add_argument("--repo", type=Path, default=Path("."), help="repository to read (default: .)")
    parser.add_argument("--graph", type=Path, help="graph directory (default: <repo>/.bitabu/graph)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    dm = sub.add_parser("demo", help="create an invented sample repo that shows the three pillars")
    dm.add_argument("folder", nargs="?", default="bitabu-demo", type=Path)
    dm.add_argument("--force", action="store_true", help="recreate it if it already exists (demo folders only)")
    b = sub.add_parser("build", help="rebuild the graph from the repo")
    b.add_argument("--importer", choices=("auto", "builtin", "official"), default="auto")
    s = sub.add_parser("stale", help="tasks and docs that stopped being true, with the commit that did it")
    s.add_argument("--docs", action="store_true", help="docs instead of tasks")
    s.add_argument("--loose", action="store_true", help="tasks: also files only mentioned, not in the completion commit")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--json", action="store_true")
    s.add_argument("--rerun", action="store_true",
                   help="tasks: run again each stale task's own verification command (exits 1 if one fails)")
    s.add_argument("--gate", action="store_true",
                   help="for CI: exit 0 with nothing stale, 2 with something stale, 1 if it could not be checked (tasks "
                        "where only spacing, comments or the order of lines changed are listed but do not count)")
    wi = sub.add_parser("whatif", help="what committing the changes in this checkout would leave stale, before you do")
    wi.add_argument("files", nargs="*", help="ask about editing these files instead")
    wi.add_argument("--json", action="store_true")
    im = sub.add_parser("impact", help="how far a change to a file may reach: files changed together with it, and "
                                       "with those")
    im.add_argument("path")
    im.add_argument("--hops", type=int, choices=(2, 3), default=2, help="how many steps to follow (default 2)")
    im.add_argument("--limit", type=int, default=10)
    im.add_argument("--json", action="store_true")
    c = sub.add_parser("context", help="what to know before touching a file")
    c.add_argument("path")
    c.add_argument("--json", action="store_true")
    lg = sub.add_parser("log", aliases=["bitacora"],
                        help="the project's log in .worklog/ (alias: bitacora, Spanish for ship's log)")
    lsub = lg.add_subparsers(dest="log_cmd", required=True)
    lck = lsub.add_parser("check", help="verify ids, paths (following git renames), links and states")
    lck.add_argument("--verbose", action="store_true",
                     help="also list each note (followed renames, citations in closed stage snapshots)")
    ll = lsub.add_parser("list", help="list entries in force")
    ll.add_argument("--type", choices=("decision", "pitfall", "stage", "handover"))
    ll.add_argument("--stage", help="e.g. STAGE_03A")
    ll.add_argument("--all", action="store_true", help="include superseded entries")
    lp = lsub.add_parser("propose", help="add a new entry, born proposed (never edits an existing one)")
    lp.add_argument("type", choices=("decision", "pitfall", "handover"))
    lp.add_argument("text")
    lp.add_argument("--why", default="", help="the reason (required for a decision)")
    lp.add_argument("--affects", nargs="*", default=[], help="repo paths this entry is about")
    lp.add_argument("--supersedes", default="", help="id of the entry this one replaces")
    lp.add_argument("--topic", default="", help="short topic for the id (default: from the text)")
    lp.add_argument("--stage", default="", help="default: the open stage")
    lp.add_argument("--about", default="", metavar="STAGE",
                    help="a closed stage the entry is about, when it was decided after that stage closed")
    lc = lsub.add_parser("confirm", help="approve proposed entries (a person's step)")
    lc.add_argument("ids", nargs="+", help="full ids or their unique topic")
    lsub.add_parser("pending", help="entries waiting for approval")
    ls = lsub.add_parser("search", help="find log entries by their words, best match first (from the last build)")
    ls.add_argument("words")
    ls.add_argument("--type", default="", choices=("", "decision", "pitfall", "handover", "stage", "change"))
    ls.add_argument("--limit", type=int, default=10)
    ls.add_argument("--json", action="store_true")
    sp = sub.add_parser("spec", help="change what a spec says: propose, then a person applies or rejects")
    spsub = sp.add_subparsers(dest="spec_cmd", required=True)
    for name, helptext in (("show", "the exact current text of a requirement or task"),
                           ("propose", "propose new wording (born proposed)")):
        p = spsub.add_parser(name, help=helptext)
        p.add_argument("kind", choices=("requirement", "task"))
        p.add_argument("key", help="<spec>/<number>, e.g. reminders/1.1")
        if name == "propose":
            p.add_argument("new", help="the new wording")
            p.add_argument("--why", required=True)
            p.add_argument("--old", default="", help="the exact text to replace (default: the whole wording)")
            p.add_argument("--evidence", default="", help="commit that made the old text untrue")
    spsub.add_parser("pending", help="spec changes waiting for a decision")
    for name, helptext in (("apply", "approve: edit the spec and confirm the proposal"),
                           ("reject", "turn the proposal down; the spec is not touched")):
        p = spsub.add_parser(name, help=helptext)
        p.add_argument("ids", nargs="+", help="full ids or their unique ending")
    cl = sub.add_parser("claim", help="take a spec task (its routes and brief) or files for a named task "
                                      "(a warning for other chats, not a lock)")
    cl.add_argument("task", help="a spec task key such as checkout/2, or a few words")
    cl.add_argument("files", nargs="*", help="files or folders to hold (needed with a name; added to a task's routes)")
    cl.add_argument("--session", default=os.environ.get("BITABU_SESSION", ""))
    vf = sub.add_parser("verify", help="check the task(s) this session took: their command, stale docs and "
                                       "task lines, the log; exits 1 on a failure")
    vf.add_argument("task", nargs="?", default="", help="a spec task key (default: the tasks this session took)")
    vf.add_argument("--session", default=os.environ.get("BITABU_SESSION", ""))
    rl = sub.add_parser("release", help="let go of files; with none, all of this session's, and it leaves the board")
    rl.add_argument("files", nargs="*")
    rl.add_argument("--session", default=os.environ.get("BITABU_SESSION", ""))
    sub.add_parser("claims", help="active chats in this repository and what each one holds")
    ru = sub.add_parser("rules", help="the team's rules in .bitabu-rules/: Cypher queries that should return "
                                      "nothing, run read-only")
    ru.add_argument("--strict", action="store_true", help="exit 1 when a rule is broken (for CI)")
    pr = sub.add_parser("pr", help="what a branch means for the plan, in Markdown: the comment the GitHub Action "
                                   "keeps on each pull request")
    pr.add_argument("--base", default="main")
    pr.add_argument("--head", default="HEAD")
    pr.add_argument("--json", action="store_true")
    ro = sub.add_parser("routes", help="the files that done tasks with similar words changed: where new work will "
                                       "likely land")
    ro.add_argument("words")
    ro.add_argument("--limit", type=int, default=8)
    ro.add_argument("--json", action="store_true")
    fr = sub.add_parser("free", help="the open tasks of the spec, with what each would run into right now")
    fr.add_argument("--session", default=os.environ.get("BITABU_SESSION", ""),
                    help="this chat's session, so its own claims do not count")
    fr.add_argument("--json", action="store_true")
    me = sub.add_parser("measure", help="dated token measurement: today's reading vs context_for, per file")
    me.add_argument("files", nargs="*", help="repo paths (default: the most changed code files)")
    me.add_argument("--limit", type=int, default=5)
    gr = sub.add_parser("graph", help="the project as a view you can turn: 3D, 2.5D or 2D (read-only); one offline HTML file, or live on localhost")
    gr.add_argument("--html", nargs="?", const="", default=None, metavar="FILE",
                    help="write the view (default: <repo>/.bitabu/graph.html)")
    gr.add_argument("--serve", nargs="?", const=8770, default=None, type=int, metavar="PORT",
                    help="serve the view on http://127.0.0.1:PORT (default 8770), refreshed every 5 s")
    sy = sub.add_parser("sync", help="what changed since the last chat on this machine (since_last_sync)")
    sy.add_argument("--peek", action="store_true", help="do not move the 'since' mark")
    sy.add_argument("--session", default="", help="a chat's session id: its start summary again, plus what arrived since")
    hk = sub.add_parser("hook", help="run by the agent's environment (Claude Code, Gemini CLI or Codex hook protocol)")
    hk.add_argument("event", choices=hooks.HOOK_EVENTS)
    hk.add_argument("--agent", choices=hooks.AGENTS, default="claude-code")
    hi = sub.add_parser("hooks", help="install the hooks for an agent")
    hi.add_argument("action", choices=("install", "show"))
    hi.add_argument("--agent", choices=hooks.AGENTS, default="claude-code",
                    help="claude-code (.claude/settings.local.json), gemini (.gemini/settings.json) or "
                         "codex (.codex/hooks.json)")
    hi.add_argument("--command", help="how the hook calls BitaBu (default: bitabu, or this program's full path when "
                                      "`bitabu` on PATH is not this program; with --shared: bitabu)")
    hi.add_argument("--shared", action="store_true",
                    help="write .claude/settings.json (committed) instead of settings.local.json")
    se = sub.add_parser("send", help="leave a message for another machine's chats, through the repository's remote")
    se.add_argument("to", help="the machine's name (bitabu inbox says this one's), or all")
    se.add_argument("text", help="the message, or - to read it from standard input")
    ib = sub.add_parser("inbox", help="messages from other machines; shown ones are marked as read")
    ib.add_argument("--all", action="store_true", help="also the ones already read")
    ib.add_argument("--peek", action="store_true", help="do not mark them as read")
    ch = sub.add_parser("clashes", help="the lines changed both here and in another worktree or unmerged branch")
    ch.add_argument("--json", action="store_true")
    st = sub.add_parser("stage", help="open and close stages (a person's step)")
    ssub = st.add_subparsers(dest="stage_cmd", required=True)
    so = ssub.add_parser("open", help="open a stage")
    so.add_argument("name", help="STAGE_<NN>[letter], e.g. STAGE_04 or STAGE_04A")
    so.add_argument("goal", help="one line: what the stage is for")
    so.add_argument("--routes", nargs="*", default=[], help="files or folders it will touch: in scope for this "
                                                            "machine's chats without a spec task")
    sc = ssub.add_parser("close", help="1st run: draft the stage document; 2nd run: check it and close")
    sc.add_argument("name", nargs="?", default="", help="default: the open stage")
    sc.add_argument("--commit", action="store_true",
                    help="commit the stage's document and log entries once it closes; exits 1 if it does not close")
    ssub.add_parser("status", help="the open stage and whether it is ready to close")
    sub.add_parser("mcp", help="serve the tools over MCP stdio (for any agent)")
    q = sub.add_parser("query", help="run a read-only Cypher query")
    q.add_argument("statement")
    sub.add_parser("stats", help="count nodes by label")

    args = parser.parse_args(argv)
    plain_output_if_needed(args.cmd)
    repo = args.repo.resolve()
    if hooks.from_plugin() and args.repo == Path(".") and os.environ.get("CLAUDE_PROJECT_DIR"):
        # the plugin's MCP server may start outside the project; Claude Code names the project for it
        repo = Path(os.environ["CLAUDE_PROJECT_DIR"]).resolve()
    repo = hooks.repo_root(str(repo)) or repo if hooks.from_plugin() else repo
    graph = (args.graph or default_graph(repo)).resolve()
    try:
        if args.cmd == "demo":
            try:
                target = demo.create(args.folder, force=args.force)
            except demo.DemoError as exc:
                print(f"refused: {exc}", file=sys.stderr)
                return 1
            result = build(target, default_graph(target))
            print(f"built the graph with the {result['importer']} importer", file=sys.stderr)
            print(demo.instructions(target))
            return 0
        if args.cmd == "send":
            try:
                sha, notes = mail.send(repo, args.to, sys.stdin.read() if args.text == "-" else args.text)
            except writer.LogError as exc:
                print(f"refused: {exc}", file=sys.stderr)
                return 1
            print("\n".join([f"sent {sha[:7]} to {args.to}"] + [f"  note: {n}" for n in notes]))
            return 0
        if args.cmd == "inbox":
            print(mail.read_inbox(repo, args.all, mark=not args.peek))
            return 0
        if args.cmd == "clashes":
            found, compared = clashes.find(repo)
            print(json.dumps([c.__dict__ for c in found], indent=2, ensure_ascii=False) if args.json
                  else clashes.format_clashes(found, compared))
            return 0
        if args.cmd == "build":
            print(json.dumps(build(repo, graph, args.importer), indent=2, ensure_ascii=False))
            return 0
        if args.cmd in ("log", "bitacora") and args.log_cmd == "search":
            if not graph.exists():
                print(f"no graph at {graph}; run `bitabu build` first", file=sys.stderr)
                return 2
            with Relate(graph, read_only=True) as db:
                rows = queries.search_log(db, args.words, args.type, args.limit)
            print(json.dumps(rows, indent=2, ensure_ascii=False) if args.json
                  else queries.format_search(rows, queries.search_words(args.words)))
            return 0
        if args.cmd in ("log", "bitacora"):
            return log_command(repo, args)
        if args.cmd == "stage":
            return stage_command(repo, args)
        if args.cmd == "spec":
            return spec_command(repo, args)
        if args.cmd == "hook":
            return hooks.main(args.event, args.agent)
        if args.cmd == "hooks":
            # a committed settings.json is shared by every machine: no path of this one in it
            command = args.command or ("bitabu" if args.shared else hooks.self_command())
            if args.action == "show":
                print(json.dumps({"hooks": hooks.agent_hooks(command, args.agent)}, indent=2))
            else:
                path = hooks.install(repo, command, args.agent, local=not args.shared)
                once = "once per machine" if args.agent == "codex" else "once per repository"
                note = hooks.trust_note(args.agent)
                print(f"hooks installed in {path}\n  they take effect in chats started from now on\n"
                      + (f"  {note}\n" if note else "")
                      + f"  the MCP tools, {once}: {hooks.mcp_line(command, args.agent)}")
            return 0
        if args.cmd == "measure":
            if not graph.exists():
                print(f"no graph at {graph}; run `bitabu build` first", file=sys.stderr)
                return 2
            print(measure.format_measure(measure.measure(repo, graph, args.files or None, args.limit)))
            return 0
        if args.cmd == "graph":
            if args.serve is not None:
                live = graph_html.LiveData(repo, graph, rebuild=lambda r, g: build(r, g))
                server = graph_html.make_server(live, args.serve)
                print(f"BitaBu graph on http://127.0.0.1:{args.serve}/ (refreshes every 5 s; Ctrl+C to stop)\n"
                      "  chats on this machine appear in real time; other machines when they push and you pull")
                try:
                    server.serve_forever()
                except KeyboardInterrupt:
                    pass
                finally:
                    server.server_close()
                return 0
            if not graph.exists():
                print(f"no graph at {graph}; run `bitabu build` first", file=sys.stderr)
                return 2
            out = Path(args.html) if args.html else repo / ".bitabu" / "graph.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            graph_html.write(repo, graph, out)
            print(f"wrote {out} ({out.stat().st_size // 1024} KB): open it in a browser, no network needed")
            return 0
        if args.cmd == "sync":
            print(sync.summary(repo, graph, since=sync.chat_since(repo, args.session) if args.session else None))
            if not args.peek:
                sync.mark(repo)
            return 0
        if args.cmd in ("claim", "release", "claims", "verify"):
            return coord_command(repo, graph, args)
        if args.cmd == "mcp":
            from .mcp_server import serve
            serve(repo, graph)
            return 0
        gate = args.cmd == "stale" and args.gate
        if not graph.exists():
            print(f"no graph at {graph}; run `bitabu build` first", file=sys.stderr)
            return 1 if gate else 2              # to a pipeline, 2 means that something is stale
        if gate and args.rerun:
            print("refused: --gate and --rerun are two different checks; run them one after the other", file=sys.stderr)
            return 1
        if args.cmd == "whatif":
            r = whatif.whatif(repo, graph, args.files)
            print(json.dumps(r, indent=2, ensure_ascii=False) if args.json else whatif.format_whatif(r))
            return 0
        if args.cmd == "stale" and args.rerun:
            if args.docs:
                print("refused: --rerun is for tasks only (a doc has no command)", file=sys.stderr)
                return 2
            text, ok = brief.format_reverify(brief.reverify_stale(repo, graph, args.limit))
            print(text)
            return 0 if ok else 1
        with Relate(graph, read_only=True) as db:
            if args.cmd == "stale":
                if args.docs:
                    rows = queries.stale_docs(db)
                    text = queries.format_stale_docs(rows, args.limit)
                else:
                    rows = queries.stale_tasks(db, strict=not args.loose)
                    text = queries.format_stale_tasks(rows, args.limit)
                print(json.dumps(rows, indent=2, ensure_ascii=False) if args.json else text)
                if gate and queries.gate(rows):
                    return 2
            elif args.cmd == "impact":
                r = queries.impact(db, repo.name, args.path, args.hops, args.limit)
                print(json.dumps(r, indent=2, ensure_ascii=False) if args.json else queries.format_impact(r))
            elif args.cmd == "rules":
                results = rules.run(db, rules.load(repo))
                print(rules.format_rules(results))
                if args.strict and rules.broken(results):
                    return 1
            elif args.cmd == "pr":
                r = review.report(db, repo, args.base, args.head)
                print(json.dumps(r, indent=2, ensure_ascii=False) if args.json else review.format_markdown(r), end="")
            elif args.cmd == "routes":
                likely = brief.similar_files(db, queries.search_words(args.words, 10), limit=args.limit)
                if args.json:
                    print(json.dumps([{"file": f, "because": b} for f, b in likely], indent=2, ensure_ascii=False))
                elif not likely:
                    print(f'No done task with words like "{args.words}" changed a file. If the spec changed, run '
                          "`bitabu build`.")
                else:
                    print(f'Files that done tasks with words like "{args.words}" changed, most likely first '
                          f"(from the last bitabu build). {queries.NOTE}")
                    print("\n".join(f"- {f} (like {', '.join(b)})" for f, b in likely))
            elif args.cmd == "free":
                session = args.session or f"cli-{writer.machine_name()}"
                rows = queries.free_tasks(db, repo.name, coord.live_claims(repo, exclude=session))
                print(json.dumps(rows, indent=2, ensure_ascii=False) if args.json else queries.format_free_tasks(rows))
            elif args.cmd == "context":
                ctx = brief.context(db, repo, args.path)
                print(json.dumps(ctx, indent=2, ensure_ascii=False) if args.json else queries.format_context(ctx))
            else:
                for row in db.read(STATS if args.cmd == "stats" else args.statement):
                    print(json.dumps(row, ensure_ascii=False))
    except RelateError as exc:
        print(f"relate: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
