"""The owner's questions on the bot's issues, answered by a headless read-only run.

    python tools/issue_questions.py mark                       # label issues with a new question
    python tools/issue_questions.py queue [--json] [--limit N] # labelled, ready to answer
    python tools/issue_questions.py thread N                   # the issue as the answering run reads it
    python tools/issue_questions.py post N ANSWER.md           # or: N --failed "reason"

An owner comment that is none of the command words (flag_issues, source_alerts)
is a question. ``mark`` runs first in the pass (review-flags.ps1), before any
step can comment on the issue: other replies would make the question look
answered, so from then on the ``question`` label is the queue, not the comment's
position. The answers are written after publish, following
.claude/skills/review-flags/answer-question.md.

An answer files nothing. It may recommend a word; only the owner's own comment
makes it a verdict. An issue whose owner also left a command the pass has not
handled yet waits: a bot reply now would bury that command.

``thread`` prints the owner's and the bot's comments only. The repo is public,
and the run that reads this has a shell: strangers' text never reaches it.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flag_issues as fi  # noqa: E402
import source_alerts as sa  # noqa: E402

LABEL = "question"
ANSWER_MARK = "<!-- question-answer -->"
ANSWER_MAX = 60_000  # comments cap at 65,536 chars


def is_command(body, alert=False):
    return (sa.parse_command(body) if alert else fi.parse_verdict(body)) is not None


def pending_command(cmts, alert=False):
    return sa.pending_command(cmts) if alert else fi.pending_operator_comment(cmts)


def new_question(cmts, alert=False):
    """The owner's newest question since the bot last spoke, or None. Beside a
    command, a comment counts only with a question mark: a remark there is part
    of the ruling, and the command's own reply answers it."""
    last_bot = max((c["createdAt"] for c in cmts if fi.is_bot(c)), default="")
    beside = pending_command(cmts, alert) is not None
    for c in sorted(cmts, key=lambda c: c["createdAt"], reverse=True):
        if c["createdAt"] <= last_bot or not fi.is_owner(c):
            continue
        body = (c.get("body") or "").strip()
        if not body or is_command(body, alert) or (beside and "?" not in body):
            continue
        return c
    return None


def open_issues():
    """Open flag and source-alert issues: ``[(number, alert, labels)]``."""
    out = [(i["number"], False, set(i["labels"])) for i in fi.list_issues(state="open")]
    out += [(i["number"], True, set(i["labels"])) for i in sa.alert_issues()]
    return sorted(out)


def mark():
    found, failed, ready = 0, 0, False
    for n, alert, labels in open_issues():
        if LABEL in labels:
            continue
        try:
            if new_question(fi.comments(n), alert) is None:
                continue
            if not ready:
                fi.ensure_labels(extra=(LABEL,))
                ready = True
            fi.relabel(n, add=[LABEL])
            found += 1
            print(f"  question #{n}: queued for an answer")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  FAILED question #{n}: {e}", file=sys.stderr)
    print(f"questions: {found} new")
    return 1 if failed else 0


def queue(limit=0):
    """Labelled issues, oldest first, closed ones too (a verdict beside the
    question may have closed it since). Those with an unhandled command wait."""
    rows = fi.gh_json("issue", "list", "--repo", fi.REPO, "--label", LABEL, "--state", "all",
                      "--limit", "100", "--json", "number,title,body,url") or []
    out = []
    for r in sorted(rows, key=lambda r: r["number"]):
        alert = bool(sa.ALERT_RE.search(r.get("body") or ""))
        if not alert and not fi.DAY_RE.search(r.get("body") or ""):
            continue  # labelled by hand on some other issue
        if pending_command(fi.comments(r["number"]), alert):
            continue
        out.append({"number": r["number"], "title": r["title"], "url": r.get("url")})
        if limit and len(out) >= limit:
            break
    return out


def thread(number):
    iss = fi.gh_json("issue", "view", str(number), "--repo", fi.REPO,
                     "--json", "number,title,body,state,labels")
    parts = [f"# #{iss['number']} {iss['title']} ({iss['state']})",
             "labels: " + ", ".join(sorted(l["name"] for l in iss.get("labels") or [])),
             iss.get("body") or ""]
    for c in sorted(fi.comments(number), key=lambda c: c["createdAt"]):
        who = "BOT" if fi.is_bot(c) else "OWNER" if fi.is_owner(c) else None
        if who:
            parts.append(f"---- {who} {c['createdAt']} ----\n{c.get('body') or ''}")
    return "\n\n".join(parts)


def post(number, answer=None, failed=None):
    """Post the answer (or that there is none) and drop the label. The comment
    goes first: if the relabel fails, the worst case is a second answer."""
    iss = fi.gh_json("issue", "view", str(number), "--repo", fi.REPO, "--json", "number,body,labels")
    if LABEL not in {l["name"] for l in iss.get("labels") or []}:
        raise SystemExit(f"#{number} has no question waiting")
    alert = bool(sa.ALERT_RE.search(iss.get("body") or ""))
    if pending_command(fi.comments(number), alert):
        print(f"  #{number}: the owner left a command meanwhile; the answer waits for the next pass")
        return
    if failed is None:
        text = ""
        if answer and os.path.exists(answer):
            with open(answer, encoding="utf-8-sig") as f:
                text = f.read().replace("\r", "").strip()
        if not text:
            raise SystemExit(f"no answer in {answer!r}; #{number} stays queued")
        if len(text) > ANSWER_MAX:
            text = text[:ANSWER_MAX] + "\n\n(answer truncated)"
        body = f"{ANSWER_MARK}\n{text}"
    else:
        body = (f"{ANSWER_MARK}\nI could not answer your question: {failed}. Nothing was "
                "changed. Comment again to have the next pass retry.")
    fi.comment(number, body, mention=True)
    fi.relabel(number, remove=[LABEL])
    print(f"  #{number}: {'answered' if failed is None else 'failure noted'}")


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("mark", help="label open issues with an unanswered owner question")
    s = sub.add_parser("queue", help="labelled issues ready to answer")
    s.add_argument("--json", action="store_true")
    s.add_argument("--limit", type=int, default=0)
    s = sub.add_parser("thread", help="print an issue: owner and bot comments only")
    s.add_argument("number", type=int)
    s = sub.add_parser("post", help="post the answer file on its issue")
    s.add_argument("number", type=int)
    s.add_argument("answer", nargs="?")
    s.add_argument("--failed")
    args = p.parse_args(argv)
    if args.cmd == "mark":
        return mark()
    if args.cmd == "queue":
        items = queue(args.limit)
        if args.json:
            print(json.dumps(items, indent=2))
        else:
            for it in items:
                print(f"  #{it['number']} {it['title']}")
            print(f"questions: {len(items)} to answer")
        return 0
    if args.cmd == "thread":
        print(thread(args.number))
        return 0
    if not args.answer and not args.failed:
        p.error("post needs an answer file or --failed REASON")
    post(args.number, args.answer, args.failed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
