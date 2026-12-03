"""Draw a small GitHub stats card (replaces the public github-readme-stats service).

Usage: GITHUB_TOKEN=... python stats.py <user> <out.svg>
"""
import json
import os
import sys
import urllib.request

USER, OUT = sys.argv[1], sys.argv[2]

QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{totalCommitContributions restrictedContributionsCount}
  pullRequests{totalCount}
  merged:pullRequests(states:MERGED){totalCount}
  issues{totalCount}
  repositoriesContributedTo(first:1, contributionTypes:[COMMIT,ISSUE,PULL_REQUEST,REPOSITORY]){totalCount}
}}"""

# octicon paths (16px): history, git-pull-request, git-merge, issue-opened, repo
ICONS = {
    "commits": "M1.643 3.143 .427 1.927A.25.25 0 0 0 0 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 0 0 .177-.427L2.715 4.215a6.5 6.5 0 1 1-1.18 4.458.75.75 0 1 0-1.493.154 8.001 8.001 0 1 0 1.6-5.684ZM7.75 4a.75.75 0 0 1 .75.75v2.992l2.028.812a.75.75 0 0 1-.557 1.392l-2.5-1A.751.751 0 0 1 7 8.25v-3.5A.75.75 0 0 1 7.75 4Z",
    "prs": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z",
    "merged": "M5.45 5.154A4.25 4.25 0 0 0 9.25 7.5h1.378a2.251 2.251 0 1 1 0 1.5H9.25A5.734 5.734 0 0 1 5 7.123v3.505a2.25 2.25 0 1 1-1.5 0V5.372a2.25 2.25 0 1 1 1.95-.218ZM4.25 13.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm8.5-4.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5ZM5 3.25a.75.75 0 1 0 0 .005V3.25Z",
    "issues": "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z",
    "repos": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
}


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    body = json.load(urllib.request.urlopen(req))
    if "errors" in body:
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]


def short(n):
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def render(u):
    cc = u["contributionsCollection"]
    rows = [
        ("commits", "Total Commits (last year)", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
        ("prs", "Total PRs", u["pullRequests"]["totalCount"]),
        ("merged", "Total PRs Merged", u["merged"]["totalCount"]),
        ("issues", "Total Issues", u["issues"]["totalCount"]),
        ("repos", "Contributed to (last year)", u["repositoriesContributedTo"]["totalCount"]),
    ]
    W, H, top, step = 400, 195, 40, 25
    lines = []
    for i, (icon, label, value) in enumerate(rows):
        y = top + i * step
        lines.append(
            f'<g transform="translate(40 {y})">'
            f'<path class="i" transform="translate(0 -12)" d="{ICONS[icon]}"/>'
            f'<text class="l" x="25">{label}:</text>'
            f'<text class="v" x="220">{short(value)}</text></g>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub stats: {', '.join(f'{l} {v}' for _, l, v in rows)}">
<style>
.bg{{fill:#ffffff}}.l,.v{{font:600 14px 'Segoe UI',Ubuntu,-apple-system,Helvetica,Arial,sans-serif;fill:#1f2328}}.i{{fill:#59636e}}
@media (prefers-color-scheme:dark){{.bg{{fill:#0d1117}}.l,.v{{fill:#f0f6fc}}.i{{fill:#58a6ff}}}}
</style>
<rect class="bg" width="{W}" height="{H}" rx="4.5"/>
<g transform="translate(0 18)">{''.join(lines)}</g>
</svg>"""


if __name__ == "__main__":
    data = fetch()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w") as f:
        f.write(render(data))
    print("stats written")
