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

1. Read [AGENTS.md](AGENTS.md) and this README before editing. Start a short-lived branch from the latest `main` and record its starting commit for rollback.
2. Keep the site in English and report to the owner in Chinese. Verify public sources and links. Get explicit owner authorization before including unconfirmed papers, student information or private data. Treat previews and repository history as public.
3. Run the validator and `git diff --check`, review the full diff, and test the local preview above including keyboard navigation. Check the Cloudflare Pages preview when available.
4. Current branch protection requires a pull request to `main`. Wait for `Validate website` and all other required checks on the latest commit, then merge when GitHub permits. Never self-approve or bypass protection. The owner authorizes routine publicly verifiable updates without a separate sign-off. Direct fast-forward pushes are allowed only if branch protection permits them and the checks above pass. Never force-push.
5. Cloudflare Pages publishes `main` automatically. Verify the deployment, production home page and affected sections. Leave credentials, settings, deployment configuration and infrastructure (including the VPS) unchanged.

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

For a bad release, the owner can restore a previous successful production deployment in Pages. Follow up by reverting the corresponding Git change with the same checks so the next build keeps the fix.
