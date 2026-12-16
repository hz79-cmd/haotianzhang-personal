# Haotian Zhang's academic website

[haotianzhang.com](https://haotianzhang.com/) · [Publications](https://haotianzhang.com/#publications) · [Research group](https://haotianzhang.com/#team)

The site is plain HTML, CSS and a short tab-navigation script. All five sections and the main styles are in [public/index.html](public/index.html). Only the contents of `public/` belong in the published site.

## Preview a change

Use Python 3.11 or later from the repository root. No packages, API keys or build tools are needed.

```sh
python3 -IB scripts/validate.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory public
```

On Windows, use `python` if `python3` is unavailable. Open [the local preview](http://127.0.0.1:8000/). Try each tab, a direct link such as `/#publications`, and the browser's back button. Check a narrow screen as well as a desktop. Stop the preview with Ctrl+C.

## How changes reach the site

1. Create a short-lived branch from the latest `main`. Read [AGENTS.md](AGENTS.md) for editing conventions.
2. Open a pull request with the proposed changes and public sources. GitHub Actions runs the offline validator. It checks local references and the structure of the site. Review external links and factual accuracy separately.
3. For branches in this repository, use the Cloudflare Pages preview linked from the pull request when available. Treat previews and repository history as public.
4. The site owner reviews and merges. With the Pages Git integration connected, Cloudflare publishes `main` automatically. Check the production home page and the affected section.

Cloudflare Pages settings for this site

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Root | Repository root |
| Framework | None |
| Build command | `python3 -IB scripts/validate.py` |
| Output directory | `public` |
| Dependencies | Python standard library |
| Deployment secrets in GitHub Actions | None |

For a bad release, the owner can restore a previous successful production deployment in Pages. Follow up by reverting the corresponding Git change via a pull request so the next build keeps the fix.
