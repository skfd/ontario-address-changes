"""The GitHub side of the flag queue: a comment becomes a verdict only when it
is unmistakably one, only the owner's comments count, the two verdicts that
make a public claim cannot be filed without the owner's comment, and filing
edits the ledger in place without disturbing anything around the entry.
"""

import os
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import flag_issues as fi  # noqa: E402
from src import flags  # noqa: E402


# ---- parsing the operator's comment ----

def test_first_line_names_the_verdict_and_the_rest_is_the_note():
    v = fi.parse_verdict("technical: 1:1 recode of ARN on all rows\nno address moved")
    assert v["verdict"] == "technical"
    assert v["note"] == "1:1 recode of ARN on all rows no address moved"
    assert v["vault"] is None


def test_design_words_file_as_the_ledger_words():
    """DESIGN.md §3: news / not a change are §2's words for business / technical."""
    assert fi.parse_verdict("news: a new subdivision")["verdict"] == "business"
    assert fi.parse_verdict("Not a change - assessment recode")["verdict"] == "technical"
    assert fi.parse_verdict("**not-a-change**, feed restyle")["verdict"] == "technical"
    assert fi.parse_verdict("newsworthy? not sure") is None


def test_verdict_prefix_and_case_are_tolerated():
    assert fi.parse_verdict("Verdict: Business -- new subdivision")["verdict"] == "business"
    assert fi.parse_verdict("BUG\nreplayed batch")["verdict"] == "bug"


def test_markdown_around_the_word_is_still_the_word():
    # #17, 2026-09-14: a bold verdict from a phone sat unread for four weeks.
    v = fi.parse_verdict("**technical**, it's not a change just adding info to nodes that were half filled")
    assert v["verdict"] == "technical"
    assert v["note"] == "it's not a change just adding info to nodes that were half filled"
    assert fi.parse_verdict("`business`")["bare"]
    assert fi.parse_verdict("_hold_ waiting on the by-law map")["verdict"] == "hold"
    assert fi.parse_verdict("> bug: replayed batch")["verdict"] == "bug"
    assert fi.parse_verdict("businesslike remark") is None


def test_vault_and_rule_lines_are_picked_out():
    v = fi.parse_verdict("business: county annexed the township\n"
                         "vault: real -- 6,222 addresses arrived\n"
                         "rule: none needed")
    assert v == {"verdict": "business", "vault": "real", "rule": "none needed", "bare": False,
                 "note": "county annexed the township", "vault_note": "6,222 addresses arrived"}


def test_vault_note_falls_back_to_the_note():
    v = fi.parse_verdict("technical: field blip\nvault: schema")
    assert v["vault_note"] == "field blip"


def test_conversation_is_not_a_verdict():
    assert fi.parse_verdict("Is this the same as last month?") is None
    assert fi.parse_verdict("I think this is business, but let me check") is None
    assert fi.parse_verdict("") is None


def test_vault_only_day_refuses_a_ledger_word():
    v = fi.parse_verdict("technical: nine fields came and went", vault_only=True)
    assert "error" in v
    v = fi.parse_verdict("schema: nine fields came and went", vault_only=True)
    assert v["vault"] == "schema" and v["verdict"] is None


def test_hold_is_a_verdict_that_files_nothing():
    v = fi.parse_verdict("hold -- need to see the county's news page first")
    assert v["verdict"] == "hold" and v["note"].startswith("need to see")


# ---- a bare word agrees with Claude's reading ----

# Issue #5 as it happened: Claude proposed business, the owner answered with the
# word alone (leading space and all), and the bot refused it for want of a note.
ISSUE5_READING = (
    "<!-- flag-bot -->\nClaude's reading: **business**, but this verdict is yours to give.\n\n"
    "55 rows, location only, rural points moved 5-60 m (Arrow Ridge, Balfour Woods Rd, Brandy "
    "Crest Rd, Beiers Rd clusters), all above the 2 m floor; vault saw nothing at the wire. Same "
    "signature as the 07-31 and 08-08 flags, both ruled business as re-survey maintenance "
    "batches. What would settle it: confirm this is that same re-survey stream, then it "
    "publishes collapsed as Location Adjustments.\n\n"
    "Reply with the verdict word and your note to file it, or `hold` with what is missing.")


def _issue5():
    return [_c(ISSUE5_READING, "2026-09-10T22:04:29Z", cid="IC_reading"),
            _c(" business", "2026-09-14T15:05:40Z", cid="IC_owner")]


def test_bare_word_is_marked_bare():
    assert fi.parse_verdict(" business")["bare"] is True
    assert fi.parse_verdict("business.")["bare"] is True
    assert fi.parse_verdict("Verdict: business")["bare"] is True
    assert fi.parse_verdict("business: new subdivision")["bare"] is False
    assert fi.parse_verdict("business\nvault: real")["bare"] is False


def test_issue_5_bare_business_adopts_the_reading():
    cmts = _issue5()
    src = fi.pending_operator_comment(cmts)
    assert src["id"] == "IC_owner"
    v = fi.adopt_reading(fi.parse_verdict(src["body"]), cmts, src)
    assert "error" not in v and v["verdict"] == "business" and v["adopted_reading"]
    assert v["note"].startswith("Owner agreed with Claude's reading: 55 rows, location only")
    assert v["note"].endswith("publishes collapsed as Location Adjustments.")
    assert "Reply with" not in v["note"] and "flag-bot" not in v["note"]
    assert "Claude's reading: **" not in v["note"]


def test_issue_5_through_the_inbox_and_the_owner_gate(monkeypatch):
    cmts = _issue5()
    monkeypatch.setattr(fi, "list_issues", lambda state="all": [{
        "number": 5, "url": "u", "slug": "muskoka", "date": "2026-08-29",
        "labels": {"flag", "needs-operator", "city:muskoka"}, "state": "OPEN"}])
    monkeypatch.setattr(fi, "comments", lambda n: cmts)
    monkeypatch.setattr(fi, "open_ledger_days", lambda: {("muskoka", "2026-08-29"): [{}]})
    (item,) = fi._inbox()
    assert item["kind"] == "operator" and item["verdict"] == "business"
    assert item["comment_id"] == "IC_owner" and "error" not in item
    assert item["note"].startswith("Owner agreed with Claude's reading:")
    # The owner-only gate accepts the bare word as the owner saying business.
    filed = []
    monkeypatch.setattr(fi.flags, "review", lambda *a, **k: filed.append(a) or [("k",)])
    done, problems = fi._file(5, "muskoka", "2026-08-29", "business", None, item["note"], "",
                              item["vault_note"], "IC_owner", "the operator")
    assert done and not problems and filed[0][3] == item["note"]


def test_bare_word_that_disagrees_with_the_reading_is_refused():
    cmts = _issue5()[:1] + [_c("technical", "2026-09-14T15:05:40Z", cid="o")]
    src = fi.pending_operator_comment(cmts)
    v = fi.adopt_reading(fi.parse_verdict(src["body"]), cmts, src)
    assert "error" in v and "**business**" in v["error"] and "`technical`" in v["error"]


def test_bare_word_with_no_reading_is_refused():
    cmts = [_c("business", "2026-09-14T15:05:40Z", cid="o")]
    v = fi.adopt_reading(fi.parse_verdict("business"), cmts, cmts[0])
    assert "error" in v and "no Claude's reading" in v["error"]


def test_the_newest_reading_before_the_answer_is_the_one_agreed_with():
    old = _c(fi.BOT_MARK + "\nClaude's reading: **technical**, but...\n\nold\n\nReply x",
             "2026-09-01T00:00:00Z", cid="r1")
    new = _c(fi.BOT_MARK + "\nClaude's reading: **schema**, but...\n\nnew reasoning\n\nReply x",
             "2026-09-02T00:00:00Z", cid="r2")
    ans = _c("schema", "2026-09-03T00:00:00Z", cid="o")
    v = fi.adopt_reading(fi.parse_verdict("schema", vault_only=True), [old, new, ans], ans)
    assert v["vault"] == "schema" and v["vault_note"] == "Owner agreed with Claude's reading: new reasoning"


def test_a_word_with_a_note_and_hold_are_left_alone():
    cmts = _issue5()
    v = fi.parse_verdict("technical: my own reasons")
    assert fi.adopt_reading(v, cmts, cmts[1]) == v
    h = fi.parse_verdict("hold")
    assert fi.adopt_reading(h, [], {"createdAt": "x"}) == h


def test_the_new_proposal_footer_is_stripped_too(monkeypatch):
    posted = []
    monkeypatch.setattr(fi, "comment", lambda n, b, mention=False: posted.append(fi.BOT_MARK + "\n" + b))
    monkeypatch.setattr(fi, "relabel", lambda *a, **k: None)
    monkeypatch.setattr(fi, "ensure_labels", lambda *a, **k: None)
    fi.cmd_propose(type("A", (), {"number": 9, "verdict": "bug", "note": "replayed batch"})())
    word, why = fi.latest_reading([_c(posted[0], "2026-09-01T00:00:00Z")])
    assert (word, why) == ("bug", "replayed batch")


# ---- whose comment counts ----

def _c(body, when, assoc="OWNER", cid="c", login=None):
    login = login if login is not None else ("skfd" if assoc == "OWNER" else "someone")
    return {"id": cid, "body": body, "createdAt": when, "authorAssociation": assoc,
            "author": {"login": login}}


def test_only_the_owners_verdict_after_the_bots_last_word_is_pending():
    bot = _c(fi.BOT_MARK + "\nFiled by Claude", "2026-09-09T20:00:00Z", cid="b")
    stale = _c("business: old answer", "2026-09-09T19:00:00Z", cid="old")
    stranger = _c("business: publish it!", "2026-09-09T21:00:00Z", assoc="NONE", cid="x")
    assert fi.pending_operator_comment([bot, stale, stranger]) is None
    fresh = _c("technical: ARN recode", "2026-09-09T21:30:00Z", cid="new")
    assert fi.pending_operator_comment([bot, stale, stranger, fresh])["id"] == "new"


def test_an_owner_comment_that_is_not_a_verdict_is_noticed_once():
    bot = _c(fi.BOT_MARK + "\nClaude's reading: **technical**", "2026-09-13T22:00:00Z", cid="b")
    question = _c("why does this keep happening?", "2026-09-14T15:00:00Z", cid="q")
    stranger = _c("nice tracker", "2026-09-14T16:00:00Z", assoc="NONE", cid="x")
    assert fi.pending_operator_comment([bot, question]) is None
    assert fi.unread_operator_comment([bot, question, stranger])["id"] == "q"
    replied = _c(fi.BOT_MARK + "\nI could not read a verdict", "2026-09-14T22:00:00Z", cid="r")
    assert fi.unread_operator_comment([bot, question, replied]) is None


def test_the_owner_is_named_by_login_not_by_association():
    # A collaborator (the bot account, say) is not the owner, whatever it writes.
    collab = _c("business: publish", "2026-09-09T21:00:00Z", assoc="COLLABORATOR",
                login="flag-bot-account", cid="bot")
    assert fi.pending_operator_comment([collab]) is None
    # An association that claims OWNER under another login does not pass either.
    odd = _c("business: publish", "2026-09-09T21:00:00Z", login="not-skfd", cid="odd")
    assert fi.pending_operator_comment([odd]) is None
    # Case of the login does not matter.
    ok = _c("business: publish", "2026-09-09T21:00:00Z", login="SKFD", cid="ok")
    assert fi.pending_operator_comment([ok])["id"] == "ok"


def test_bot_comments_are_ignored_whoever_posted_them():
    # Historical bot comments carry the owner's login; the marker decides.
    old_bot = _c(fi.BOT_MARK + "\nbusiness: looks real", "2026-09-09T21:00:00Z", cid="b")
    assert fi.pending_operator_comment([old_bot]) is None
    assert not fi.is_owner(old_bot)


def test_a_remark_from_the_owner_is_not_pending():
    assert fi.pending_operator_comment([_c("hm, odd", "2026-09-09T21:00:00Z")]) is None


# ---- the owner-only gate ----

def test_business_and_real_need_the_owners_comment(monkeypatch):
    with pytest.raises(PermissionError):
        fi._file(1, "x", "2026-01-01", "business", None, "n", "", "", "", "Claude")
    with pytest.raises(PermissionError):
        fi._file(1, "x", "2026-01-01", None, "real", "n", "", "", "", "Claude")
    monkeypatch.setattr(fi, "comments", lambda n: [
        _c("technical: recode", "2026-09-09T21:00:00Z", cid="op")])
    with pytest.raises(PermissionError):  # the owner said technical, not business
        fi._file(1, "x", "2026-01-01", "business", None, "n", "", "", "op", "Claude")


# ---- filing edits the ledger in place ----

LEDGER = '''# header comment that must survive

[[flag]]
slug = "simcoe"
date = "2026-08-26"
signature = "mass-modified"
fields = ["ARN"]
scope = "90 rows changed the same field set [ARN]"
detail = "top: 'a' -> 'b' (71)"
detected = "2026-08-26"
status = "open"

[[flag]]
slug = "simcoe"
date = "2026-08-28"
signature = "mass-modified"
fields = ["ARN"]
scope = "395 rows"
detected = "2026-08-28"
status = "reviewed"
verdict = "technical"
reviewed = "2026-09-01"
rule = "already done"
note = "earlier"

[[flag]]
slug = "renfrew"
date = "2026-08-28"
signature = "mass-added"
scope = "6,269 added in one day"
detected = "2026-08-28"
status = "open"
'''


def _ledger(tmp):
    p = os.path.join(tmp, "flags.toml")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(LEDGER)
    return p


def test_review_closes_only_the_open_entries_for_that_day():
    with tempfile.TemporaryDirectory() as tmp:
        p = _ledger(tmp)
        keys = flags.review("simcoe", "2026-08-26", "technical", "1:1 recode", rule="ignore ARN",
                            reviewed="2026-09-09", path=p)
        assert keys == [("simcoe", "2026-08-26", "mass-modified", "ARN")]
        text = open(p, encoding="utf-8").read()
        assert text.startswith("# header comment that must survive\n")
        assert 'note = "earlier"' in text            # the reviewed entry untouched
        assert text.count('status = "open"') == 1    # renfrew still open
        entries = flags.load_ledger(p)
        done = next(e for e in entries if e["date"] == "2026-08-26")
        assert done["status"] == "reviewed" and done["verdict"] == "technical"
        assert done["rule"] == "ignore ARN" and done["reviewed"] == "2026-09-09"
        assert done["detail"] == "top: 'a' -> 'b' (71)"  # identity fields kept


def test_review_refuses_a_quiet_day_and_a_technical_without_a_rule():
    with tempfile.TemporaryDirectory() as tmp:
        p = _ledger(tmp)
        with pytest.raises(LookupError):
            flags.review("simcoe", "2026-08-27", "technical", "n", rule="r", path=p)
        with pytest.raises(LookupError):  # already reviewed: never rewritten from code
            flags.review("simcoe", "2026-08-28", "business", "n", path=p)
        with pytest.raises(ValueError):
            flags.review("renfrew", "2026-08-28", "technical", "n", path=p)
        with pytest.raises(ValueError):
            flags.review("renfrew", "2026-08-28", "business", "", path=p)
        assert open(p, encoding="utf-8").read() == LEDGER  # nothing written on refusal


def test_business_needs_no_rule():
    with tempfile.TemporaryDirectory() as tmp:
        p = _ledger(tmp)
        flags.review("renfrew", "2026-08-28", "business", "new subdivision", path=p)
        e = next(e for e in flags.load_ledger(p) if e["slug"] == "renfrew")
        assert e["verdict"] == "business" and e["rule"] == ""


# ---- whose token writes ----

class _Proc:
    returncode = 0
    stdout = "[]"
    stderr = ""


def _capture_env(monkeypatch):
    seen = []

    def fake_run(cmd, **kw):
        seen.append((cmd, kw.get("env")))
        return _Proc()
    monkeypatch.setattr(fi.subprocess, "run", fake_run)
    return seen


def test_writes_go_out_under_the_bot_token_and_reads_do_not(monkeypatch):
    monkeypatch.setenv(fi.BOT_TOKEN_ENV, "bot-secret")
    monkeypatch.setenv("GH_TOKEN", "owner-ambient")
    seen = _capture_env(monkeypatch)
    fi.comment(7, "hello")
    fi.relabel(7, add=["needs-operator"])
    fi.gh("issue", "close", "7", write=True)
    fi.gh("issue", "view", "7")  # a read
    writes, read = seen[:3], seen[3]
    for cmd, env in writes:
        assert env is not None and env["GH_TOKEN"] == "bot-secret", cmd
    assert read[1] is None  # inherits: gh's own login
    assert os.environ["GH_TOKEN"] == "owner-ambient"  # never set process-wide


def test_without_a_bot_token_writes_behave_as_before(monkeypatch):
    monkeypatch.delenv(fi.BOT_TOKEN_ENV, raising=False)
    seen = _capture_env(monkeypatch)
    fi.comment(7, "hello")
    assert seen[0][1] is None
    monkeypatch.setenv(fi.BOT_TOKEN_ENV, "   ")  # blank counts as unset
    fi.comment(7, "hello")
    assert seen[1][1] is None


def test_every_write_command_asks_for_the_bot_token():
    """Each gh call that changes GitHub passes write=True: a call added later
    without it would quietly post as the owner again."""
    import ast
    src = open(os.path.join(ROOT, "tools", "flag_issues.py"), encoding="utf-8").read()
    writes = {("issue", "create"), ("issue", "comment"), ("issue", "edit"), ("issue", "close"),
              ("issue", "reopen"), ("label", "create")}
    reads = {("issue", "list"), ("issue", "view"), ("label", "list")}
    found = 0
    for node in ast.walk(ast.parse(src)):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("gh", "gh_json")):
            continue
        consts = tuple(a.value for a in node.args[:2] if isinstance(a, ast.Constant))
        is_write = any(k.arg == "write" and getattr(k.value, "value", None) is True
                       for k in node.keywords)
        if consts in writes:
            found += 1
            assert is_write, f"gh{consts} at line {node.lineno} lacks write=True"
        elif consts in reads:
            assert not is_write
    # relabel's edit is built as a list, so it is not seen here; it is tested above.
    assert found >= 5


# ---- one issue per day, and "Answered" only when it is (#18) ----
#
# lambton 2026-09-15: the site's guards refused the pull, so only the vault
# flagged the day and the issue opened vault-only. Claude filed vault schema and
# remapped the config; publish closed it "Answered". The next day's import
# flagged the day on the site (mass-added, mass-removed, mass-modified x4) and
# open reopened the issue -- still labelled vault-only, so the owner could not
# answer the site events at all.

LAMBTON = ("lambton", "2026-09-15")
LAMBTON_ENTRIES = [
    {"slug": "lambton", "date": "2026-09-15", "signature": "mass-added",
     "scope": "824 added in one day (1.4% of 56,897)", "detected": "2026-09-16"},
    {"slug": "lambton", "date": "2026-09-15", "signature": "mass-removed",
     "scope": "739 removed in one day (1.3% of 56,897)", "detected": "2026-09-16"},
    {"slug": "lambton", "date": "2026-09-15", "signature": "mass-modified", "fields": ["full"],
     "scope": "47,607 rows changed the same field set", "detected": "2026-09-16"},
]
VAULT_ROW = {"slug": "lambton", "date": "2026-09-15", "verdict": "schema", "why": "fields",
             "addresses": None, "test": "fields"}
ISSUE18_BOT = [
    _c(fi.BOT_MARK + "\nFiled by Claude (headless triage):\n- vault: `schema`",
       "2026-09-15T22:07:39Z", cid="filed"),
    _c(fi.BOT_MARK + "\nAnswered. Published in https://github.com/x/commit/e078",
       "2026-09-15T22:08:15Z", cid="answered"),
]


def _issue18(state="OPEN", labels=("flag", "vault-only", "vault:schema", "city:lambton")):
    return {"number": 18, "url": "u18", "slug": "lambton", "date": "2026-09-15",
            "state": state, "labels": set(labels), "title": "lambton 2026-09-15 — vault: fields"}


class _GH:
    """Records gh calls, comments and relabels instead of making them."""

    def __init__(self, monkeypatch, cmts=()):
        self.calls, self.comments, self.relabels = [], [], []
        self.cmts = list(cmts)
        monkeypatch.setattr(fi, "gh", self.gh)
        monkeypatch.setattr(fi, "comment", lambda n, b, mention=False: self.comments.append((n, b)))
        monkeypatch.setattr(fi, "relabel", lambda n, add=(), remove=(): self.relabels.append(
            (n, list(add), list(remove))))
        monkeypatch.setattr(fi, "comments", lambda n: self.cmts)
        monkeypatch.setattr(fi, "ensure_labels", lambda *a, **k: None)
        monkeypatch.setattr(fi, "_brief_text", lambda slug, date: "(brief)")
        monkeypatch.setattr(fi, "_dataset", lambda slug: None)

    def gh(self, *args, input=None, check=True, write=False):
        self.calls.append((args, write, input))
        return "https://github.com/x/issues/99\n"


def _open_world(monkeypatch, ledger, vault, issues):
    monkeypatch.setattr(fi, "open_ledger_days", lambda: dict(ledger))
    monkeypatch.setattr(fi, "vault_changes", lambda days=400: vault)
    monkeypatch.setattr(fi, "list_issues", lambda state="all": [
        i for i in issues if state == "all" or i["state"].lower() == state])


def test_issue_18_a_closed_vault_only_issue_takes_on_the_site_events(monkeypatch):
    g = _GH(monkeypatch, ISSUE18_BOT)
    _open_world(monkeypatch, {LAMBTON: LAMBTON_ENTRIES}, {LAMBTON: VAULT_ROW},
                [_issue18(state="CLOSED")])
    fi.cmd_open(None)
    kinds = [a[:2] for a, _, _ in g.calls]
    assert ("issue", "create") not in kinds          # one issue per day, not a second one
    assert ("issue", "edit") in kinds and ("issue", "reopen") in kinds
    assert all(w for a, w, _ in g.calls if a[:2] in {("issue", "edit"), ("issue", "reopen")})
    edit = next((a, i) for a, _, i in g.calls if a[:2] == ("issue", "edit"))
    assert "mass-added" in edit[0][edit[0].index("--title") + 1]
    body = edit[1]
    assert "Flagged by the vault alone" not in body
    assert "answered `schema`" in body and "`vault: real|schema|artifact` -- a second line" not in body
    assert "824 added in one day" in body and "`business`" in body
    (n, add, remove), = g.relabels
    assert n == 18 and remove == ["vault-only"]
    assert {"needs-triage", "vault", "sig:mass-added", "sig:mass-removed",
            "sig:mass-modified"} <= set(add)
    (n, said), = g.comments
    assert "now covers them" in said and "3 held events" in said
    assert "Answered" not in said and "still open in the ledger" not in said


def test_an_open_vault_only_issue_is_widened_without_a_reopen(monkeypatch):
    g = _GH(monkeypatch, ISSUE18_BOT)
    _open_world(monkeypatch, {LAMBTON: LAMBTON_ENTRIES}, {LAMBTON: VAULT_ROW}, [_issue18()])
    fi.cmd_open(None)
    kinds = [a[:2] for a, _, _ in g.calls]
    assert ("issue", "edit") in kinds and ("issue", "reopen") not in kinds
    assert g.comments and not g.comments[0][1].startswith("Reopened")


def test_widening_waits_for_the_owners_pending_answer(monkeypatch):
    g = _GH(monkeypatch, ISSUE18_BOT + [_c("technical: remap, see the vault note",
                                             "2026-09-16T23:00:00Z", cid="owner")])
    _open_world(monkeypatch, {LAMBTON: LAMBTON_ENTRIES}, {LAMBTON: VAULT_ROW},
                [_issue18(state="CLOSED")])
    fi.cmd_open(None)
    assert not g.calls and not g.comments  # nothing buries the owner's answer


def test_widening_waits_when_the_vault_cannot_be_asked(monkeypatch):
    g = _GH(monkeypatch, ISSUE18_BOT)
    _open_world(monkeypatch, {LAMBTON: LAMBTON_ENTRIES}, None, [_issue18()])
    fi.cmd_open(None)
    assert not g.calls and not g.comments


def test_a_stale_vault_only_label_does_not_refuse_a_ledger_verdict(monkeypatch):
    _GH(monkeypatch, ISSUE18_BOT + [_c("technical: same remap as the vault's schema answer",
                                         "2026-09-16T23:00:00Z", cid="owner")])
    _open_world(monkeypatch, {LAMBTON: LAMBTON_ENTRIES}, {LAMBTON: VAULT_ROW}, [_issue18()])
    (item,) = fi._inbox()
    assert item["kind"] == "operator" and "error" not in item
    assert item["verdict"] == "technical" and item["vault_only"] is False
    assert item["vault_answered"] is True  # headless Claude must not re-file the vault
    # A truly vault-only day still refuses the ledger word.
    _open_world(monkeypatch, {}, {LAMBTON: VAULT_ROW}, [_issue18()])
    (item,) = fi._inbox()
    assert "error" in item


def _publish_world(monkeypatch, measured, ledger_seq, reviewed=()):
    seq = list(ledger_seq)
    monkeypatch.setattr(fi, "open_ledger_days", lambda: dict(seq.pop(0) if len(seq) > 1 else seq[0]))
    monkeypatch.setattr(fi, "_reviewed_days", lambda: set(reviewed))
    monkeypatch.setattr(fi, "_dataset", lambda slug: object())
    monkeypatch.setattr(fi, "site_measured", lambda ds, date: measured)
    gits = []
    monkeypatch.setattr(fi, "_git", lambda *a: gits.append(a) or "sha")

    class P:
        returncode = 0
        stdout = stderr = ""
    monkeypatch.setattr(fi.subprocess, "run", lambda *a, **k: P())
    return gits


def test_issue_18_publish_does_not_answer_a_day_the_site_has_not_imported(monkeypatch):
    # 2026-09-15 22:08: vault answered schema, ledger empty for the day, the
    # site's last snapshot 09-14 (guards refused the pull).
    g = _GH(monkeypatch, ISSUE18_BOT[:1])
    _open_world(monkeypatch, {}, {LAMBTON: VAULT_ROW}, [_issue18()])
    _publish_world(monkeypatch, measured=False, ledger_seq=[{}])
    fi.cmd_publish(None)
    assert not any(a[:2] == ("issue", "close") for a, _, _ in g.calls)
    assert not any("Answered" in b for _, b in g.comments)
    (n, said), = g.comments
    assert fi.AWAITING_SITE in said and "stays open" in said
    # Said once, not every hour.
    g.cmts.append(_c(fi.BOT_MARK + "\n" + said, "2026-09-15T23:00:00Z", cid="aw"))
    fi.cmd_publish(None)
    assert len(g.comments) == 1


def test_publish_answers_a_vault_only_day_once_the_site_has_measured_it(monkeypatch):
    g = _GH(monkeypatch, ISSUE18_BOT[:1])
    _open_world(monkeypatch, {}, {LAMBTON: VAULT_ROW}, [_issue18()])
    _publish_world(monkeypatch, measured=True, ledger_seq=[{}])
    fi.cmd_publish(None)
    assert any(a[:2] == ("issue", "close") and w for a, w, _ in g.calls)
    assert g.comments[-1][1].startswith("Answered.")


def test_publish_leaves_open_a_day_its_own_render_just_flagged(monkeypatch):
    g = _GH(monkeypatch, [])
    iss = _issue18(labels=("flag", "city:lambton", "verdict:technical"))
    _open_world(monkeypatch, {}, {}, [iss])
    gits = _publish_world(monkeypatch, measured=True,
                          ledger_seq=[{}, {LAMBTON: LAMBTON_ENTRIES}], reviewed={LAMBTON})
    fi.cmd_publish(None)
    assert not any(a[:2] == ("issue", "close") for a, _, _ in g.calls)
    assert not any("Answered" in b for _, b in g.comments)


def test_site_measured_reads_the_store_without_writing_it():
    import sqlite3

    class DS:
        pass
    with tempfile.TemporaryDirectory() as tmp:
        ds = DS()
        ds.db_path = os.path.join(tmp, "lambton.db")
        assert fi.site_measured(ds, "2026-09-15") is False  # no store: nothing measured
        assert not os.path.exists(ds.db_path)                # and none created
        conn = sqlite3.connect(ds.db_path)
        conn.execute("CREATE TABLE snapshots (id INTEGER PRIMARY KEY, downloaded TEXT, "
                     "filename TEXT, skipped INTEGER)")
        conn.execute("INSERT INTO snapshots (downloaded, filename, skipped) VALUES "
                     "('2026-09-14T12:00:00', 'lambton-2026-09-14.geojson', 0)")
        conn.commit()
        assert fi.site_measured(ds, "2026-09-15") is False   # the guards refused 09-15
        # The import a day later carries the 09-15 file's date.
        conn.execute("INSERT INTO snapshots (downloaded, filename, skipped) VALUES "
                     "('2026-09-16T12:03:53', 'lambton-2026-09-15.geojson', 0)")
        conn.commit()
        conn.close()
        assert fi.site_measured(ds, "2026-09-15") is True


# ---- `go`: the owner approves Claude's proposal (#78, haliburton 2026-11-14) ----

ISSUE78_REPLY = (
    fi.BOT_MARK + "\nAgreed: the licence block shouldn't change how a day is read.\n\n"
    "**The fix is to make the noise not happen, rather than splitting the verdict.** Re-key "
    "haliburton on the ARN via `tools/recanonicalize.py`, e.g. with proofs.\n\n"
    "Suggested now: reply `hold`. Say go and I'll do the haliburton re-key (backup, "
    "recanonicalize, verify, re-render) next.")


def _issue78(labels=("flag", "needs-operator", "city:haliburton")):
    return {"number": 78, "url": "u78", "slug": "haliburton", "date": "2026-11-14",
            "state": "OPEN", "labels": set(labels), "title": "haliburton 2026-11-14 — mass-added",
            "body": ""}


def _go_world(monkeypatch, cmts, labels=("flag", "needs-operator", "city:haliburton")):
    g = _GH(monkeypatch, cmts)
    _open_world(monkeypatch, {("haliburton", "2026-11-14"): [{}]}, {}, [_issue78(labels)])
    monkeypatch.setattr(fi.flags, "review", lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("go must file nothing")))
    monkeypatch.setattr(fi, "vault_review", lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("go must file nothing")))
    return g


def test_go_is_parsed_as_a_command_not_a_verdict():
    for body in ("go", "Go.", "**go**", "> go", " GO ", "go -- do the re-key",
                 "go ahead\nthe ARN check first"):
        v = fi.parse_verdict(body)
        assert v and v["go"] is True and v["verdict"] is None and v["vault"] is None, body
    assert fi.parse_go("go -- do the re-key")["note"] == "do the re-key"
    assert fi.parse_go("go ahead\nthe ARN check first")["note"] == "ahead the ARN check first"
    assert fi.parse_go("go")["note"] == ""
    for body in ("going to look tomorrow", "good catch", "gone", "go's fine?", "business"):
        assert fi.parse_go(body) is None, body
    # Nothing owner-only can be filed from a go comment.
    assert fi.parse_verdict("go", vault_only=True)["go"] is True


def test_go_is_pending_so_nothing_buries_it_and_it_is_never_unread(monkeypatch):
    cmts = [_c(ISSUE78_REPLY, "2026-12-04T15:22:25Z", cid="reply"),
            _c("go", "2026-12-04T18:00:00Z", cid="go")]
    # open's reopen / widen waits on it like any answer.
    assert fi.pending_operator_comment(cmts)["id"] == "go"
    assert fi.pending_commands(cmts) == (None, cmts[1])
    _go_world(monkeypatch, cmts)
    (item,) = fi._inbox()
    assert item["kind"] == "go" and item["comment_id"] == "go"
    assert item["proposal"] == ("Say go and I'll do the haliburton re-key (backup, "
                                "recanonicalize, verify, re-render) next.")
    assert fi._inbox(go=False) == []


def test_go_apply_labels_replies_once_and_files_nothing(monkeypatch):
    cmts = [_c(ISSUE78_REPLY, "2026-12-04T15:22:25Z", cid="reply"),
            _c("**go** -- ARN check first", "2026-12-04T18:00:00Z", cid="go")]
    g = _go_world(monkeypatch, cmts)
    fi.cmd_apply(type("A", (), {"json": False})())
    assert g.relabels == [(78, ["go"], ["needs-triage", "needs-operator"])]
    (n, said), = g.comments
    assert n == 78 and fi.GO_MARK in said
    assert "> Say go and I'll do the haliburton re-key" in said
    assert "Your note: ARN check first" in said
    assert "I could not read a verdict" not in said
    assert "Claude's reading: **" not in said  # a later bare word must not adopt it
    when = fi.next_monthly_discussion()
    assert f"{when:%Y-%m-%d}" in said and "18:30" in said
    # The reply un-pends the go, and the labelled issue is not triage either.
    g.cmts.append(_c(fi.BOT_MARK + "\n" + said, "2026-12-04T22:00:00Z", cid="ack"))
    _open_world(monkeypatch, {("haliburton", "2026-11-14"): [{}]}, {},
                [_issue78(("flag", "needs-triage", "go", "city:haliburton"))])
    assert fi._inbox() == []
    fi.cmd_apply(type("A", (), {"json": False})())
    assert len(g.comments) == 1  # one reply, not one per pass


def test_go_finds_no_proposal_in_its_own_reply_or_after_itself():
    ack = _c(fi.BOT_MARK + "\n" + fi.go_reply("Say go and I'll re-key.", ""),
             "2026-12-05T00:00:00Z", cid="ack")
    assert fi.proposal_to_approve([ack]) is None
    later = _c(ISSUE78_REPLY, "2026-12-06T00:00:00Z", cid="later")
    assert fi.proposal_to_approve([later], before="2026-12-05T00:00:00Z") is None
    # With no "Say go", the reading's "What would settle it" sentence stands.
    assert fi.proposal_to_approve([_c(ISSUE5_READING, "2026-09-10T22:04:29Z")]) == (
        "What would settle it: confirm this is that same re-survey stream, then it "
        "publishes collapsed as Location Adjustments.")
    assert "no proposal" in fi.go_reply(None, "")


def test_hold_and_go_between_two_passes_are_both_handled(monkeypatch):
    cmts = [_c(ISSUE78_REPLY, "2026-12-04T15:22:25Z", cid="reply"),
            _c("hold -- the ~150 real rows must publish", "2026-12-04T18:00:00Z", cid="hold"),
            _c("go", "2026-12-04T18:01:00Z", cid="go")]
    g = _go_world(monkeypatch, cmts)
    kinds = sorted(it["kind"] for it in fi._inbox())
    assert kinds == ["go", "operator"]
    fi.cmd_apply(type("A", (), {"json": False})())
    said = [b for _, b in g.comments]
    assert len(said) == 2
    assert any(b.startswith("Held open") for b in said) and any(fi.GO_MARK in b for b in said)


def test_go_beside_a_technical_left_for_claude_labels_without_burying_it(monkeypatch, capsys):
    cmts = [_c(ISSUE78_REPLY, "2026-12-04T15:22:25Z", cid="reply"),
            _c("go", "2026-12-04T18:00:00Z", cid="go"),
            _c("technical: apostrophe restyle", "2026-12-04T18:01:00Z", cid="tech")]
    g = _go_world(monkeypatch, cmts)
    fi.cmd_apply(type("A", (), {"json": True})())
    assert g.relabels == [(78, ["go"], ["needs-triage", "needs-operator"])]
    assert g.comments == []  # Claude still reads the technical as pending
    left = fi._inbox(go=False)
    assert [it["kind"] for it in left] == ["operator"] and left[0]["verdict"] == "technical"


def test_headless_inbox_never_carries_a_go(monkeypatch, capsys):
    cmts = [_c(ISSUE78_REPLY, "2026-12-04T15:22:25Z", cid="reply"),
            _c("go", "2026-12-04T18:00:00Z", cid="go")]
    _go_world(monkeypatch, cmts)
    import json
    fi.cmd_inbox(type("A", (), {"json": True, "limit": 4})())
    assert json.loads(capsys.readouterr().out) == []
    fi.cmd_inbox(type("A", (), {"json": False, "limit": 4})())  # what the prompt runs
    out = capsys.readouterr().out
    assert "#78" not in out and "inbox empty" in out
    fi.cmd_inbox(type("A", (), {"json": False, "limit": 0})())  # interactive: said apart
    assert "#78" in capsys.readouterr().out


def test_next_monthly_discussion_is_the_last_sunday_at_18_30():
    from datetime import date, datetime
    f = fi.next_monthly_discussion
    assert f(datetime(2026, 12, 4, 9, 0)) == date(2026, 12, 27)
    assert f(datetime(2026, 12, 27, 18, 0)) == date(2026, 12, 27)   # the day itself, before
    assert f(datetime(2026, 12, 27, 18, 30)) == date(2026, 12, 27)
    assert f(datetime(2026, 12, 27, 19, 0)) == date(2027, 1, 31)    # past 18:30: next month
    assert f(datetime(2026, 12, 29, 9, 0)) == date(2027, 1, 31)     # across the year
    assert f(datetime(2027, 2, 1, 9, 0)) == date(2027, 2, 28)
    assert f(datetime(2026, 11, 30, 9, 0)) == date(2026, 12, 27)    # Nov 29 has passed


def test_approved_lists_go_issues_of_both_kinds(monkeypatch, capsys):
    monkeypatch.setattr(fi, "gh_json", lambda *a: [
        {"number": 90, "title": "wps: source down", "url": "u90",
         "labels": [{"name": "source-down"}, {"name": "go"}]},
        {"number": 78, "title": "haliburton 2026-11-14", "url": "u78",
         "labels": [{"name": "flag"}, {"name": "go"}]}])
    fi.cmd_approved(type("A", (), {"json": False})())
    out = capsys.readouterr().out
    assert out.index("#78 [flag]") < out.index("#90 [source-alert]") and "u90" in out


# ---- the footer, and the guide it points to ----

FLAG_WORDS = ("`business`", "`technical`", "`bug`", "`hold`", "`standing", "`go`",
              "`vault:", "`rule:")


def test_the_footer_names_every_word_and_links_the_guide():
    full = fi._how_to_answer(vault_flagged=True, vault_only=False)
    for w in FLAG_WORDS:
        assert w in full, w
    assert fi.GUIDE in full and "07:00" in full and "17:00" in full
    assert "hourly" not in full and "18:00" not in full
    assert full.startswith("## How to answer")
    assert len(full.strip().splitlines()) <= 16  # compact: the guide holds the rest
    assert "`vault:" not in fi._how_to_answer(vault_flagged=False, vault_only=False)
    vo = fi._how_to_answer(vault_flagged=True, vault_only=True)
    for w in ("`artifact`", "`schema`", "`real`", "`hold`", "`go`"):
        assert w in vo, w
    assert "`business`" not in vo and fi.GUIDE in vo
    alert = fi.alert_footer()
    for w in ("`discover`", "`go`", "`hold`"):
        assert w in alert, w
    assert fi.GUIDE in alert and alert.startswith(fi.ALERT_FOOTER_MARK)


def test_the_guide_explains_every_word_and_the_mixed_day():
    text = open(os.path.join(ROOT, "FLAGS-GUIDE.md"), encoding="utf-8").read()
    for w in FLAG_WORDS + ("`discover`", "`real`", "`schema`", "`artifact`"):
        assert w in text, w
    assert "## Mixed days" in text and "haliburton 2026-11-14" in text
    assert "07:00 and 17:00" in text and "90 days" in text and "180 days" in text
    assert "95%" in text and "last Sunday" in text


def test_no_stale_pass_times_in_the_tools():
    for rel in ("tools/flag_issues.py", "tools/source_alerts.py",
                ".claude/skills/review-flags/SKILL.md"):
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        assert "18:00" not in text and "hourly" not in text.lower(), rel


def test_a_multi_event_day_points_at_mixed_days():
    body = fi.build_body("lambton", "2026-09-15", LAMBTON_ENTRIES, None, None, brief="(b)")
    assert "#mixed-days" in body and "file them apart on the laptop" not in body


# ---- late entries: a day measured again after its issue was answered (#52) ----

PEEL = ("peel-region", "2026-10-24")
HOUSE = {"slug": PEEL[0], "date": PEEL[1], "signature": "mass-modified", "fields": ["HOUSESTYLE"],
         "scope": "46,634 rows changed the same field set [HOUSESTYLE]", "status": "reviewed"}
STREETTYPE = {"slug": PEEL[0], "date": PEEL[1], "signature": "mass-modified",
              "fields": ["STREETTYPE"], "status": "open",
              "scope": "92 rows changed the same field set [STREETTYPE]"}


def _issue52(state="CLOSED", labels=("flag", "city:peel-region", "sig:mass-modified",
                                     "verdict:technical"), shown=(HOUSE,)):
    return {"number": 52, "url": "u52", "slug": PEEL[0], "date": PEEL[1], "state": state,
            "labels": set(labels), "title": "peel-region 2026-10-24 — mass-modified: HOUSESTYLE",
            "body": fi.build_body(*PEEL, list(shown), None, None, brief="b")}


def test_issue_52_a_late_entry_reopens_retitles_and_queues_the_day(monkeypatch):
    g = _GH(monkeypatch, [_c(fi.BOT_MARK + "\nAnswered.", "2026-10-26T13:46:00Z")])
    iss = _issue52()
    _open_world(monkeypatch, {PEEL: [STREETTYPE]}, {}, [iss])
    fi.cmd_open(None)
    kinds = [a[:2] for a, _, _ in g.calls]
    assert kinds == [("issue", "reopen"), ("issue", "edit")]  # the body last: it marks it shown
    edit, wrote, body = g.calls[-1]
    assert wrote and edit[edit.index("--title") + 1].endswith("mass-modified: STREETTYPE")
    assert "**mass-modified [STREETTYPE]** -- 92 rows" in body and "HOUSESTYLE" not in body
    (n, add, remove), = g.relabels
    assert n == 52 and add == ["needs-triage"] and remove == ["verdict:technical"]
    (n, said), = g.comments
    assert said.startswith("Reopened: this day was measured again and has a new entry")
    assert "[STREETTYPE]** -- 92 rows" in said and "HOUSESTYLE" not in said
    assert "already filed here stand" in said
    # The new state is in the triage queue, and the next pass says nothing more.
    iss.update(state="OPEN", body=body, labels=(iss["labels"] | set(add)) - set(remove))
    (item,) = fi._inbox()
    assert item["kind"] == "triage" and item["number"] == 52
    g.calls.clear(); g.comments.clear(); g.relabels.clear()
    fi.cmd_open(None)
    assert not (g.calls or g.comments or g.relabels)


@pytest.mark.parametrize("label", ["needs-operator", "verdict:technical"])
def test_a_late_entry_on_an_open_issue_is_queued_without_a_reopen(monkeypatch, label):
    # brampton 11-22: filed or waiting on the owner, never closed, nothing said.
    g = _GH(monkeypatch)
    _open_world(monkeypatch, {PEEL: [STREETTYPE]}, {},
                [_issue52(state="OPEN", labels=("flag", "city:peel-region", label))])
    fi.cmd_open(None)
    assert [a[:2] for a, _, _ in g.calls] == [("issue", "edit")]
    (_, add, remove), = g.relabels
    assert "needs-triage" in add and remove == [label]
    assert g.comments[0][1].startswith("This day was measured again")


@pytest.mark.parametrize("body", ["technical: street types", "what is this one?"])
def test_late_entries_wait_for_the_owners_comment(monkeypatch, body):
    g = _GH(monkeypatch, [_c(body, "2026-12-05T10:00:00Z", cid="owner")])
    _open_world(monkeypatch, {PEEL: [STREETTYPE]}, {}, [_issue52()])
    fi.cmd_open(None)
    assert not (g.calls or g.comments or g.relabels)


def test_late_entries_wait_when_the_vault_cannot_be_asked(monkeypatch):
    g = _GH(monkeypatch)
    _open_world(monkeypatch, {PEEL: [STREETTYPE]}, None, [_issue52()])
    fi.cmd_open(None)
    assert not (g.calls or g.comments or g.relabels)


def test_an_issue_closed_by_hand_with_nothing_new_keeps_the_old_reply(monkeypatch):
    g = _GH(monkeypatch)
    _open_world(monkeypatch, {PEEL: [STREETTYPE]}, {}, [_issue52(shown=(STREETTYPE,))])
    fi.cmd_open(None)
    assert [a[:2] for a, _, _ in g.calls] == [("issue", "reopen")]
    assert "still open in the ledger" in g.comments[0][1] and not g.relabels


def test_refresh_leaves_a_late_entry_for_open_to_announce(monkeypatch):
    g = _refresh_world(monkeypatch, [_issue52(state="OPEN")], [], [HOUSE, STREETTYPE])
    fi.cmd_refresh_bodies(type("A", (), {"dry_run": False})())
    assert not g.calls


# ---- refresh-bodies ----

def _refresh_world(monkeypatch, flag_issues, alerts, ledger, vault=None):
    g = _GH(monkeypatch, [])
    monkeypatch.setattr(fi, "list_issues", lambda state="all": flag_issues)
    monkeypatch.setattr(fi, "vault_changes", lambda days=400: {} if vault is None else vault)
    monkeypatch.setattr(fi.flags, "load_ledger", lambda *a, **k: ledger)
    monkeypatch.setattr(fi, "_brief_text", lambda slug, date: (_ for _ in ()).throw(
        AssertionError("refresh reuses the brief in the body")))
    monkeypatch.setattr(fi, "gh_json", lambda *a: [r for r in alerts if f"source-{r['kind']}" in a])
    return g


def _old_flag_body(entries):
    body = fi.build_body("lambton", "2026-09-15", entries, None, None, brief="the old brief")
    i = body.index("## How to answer")
    j = body.index("<details>")
    old_footer = ("## How to answer\nComment with one of these words...\n\nOnly the repository "
                  "owner's comments are read. The hourly task (18:00 to 22:00) files it.\n")
    return body[:i] + old_footer + "\n" + body[j:]


def test_refresh_rewrites_only_what_differs_and_keeps_brief_and_markers(monkeypatch):
    # Filed but not yet published: the entries are reviewed, the issue is open.
    filed = [{**e, "status": "reviewed"} for e in LAMBTON_ENTRIES]
    stale = {**_issue18(labels=("flag", "city:lambton")),
             "body": _old_flag_body(LAMBTON_ENTRIES).replace(
                 "-->", "-->\n<!-- awaiting-site -->", 1)}
    alert_old = {"kind": "down", "number": 40,
                 "body": "<!-- source-alert: down wps -->\n<!-- flag-bot -->\nEvery pull failed."}
    g = _refresh_world(monkeypatch, [stale], [alert_old], filed)
    fi.cmd_refresh_bodies(type("A", (), {"dry_run": False})())
    edits = {a[2]: i for a, w, i in g.calls if a[:2] == ("issue", "edit") and w}
    assert set(edits) == {"18", "40"}
    new = edits["18"]
    assert new.startswith("<!-- flag-day: lambton 2026-09-15 -->\n<!-- awaiting-site -->")
    assert "Flagged by the vault alone" not in new and "824 added in one day" in new
    assert "the old brief" in new and fi.GUIDE in new and "hourly" not in new
    a = edits["40"]
    assert a.startswith("<!-- source-alert: down wps -->\n<!-- flag-bot -->\nEvery pull failed.")
    assert a.rstrip().endswith(fi.alert_footer().rstrip())
    # A second run over what the first wrote changes nothing.
    stale["body"], alert_old["body"] = new + "\n", a.replace("\n", "\r\n")
    g.calls.clear()
    fi.cmd_refresh_bodies(type("A", (), {"dry_run": False})())
    assert not g.calls


def test_refresh_dry_run_writes_nothing_and_an_unreachable_vault_skips_flags(monkeypatch, capsys):
    stale = {**_issue18(labels=("flag", "city:lambton")), "body": _old_flag_body(LAMBTON_ENTRIES)}
    g = _refresh_world(monkeypatch, [stale], [], LAMBTON_ENTRIES)
    fi.cmd_refresh_bodies(type("A", (), {"dry_run": True})())
    assert not g.calls and "would edit #18" in capsys.readouterr().out
    monkeypatch.setattr(fi, "vault_changes", lambda days=400: None)
    fi.cmd_refresh_bodies(type("A", (), {"dry_run": False})())
    assert not g.calls and "vault unreachable" in capsys.readouterr().out


def test_refresh_leaves_a_vault_only_issue_with_new_site_events_to_open(monkeypatch):
    iss = {**_issue18(), "body": "<!-- flag-day: lambton 2026-09-15 -->\nold"}
    g = _refresh_world(monkeypatch, [iss], [], LAMBTON_ENTRIES)
    fi.cmd_refresh_bodies(type("A", (), {"dry_run": False})())
    assert not g.calls


def test_a_vault_line_alone_answers_the_vault():
    v = fi.parse_verdict("vault: real")
    assert v["vault"] == "real" and v["verdict"] is None and v["bare"]
    v = fi.parse_verdict("**vault: schema** fields came and went")
    assert v["vault"] == "schema" and v["note"] == "fields came and went" and not v["bare"]
    assert fi.parse_verdict("vault is weird today") is None


def _reading_comment(word, when="2026-12-01T00:00:00Z"):
    return {"body": fi.BOT_MARK + f"\nClaude's reading: **{word}**, but this verdict is yours.\n\n"
                    "Points corrected street by street.\n\nReply `x` alone to agree.",
            "createdAt": when, "author": {"login": "skfd"}}


def test_a_bare_vault_word_agrees_with_its_paired_reading():
    src = {"createdAt": "2026-12-02T00:00:00Z"}
    v = fi.adopt_reading(fi.parse_verdict("vault: real"), [_reading_comment("business")], src)
    assert not v.get("error") and "Points corrected" in v["note"]
    v = fi.adopt_reading(fi.parse_verdict("real"), [_reading_comment("technical")], src)
    assert v.get("error")


def test_a_bare_vault_word_matching_the_filed_verdict_is_accepted():
    src = {"createdAt": "2026-12-02T00:00:00Z"}
    v = fi.adopt_reading(fi.parse_verdict("vault: real"), [_reading_comment("technical")], src,
                         labels={"flag", "verdict:business"})
    assert not v.get("error") and "business" in v["note"]


def test_a_mention_puts_the_owner_first_and_a_plain_comment_does_not(monkeypatch):
    sent = []
    monkeypatch.setattr(fi, "gh", lambda *a, **k: sent.append(a[a.index("--body") + 1]))
    fi.comment(5, "a decision is waiting", mention=True)
    fi.comment(5, "filed")
    assert sent[0].startswith(fi.BOT_MARK) and "@skfd a decision is waiting" in sent[0]
    assert "@" not in sent[1].replace(fi.BOT_MARK, "")
