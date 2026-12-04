"""Source alerts open one issue per condition per city and close it by themselves."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))

import source_alerts as sa  # noqa: E402

DOWN = {"wps": {"days": 15, "since": "2026-10-02", "last_good": "2026-10-01",
                "detail": "arcgis error 500: Service not started"}}
STALE = {"peel-region": {"since": "2026-06-27", "days": 111, "pulls": 107}}


def test_new_conditions_open_and_existing_issues_are_left_alone():
    acts = sa.plan(DOWN, STALE, open_down={}, open_stale={"peel-region": 41})
    assert [(v, k, s) for v, k, s, _ in acts] == [("open", "down", "wps")]
    title, body = acts[0][3]
    assert title == "wps: source down since 2026-10-02"
    assert "<!-- source-alert: down wps -->" in body
    assert "15 pull days" in body and "Service not started" in body


def test_a_recovered_city_closes_its_issue():
    acts = sa.plan({}, {}, open_down={"wps": 40}, open_stale={"peel-region": 41})
    assert [(v, k, s, p) for v, k, s, p in acts] == [
        ("close", "down", "wps", 40), ("close", "stale", "peel-region", 41)]


def test_the_marker_round_trips():
    _, body = sa._down_issue("west-parry-sound", DOWN["wps"])
    assert list(sa._marked_slugs(body, "down")) == ["west-parry-sound"]
    assert list(sa._marked_slugs(body, "stale")) == []


def test_alert_bodies_end_with_the_answer_footer():
    for _, body in (sa._down_issue("wps", DOWN["wps"]),
                    sa._stale_issue("peel-region", STALE["peel-region"])):
        assert body.endswith(sa.fi.alert_footer())
        assert "`discover`" in body and "FLAGS-GUIDE.md" in body
        # refresh-bodies finds it current, so a fresh issue is never rewritten
        assert sa.fi._same_text(body, sa.fi.refreshed_alert_body(body))


def test_quiet_hours_touch_nothing(monkeypatch, capsys):
    class _Night:
        @staticmethod
        def now():
            from datetime import datetime
            return datetime(2026, 10, 17, 3, 0)

    monkeypatch.setattr(sa, "datetime", _Night)
    monkeypatch.setattr(sa, "collect", lambda: (_ for _ in ()).throw(AssertionError))
    sa.sync()
    assert "quiet hours" in capsys.readouterr().out


# ---- the owner's answers: discover / hold / go ----

import json  # noqa: E402
import re  # noqa: E402
from datetime import date, datetime  # noqa: E402

import pytest  # noqa: E402

import flag_issues as fi  # noqa: E402

OWNER = {"login": fi.OWNER_LOGIN}
STRANGER = {"login": "someone-else"}


def _c(cid, at, body, author=OWNER):
    return {"id": cid, "createdAt": at, "body": body, "author": author, "url": f"u/{cid}"}


def _bot(cid, at, body):
    return _c(cid, at, fi.BOT_MARK + "\n" + body)


def _issue(number, kind, slug, labels=()):
    return {"number": number, "url": f"https://x/{number}",
            "body": f"<!-- source-alert: {kind} {slug} -->\n{fi.BOT_MARK}\ntext",
            "labels": [{"name": f"source-{kind}"}] + [{"name": l} for l in labels]}


class FakeGitHub:
    """Open alert issues and their comments; records writes; never reaches gh."""

    def __init__(self, monkeypatch, issues, cmts):
        self.issues = {i["number"]: i for i in issues}
        self.cmts = cmts
        self.posted, self.labels = [], []

        def no_gh(*a, **k):
            raise AssertionError(f"live gh call: {a}")

        monkeypatch.setattr(fi, "gh", no_gh)
        monkeypatch.setattr(fi, "gh_json", self.gh_json)
        monkeypatch.setattr(fi, "comments", lambda n: list(self.cmts.get(n, [])))
        monkeypatch.setattr(fi, "comment", lambda n, body: self.posted.append((n, body)))
        monkeypatch.setattr(fi, "relabel", lambda n, add=(), remove=(): self.labels.append(
            (n, sorted(add), sorted(remove))))
        monkeypatch.setattr(sa, "ensure_labels", lambda: None)

    def gh_json(self, *args):
        if args[:2] == ("issue", "list"):
            lab = args[args.index("--label") + 1]
            return [i for i in self.issues.values()
                    if lab in {l["name"] for l in i["labels"]}]
        if args[:2] == ("issue", "view"):
            return self.issues[int(args[2])]
        raise AssertionError(args)


@pytest.mark.parametrize("body, word, note", [
    ("discover", "discover", ""),
    ("Discover: try the county portal", "discover", "try the county portal"),
    ("**go**, re-point it", "go", "re-point it"),
    ("GO", "go", ""),
    ("_hold_ waiting on the GIS reply\nthey said next week", "hold",
     "waiting on the GIS reply they said next week"),
    ("> go -- approved", "go", "approved"),
])
def test_alert_words_are_read_like_verdicts(body, word, note):
    assert sa.parse_command(body) == {"word": word, "note": note}


@pytest.mark.parametrize("body", ["going to look later", "discovery is slow", "goes",
                                  "what is this?", "", "business: x"])
def test_other_comments_are_not_alert_words(body):
    assert sa.parse_command(body) is None


def test_inbox_reads_only_the_owner_and_only_since_the_bot_spoke(monkeypatch):
    FakeGitHub(monkeypatch, [_issue(84, "stale", "sarnia"), _issue(83, "stale", "halton-hills"),
                             _issue(40, "down", "wps")], {
        # answered: the owner's discover is older than the bot's reply
        84: [_c(1, "2026-12-01T10:00:00Z", "discover"),
             _bot(2, "2026-12-01T17:00:00Z", "Discovery queued")],
        # a stranger's go never counts; the owner's newest word wins
        83: [_c(3, "2026-12-02T09:00:00Z", "hold"),
             _c(4, "2026-12-02T10:00:00Z", "go: re-point", author=STRANGER),
             _c(5, "2026-12-02T11:00:00Z", "**discover** look at the town portal"),
             _c(6, "2026-12-02T12:00:00Z", "thanks")],
        40: [_c(7, "2026-12-03T08:00:00Z", "what happened here?")],
    })
    items = sa.inbox()
    assert [(i["number"], i["slug"], i["kind"], i["word"], i["note"], i["comment_id"])
            for i in items] == [(83, "halton-hills", "stale", "discover", "look at the town portal", 5)]


def test_bot_comments_are_never_commands(monkeypatch):
    FakeGitHub(monkeypatch, [_issue(84, "stale", "sarnia")],
               {84: [_bot(1, "2026-12-01T10:00:00Z", "go")]})
    assert sa.inbox() == []


def _three_pending(monkeypatch, queued=()):
    issues = [_issue(10, "stale", "a-town"), _issue(11, "down", "b-city", labels=("on-hold",)),
              _issue(12, "stale", "c-county", labels=("go", "discovering"))]
    issues += [_issue(n, "stale", f"q{n}", labels=("discovering",)) for n in queued]
    gh = FakeGitHub(monkeypatch, issues, {
        10: [_c(1, "2026-12-02T09:00:00Z", "discover: check the region")],
        11: [_c(2, "2026-12-02T09:00:00Z", "go")],
        12: [_c(3, "2026-12-02T09:00:00Z", "hold: asked the clerk")],
    })
    monkeypatch.setattr(sa, "next_discussion", lambda: datetime(2026, 12, 27, 18, 30))
    return gh


def test_ack_answers_each_word_with_its_label_and_reply(monkeypatch):
    gh = _three_pending(monkeypatch)
    assert sa.ack(force=True) == 0
    assert gh.labels == [(10, ["discovering"], []),
                         (11, ["go"], ["on-hold"]),
                         (12, ["on-hold"], ["discovering", "go"])]
    posted = dict(gh.posted)
    assert posted[10].startswith(sa.DISCOVER_MARK)
    assert "Discovery queued for this pass" in posted[10]
    assert "Owner's note: check the region" in posted[10]
    assert ("queued for the next interactive session; the monthly discussion runs "
            "Sunday 2026-12-27, 18:30") in posted[11]
    assert "Held at the owner's request" in posted[12] and "cancelled" in posted[12]
    assert "asked the clerk" in posted[12]


def test_a_discover_past_the_per_pass_cap_says_so(monkeypatch):
    gh = _three_pending(monkeypatch, queued=(20, 21))
    sa.ack(force=True)
    assert "queued for a coming pass" in dict(gh.posted)[10]


def test_a_discover_is_labelled_before_it_is_answered(monkeypatch):
    # If the reply fails, the request must still be visible next pass: the
    # label is on, and no bot comment has consumed the owner's word.
    gh = _three_pending(monkeypatch)

    def boom(n, body):
        raise RuntimeError("gh down")

    monkeypatch.setattr(fi, "comment", boom)
    assert sa.ack(force=True) == 1
    assert gh.labels[0] == (10, ["discovering"], [])


def test_ack_with_nothing_pending_writes_nothing(monkeypatch, capsys):
    gh = FakeGitHub(monkeypatch, [_issue(84, "stale", "sarnia")], {})
    monkeypatch.setattr(sa, "ensure_labels", lambda: (_ for _ in ()).throw(AssertionError))
    assert sa.ack(force=True) == 0
    assert gh.posted == [] and gh.labels == []


def test_the_queue_lists_discovering_issues_with_the_owners_note(monkeypatch):
    FakeGitHub(monkeypatch, [_issue(84, "stale", "sarnia", labels=("discovering",)),
                             _issue(83, "stale", "halton-hills"),
                             _issue(40, "down", "wps", labels=("discovering",)),
                             _issue(50, "stale", "x", labels=("discovered",))], {
        84: [_bot(1, "2026-12-01T10:00:00Z",
                  sa.DISCOVER_MARK + "\nDiscovery queued\n\nOwner's note: the county layer")],
    })
    q = sa.discover_queue()
    assert [(i["number"], i["slug"], i["kind"], i["note"]) for i in q] == [
        (40, "wps", "down", ""), (84, "sarnia", "stale", "the county layer")]
    assert [i["number"] for i in sa.discover_queue(limit=1)] == [40]


def test_the_queue_json_is_ascii_for_windows_powershell(monkeypatch, capsys):
    FakeGitHub(monkeypatch, [_issue(84, "stale", "sarnia", labels=("discovering",))], {
        84: [_bot(1, "2026-12-01T10:00:00Z", sa.DISCOVER_MARK + "\nx\n\nOwner's note: Sault Ste. Marie – côte")]})
    sa.main(["discover-queue", "--json", "--limit", "2"])
    out = capsys.readouterr().out
    assert out.isascii()
    assert json.loads(out)[0]["note"] == "Sault Ste. Marie – côte"


def test_post_discovery_posts_the_report_then_swaps_the_label(monkeypatch, tmp_path):
    gh = FakeGitHub(monkeypatch, [_issue(84, "stale", "sarnia", labels=("discovering",))], {})
    report = tmp_path / "discover-sarnia.md"
    report.write_bytes("﻿Frozen since 2026-08-20.\r\n\r\nReply `go` to approve: re-point.\r\n"
                       .encode("utf-8"))
    sa.post_discovery(84, str(report))
    (n, body), = gh.posted
    assert n == 84 and "Discovery report: sarnia" in body
    assert "Frozen since 2026-08-20.\n\nReply `go` to approve" in body and "\r" not in body
    assert gh.labels == [(84, ["discovered"], ["discovering"])]


def test_post_discovery_refuses_a_missing_report_and_leaves_it_queued(monkeypatch, tmp_path):
    gh = FakeGitHub(monkeypatch, [_issue(84, "stale", "sarnia", labels=("discovering",))], {})
    empty = tmp_path / "empty.md"
    empty.write_text("  \n", encoding="utf-8")
    for path in (str(tmp_path / "missing.md"), str(empty)):
        with pytest.raises(SystemExit):
            sa.post_discovery(84, path)
    assert gh.posted == [] and gh.labels == []


def test_a_failed_run_is_noted_and_unqueued(monkeypatch):
    gh = FakeGitHub(monkeypatch, [_issue(84, "stale", "sarnia", labels=("discovering",))], {})
    sa.post_discovery(84, None, failed="the run hit its 15-minute limit before writing a report")
    (n, body), = gh.posted
    assert "did not finish: the run hit its 15-minute limit" in body and "`discover`" in body
    assert gh.labels == [(84, [], ["discovering"])]


def test_post_discovery_only_touches_alert_issues(monkeypatch, tmp_path):
    flag = {"number": 9, "body": "<!-- flag-day: sarnia 2026-12-01 -->", "labels": [{"name": "flag"}]}
    gh = FakeGitHub(monkeypatch, [flag], {})
    report = tmp_path / "r.md"
    report.write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit):
        sa.post_discovery(9, str(report))
    assert gh.posted == []


@pytest.mark.parametrize("now, expect", [
    (datetime(2026, 12, 4, 7, 0), date(2026, 12, 27)),     # ordinary day
    (datetime(2026, 12, 27, 17, 0), date(2026, 12, 27)),   # the day itself, before 18:30
    (datetime(2026, 12, 27, 18, 30), date(2027, 1, 31)),   # the day itself, at 18:30
    (datetime(2026, 12, 28, 7, 0), date(2027, 1, 31)),     # day after, across the year
    (datetime(2027, 2, 1, 7, 0), date(2027, 2, 28)),       # February ending on a Sunday
    (datetime(2026, 11, 29, 19, 0), date(2026, 12, 27)),   # last Sunday of Nov, after
])
def test_the_monthly_discussion_is_the_last_sunday_at_1830(now, expect):
    got = sa._own_next_discussion(now)
    assert got.date() == expect and (got.hour, got.minute) == (18, 30)
    assert got.weekday() == 6


def test_the_live_date_helper_is_callable_with_no_arguments():
    # ack calls next_discussion() bare. The other tests patch it; this one does
    # not, so a flag_issues.next_discussion_date that wants an argument (or
    # returns something odd) fails here rather than on every `go` in production.
    text = sa._when(sa.next_discussion())
    assert re.search(r"\d{4}-\d{2}-\d{2}", text) and "18:30" in text


def test_quiet_hours_answer_nothing(monkeypatch, capsys):
    class _Night:
        @staticmethod
        def now():
            return datetime(2026, 12, 4, 3, 0)

    gh = _three_pending(monkeypatch)
    monkeypatch.setattr(sa, "datetime", _Night)
    assert sa.ack() == 0
    assert gh.posted == [] and gh.labels == []
    assert "quiet hours" in capsys.readouterr().out
