import json
import os
import re
import urllib.request
from datetime import datetime, timezone

LOGIN = os.environ.get("GH_LOGIN", "alexlevn")
TOKEN = os.environ.get("GH_PAT") or os.environ["GITHUB_TOKEN"]
README = "README.md"

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalRepositoryContributions
      totalPullRequestContributions
      totalIssueContributions
      commitContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner }
      }
    }
  }
}
"""


def fetch(start, end):
    body = json.dumps({
        "query": QUERY,
        "variables": {
            "login": LOGIN,
            "from": start.isoformat(),
            "to": end.isoformat(),
        },
    }).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]["user"]["contributionsCollection"]


def build_block(c, now):
    commits = c["totalCommitContributions"]
    repos_with_commits = len(c["commitContributionsByRepository"])
    created = c["totalRepositoryContributions"]
    prs = c["totalPullRequestContributions"]
    issues = c["totalIssueContributions"]
    month = now.strftime("%B %Y")
    lines = [
        f'alex@github:~$ ./activity --month "{month}"',
        f"[+] Created {commits:,} commits in {repos_with_commits:,} repositories",
        f"[+] Created {created:,} repositories",
        f"[+] Opened {prs:,} pull requests",
        f"[+] Opened {issues:,} issues",
        f"[i] updated {now.strftime('%Y-%m-%d %H:%M')} UTC",
        "alex@github:~$ _",
    ]
    return "```text\n" + "\n".join(lines) + "\n```"


def main():
    now = datetime.now(timezone.utc)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    block = build_block(fetch(start, now), now)
    with open(README, encoding="utf-8") as f:
        text = f.read()
    pattern = r"(<!--ACTIVITY:START-->\n).*?(\n<!--ACTIVITY:END-->)"
    new_text, n = re.subn(pattern, lambda m: m.group(1) + block + m.group(2), text, flags=re.S)
    if n != 1:
        raise SystemExit("Marker ACTIVITY not found in README.md")
    with open(README, "w", encoding="utf-8") as f:
        f.write(new_text)


if __name__ == "__main__":
    main()
