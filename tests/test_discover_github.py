"""Exercise issue selection without contacting GitHub."""

from datetime import datetime, timezone

from agent_tools import discover_github as discovery


def test_discovery_skips_attempted_and_linked_issues(tmp_path, monkeypatch):
    log = tmp_path / "runs_log.jsonl"
    log.write_text('{"issue_key":"org/project#1"}\ninvalid\n{"issue_key":"org/project#1"}\n')
    attempted = discovery.load_attempted_keys(log)
    assert attempted == {"org/project#1"}
    now = datetime.now(timezone.utc).isoformat()
    repo = discovery.GITHUB_API + "/repos/org/project"
    issues = [
        {
            "number": n,
            "title": "Fix empty input in tokenizer",
            "html_url": f"https://github.com/org/project/issues/{n}",
            "repository_url": repo,
            "updated_at": now,
        }
        for n in range(1, 5)
    ]
    timelines = set()

    def fake_get(url, token):
        if "/search/issues?" in url:
            return {"items": issues}
        if "/issues?state=open" in url:
            return []
        if url == repo:
            return {"language": "Python", "stargazers_count": 20, "pushed_at": now}
        if "/timeline?" in url:
            number = int(url.split("/")[-2])
            timelines.add(number)
            if number == 2:
                source = {"issue": {"pull_request": {"url": "pr"}}}
                return [{"event": "cross-referenced", "source": source}]
            return []
        if "/pulls?" in url:
            return [{"body": "Fixes #3 and #40"}]
        raise AssertionError(url)

    monkeypatch.setattr(discovery, "github_get", fake_get)
    monkeypatch.setattr(discovery.time, "sleep", lambda seconds: None)
    candidates, warning = discovery.search_candidate_issues(None, attempted, 1, 100, 30, 5)
    assert warning is None
    assert [row["issue_key"] for row in candidates] == ["org/project#4"]
    assert 1 not in timelines
