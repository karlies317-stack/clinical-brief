# The Clinical Brief

A responsive, US-focused healthcare literacy website with 34 foundational concepts, source links, recall questions, search, saved stories, and local progress tracking. The initial edition is dated November 29, 2026. No API keys or Python dependencies required.

## Open immediately
Open `index.html` in a browser. It contains all lessons and a starter edition, even offline. Saved stories and progress are browser-local; file preview apps may restrict scripts or storage. Open with a full browser if possible.

## Publish it with automatic daily updates
1. Create a GitHub repository named `clinical-brief` (public is easiest for free GitHub Pages). Use `main` as the default branch. Unzip this archive and upload the contents, including the hidden `.github/workflows/daily.yml` folder, to the repository root. A normal git push or GitHub Desktop preserves hidden files.
2. Open the repository's Settings > Pages. Under Build and deployment, choose **GitHub Actions**. Ensure Actions are enabled and the repository allows workflow write permissions. If your organization restricts them, the owner must grant access.
3. Open Actions > **Refresh healthcare news and publish** > Run workflow. The workflow's deploy job reports the published URL. Bookmark it on your phone. The cron is 13:17 UTC each day (6:17 a.m. Arizona time). GitHub may delay scheduled jobs, and may disable them after extended inactivity in public repositories; re-enable manually if needed.
4. The first run may publish the initial edition if remote feeds fail. Check the status text and Actions logs. The website refresh button retrieves the latest published file; it does not itself run the GitHub workflow. The workflow attempts a fresh pull daily and keeps the previous data when all feeds fail. News is automatically selected by date, keyword relevance and category balance, not independent editorial verification. Some links go through Google News for sources without a confirmed public feed; publisher paywalls may apply.

## Run on your computer (alternative)
Run `python update_news.py` in this folder with an internet connection, then `python -m http.server 8000`. Open http://localhost:8000. You can schedule the Python script using your operating system if desired. This is not a public site.

## Scope and privacy
The foundations are source-checked introductory explanations reviewed 2026-11-29, not a comprehensive medical curriculum and not clinical advice. They do not automatically change with regulations; review linked authorities for updates. The news updater does not send personal data, and progress is saved only in the browser. Source availability and publisher access can change. No hosted deployment was performed in this chat.
