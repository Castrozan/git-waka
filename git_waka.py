#!/usr/bin/env python3
"""Generate waka-style language stats from GitHub commit history.

Queries the GitHub GraphQL API for recent commit contributions,
weights repository language stats by commit count, and outputs
an ASCII bar chart compatible with waka-readme format.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone


def gh_graphql(query):
    """Execute a GitHub GraphQL query via gh CLI."""
    result = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={query}"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"GraphQL error: {result.stderr}", file=sys.stderr)
        sys.exit(1)
    return json.loads(result.stdout)


def fetch_contributions(username, days):
    """Fetch commit contributions grouped by repository."""
    now = datetime.now(timezone.utc)
    from_date = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    to_date = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    query = """
    {
      user(login: "%s") {
        contributionsCollection(from: "%s", to: "%s") {
          commitContributionsByRepository(maxRepositories: 100) {
            repository {
              nameWithOwner
              languages(first: 15, orderBy: {field: SIZE, direction: DESC}) {
                edges { size node { name color } }
              }
            }
            contributions { totalCount }
          }
        }
      }
    }
    """ % (
        username,
        from_date,
        to_date,
    )

    return gh_graphql(query)


def calculate_stats(data, ignored_languages):
    """Weight language bytes by commit count per repo."""
    lang_totals = {}
    ignored = {lang.lower() for lang in ignored_languages}

    repos = data["data"]["user"]["contributionsCollection"][
        "commitContributionsByRepository"
    ]

    for repo_data in repos:
        commits = repo_data["contributions"]["totalCount"]
        edges = repo_data["repository"]["languages"]["edges"]

        # Filter ignored languages before calculating proportions
        edges = [e for e in edges if e["node"]["name"].lower() not in ignored]
        total_bytes = sum(e["size"] for e in edges)
        if total_bytes == 0:
            continue

        for edge in edges:
            name = edge["node"]["name"]
            proportion = edge["size"] / total_bytes
            weighted = proportion * commits

            if name not in lang_totals:
                lang_totals[name] = 0.0
            lang_totals[name] += weighted

    return lang_totals


def generate_chart(lang_stats, count=8, bar_length=25):
    """Generate waka-style ASCII bar chart."""
    sorted_langs = sorted(lang_stats.items(), key=lambda x: -x[1])[:count]
    total = sum(v for _, v in sorted_langs)

    if total == 0:
        return "No commit activity found in the given period."

    max_name_len = max(len(name) for name, _ in sorted_langs)

    lines = []
    for name, weighted in sorted_langs:
        pct = (weighted / total) * 100
        filled = round((pct / 100) * bar_length)
        bar = "\u2593" * filled + "\u2591" * (bar_length - filled)
        lines.append(f"{name:<{max_name_len}}   {bar}   {pct:05.2f} %")

    return "\n".join(lines)


def update_readme(readme_path, content, section="waka"):
    """Replace content between section markers in README."""
    start_marker = f"<!--START_SECTION:{section}-->"
    end_marker = f"<!--END_SECTION:{section}-->"

    with open(readme_path) as f:
        readme = f.read()

    pattern = re.compile(
        re.escape(start_marker) + r".*?" + re.escape(end_marker),
        re.DOTALL,
    )

    if not pattern.search(readme):
        print(f"Markers {start_marker} / {end_marker} not found in {readme_path}")
        sys.exit(1)

    replacement = f"{start_marker}\n```text\n{content}\n```\n{end_marker}"
    updated = pattern.sub(replacement, readme)

    with open(readme_path, "w") as f:
        f.write(updated)


def main():
    parser = argparse.ArgumentParser(description="Git commit-based language stats")
    parser.add_argument("--username", required=True, help="GitHub username")
    parser.add_argument("--days", type=int, default=30, help="Look-back period in days")
    parser.add_argument(
        "--langs", type=int, default=8, help="Number of languages to show"
    )
    parser.add_argument("--bar-length", type=int, default=25, help="Bar chart width")
    parser.add_argument("--section", default="waka", help="README section name")
    parser.add_argument(
        "--ignore",
        default="",
        help="Comma-separated languages to ignore (e.g. 'HTML,CSS,Dockerfile')",
    )
    parser.add_argument(
        "--readme",
        default="README.md",
        help="Path to README file to update",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print chart to stdout without updating README",
    )
    args = parser.parse_args()

    ignored = [lang.strip() for lang in args.ignore.split(",") if lang.strip()]

    print(f"Fetching contributions for {args.username} (last {args.days} days)...")
    data = fetch_contributions(args.username, args.days)
    stats = calculate_stats(data, ignored)
    chart = generate_chart(stats, count=args.langs, bar_length=args.bar_length)

    print(chart)

    if not args.dry_run:
        update_readme(args.readme, chart, section=args.section)
        print(f"\nUpdated {args.readme}")


if __name__ == "__main__":
    main()
