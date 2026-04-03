# git-waka

Waka-style language stats derived from your GitHub commit history. No editor plugin needed.

```text
Python        ▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░   38.39 %
QML           ▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░   30.27 %
Nix           ▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░   23.22 %
JavaScript    ▓░░░░░░░░░░░░░░░░░░░░░░░░   02.89 %
Lua           ░░░░░░░░░░░░░░░░░░░░░░░░░   01.77 %
TypeScript    ░░░░░░░░░░░░░░░░░░░░░░░░░   01.68 %
```

## How it works

Queries the GitHub GraphQL API for your recent commit contributions, weights each repository's language breakdown by commit count, and generates an ASCII bar chart. Runs as a GitHub Action - updates your profile README automatically.

## Usage

Add markers to your README:

```html
<!--START_SECTION:waka-->
<!--END_SECTION:waka-->
```

Add the workflow to `.github/workflows/git-waka.yml`:

```yaml
name: Git Waka
on:
  schedule:
    - cron: "0 6 * * 1"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  update:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: Castrozan/git-waka@main
        with:
          username: your-github-username
          days: "30"
          langs: "8"
          ignore: "HTML,CSS,Dockerfile"
      - name: Commit
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          git diff --quiet README.md || (git add README.md && git commit -m "docs: update language stats" && git push)
```

## Inputs

| Input | Default | Description |
|-------|---------|-------------|
| `username` | *required* | GitHub username |
| `days` | `30` | Look-back period in days |
| `langs` | `8` | Number of languages to show |
| `ignore` | `""` | Comma-separated languages to exclude |
| `section` | `waka` | README section marker name |
| `readme` | `README.md` | Path to README file |
