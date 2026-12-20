"""Render the latest public repository pushes as a compact profile SVG."""

import json
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


def public_repositories(owner):
    url = (
        f"https://api.github.com/users/{quote(owner, safe='')}/repos"
        "?type=owner&sort=pushed&direction=desc&per_page=100"
    )
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-project-updates",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        repositories = json.load(response)

    return [
        repo for repo in repositories
        if repo["visibility"] == "public"
        and not repo["fork"]
        and not repo["archived"]
        and repo["name"].casefold() != owner.casefold()
        and repo.get("pushed_at")
    ][:3]


def render(repositories):
    def text_at(x, y, text, color="#D5E7F4", size=17, anchor="start"):
        return (
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'text-anchor="{anchor}">{escape(str(text))}</text>'
        )

    rows = []
    descriptions = []
    for index, repo in enumerate(repositories):
        y = 79 + index * 36
        name = repo["name"]
        date = repo["pushed_at"][:10]
        stars = repo["stargazers_count"]
        language = repo.get("language") or "—"
        short_name = name if len(name) <= 38 else name[:35] + "..."
        descriptions.append(f"{name}, {language}, last push {date}, {stars} stars")
        rows.extend([
            f'<rect x="20" y="{y - 22}" width="860" height="31" rx="5" fill="#152B3E"/>',
            f'<circle cx="40" cy="{y - 5}" r="4" fill="#6EDBD7"/>',
            text_at(57, y, short_name, "#E0F3F8"),
            text_at(590, y, language, "#95BDD1", 15, "end"),
            text_at(745, y, date, "#C2DCEA", 15, "end"),
            text_at(859, y, f"{stars}", "#8EE9DF", 15, "end"),
        ])
    if not rows:
        rows.append(text_at(40, 84, "No public repository pushes yet.", "#95BDD1"))

    summary = "; ".join(descriptions) or "No public repository pushes yet."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="184" viewBox="0 0 900 184" role="img" aria-labelledby="title desc">
  <title id="title">Recent public repository updates</title>
  <desc id="desc">{escape(summary)}</desc>
  <defs><linearGradient id="panel"><stop stop-color="#0D1B2C"/><stop offset="1" stop-color="#102C40"/></linearGradient></defs>
  <rect x=".5" y=".5" width="899" height="183" rx="11" fill="url(#panel)" stroke="#38607A"/>
  <g font-family="Consolas, 'Liberation Mono', 'Courier New', monospace">
    <circle cx="34" cy="26" r="5" fill="#6EDBD7"><animate attributeName="opacity" values="1;.35;1" dur="2.6s" repeatCount="indefinite"/></circle>
    {text_at(48, 31, 'LATEST PUBLIC REPOSITORY PUSHES', '#8EE9DF', 16)}
    {text_at(57, 50, 'REPOSITORY', '#8CAFC3', 11)}
    {text_at(590, 50, 'LANGUAGE', '#8CAFC3', 11, 'end')}
    {text_at(745, 50, 'LAST PUSH (UTC)', '#8CAFC3', 11, 'end')}
    {text_at(859, 50, 'STARS', '#8CAFC3', 11, 'end')}
    {''.join(rows)}
  </g>
</svg>
'''


if __name__ == "__main__":
    owner = os.environ["PROFILE_OWNER"]
    output = Path("assets/project-updates.svg")
    output.write_text(render(public_repositories(owner)), encoding="utf-8")
