"""Draw the organizations contributed to in the last year as GitHub-style chips.

Usage: GITHUB_TOKEN=... python orgs.py <user> <out.svg>
"""
import base64
import json
import os
import sys
import urllib.request
from html import escape

USER, OUT = sys.argv[1], sys.argv[2]
MAX_ORGS = 8
MAX_WIDTH = 820

KINDS = ["commit", "pullRequest", "pullRequestReview", "issue"]
QUERY = "query($login:String!){user(login:$login){contributionsCollection{%s}}}" % " ".join(
    f"{k}ContributionsByRepository(maxRepositories:100){{repository{{owner{{__typename login avatarUrl}}}} contributions{{totalCount}}}}"
    for k in KINDS
)


def graphql():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    body = json.load(urllib.request.urlopen(req))
    if "errors" in body:
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]


def orgs_by_contributions(cc):
    totals, avatars = {}, {}
    for entries in cc.values():
        for e in entries:
            owner = e["repository"]["owner"]
            if owner["__typename"] != "Organization":
                continue
            totals[owner["login"]] = totals.get(owner["login"], 0) + e["contributions"]["totalCount"]
            avatars[owner["login"]] = owner["avatarUrl"]
    ranked = sorted(totals, key=lambda o: (-totals[o], o.lower()))[:MAX_ORGS]
    return [(o, avatars[o]) for o in ranked]


def chip_width(label):
    return int(len(label) * 7.6 + 50)


def render(orgs):
    # lay chips out in centred rows that fit MAX_WIDTH
    rows, row, w = [], [], 0
    for login, avatar in orgs:
        cw = chip_width("@" + login)
        if row and w + 8 + cw > MAX_WIDTH:
            rows.append((row, w))
            row, w = [], 0
        w += (8 if row else 0) + cw
        row.append((login, avatar, cw))
    if row:
        rows.append((row, w))

    width = max((rw for _, rw in rows), default=0) + 2
    height = len(rows) * 40 - 8 + 2
    parts = []
    for r, (row, rw) in enumerate(rows):
        x, y = 1 + (width - 2 - rw) / 2, 1 + r * 40
        for login, avatar, cw in row:
            png = urllib.request.urlopen(f"{avatar}&s=48" if "?" in avatar else f"{avatar}?s=48").read()
            data = base64.b64encode(png).decode()
            label = escape("@" + login)
            parts.append(
                f'<g transform="translate({x:.1f} {y})">'
                f'<rect class="b" x=".5" y=".5" width="{cw - 1}" height="31" rx="6"/>'
                f'<clipPath id="c-{escape(login)}"><rect x="8" y="6" width="20" height="20" rx="4"/></clipPath>'
                f'<image href="data:image/png;base64,{data}" x="8" y="6" width="20" height="20" clip-path="url(#c-{escape(login)})"/>'
                f'<text class="t" x="36" y="20.5">{label}</text></g>'
            )
            x += cw + 8

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Organizations contributed to: {escape(', '.join('@' + o for o, _ in orgs))}">
<style>
.b{{fill:#ffffff;stroke:#d0d7de}}.t{{fill:#1f2328;font:600 13px -apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif}}
@media (prefers-color-scheme:dark){{.b{{fill:#0d1117;stroke:#3d444d}}.t{{fill:#f0f6fc}}}}
</style>
{''.join(parts)}
</svg>"""


if __name__ == "__main__":
    orgs = orgs_by_contributions(graphql())
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w") as f:
        f.write(render(orgs))
    print("orgs:", ", ".join(o for o, _ in orgs) or "none")
