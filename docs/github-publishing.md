# Publish AI BreachLab on GitHub

Suggested repository name: **ai-breachlab**.

Suggested description: **AI security training by GhostStag Security: 13 guided challenges, 5 Expert investigations and 3 Break / Fix missions, with vulnerable and secure modes.**

Suggested topics: `ai-security`, `security-training`, `prompt-injection`, `llm-security`, `ctf`, `flask`, `educational`.

## Refresh the README screenshots

The main README image is `docs/images/mission-board.png`; `docs/images/overview.png`
is the overview capture. Capture the current application rather than uploading a
mockup or an older image from `artifacts/`.

From the project root, with a working Python environment:

```bash
python -m pip install -r requirements.txt playwright
python -m playwright install chromium
python scripts/refresh_screenshots.py
```

An existing Chromium can be selected with
`--chromium-executable /path/to/chromium`. The helper uses Node bundled with the
optional Playwright package; no separate Node installation is needed. It starts
and stops a temporary local server, creates a fresh temporary database, verifies
that all 13 guided cards are present with track totals 2/4/7, then captures the
actual rendered pages. It never opens the workshop database or changes progress.
Existing images are replaced only after both captures succeed and are validated.
Review the two PNG files before publishing.

A restricted environment may block local server or browser sockets. If capture
fails, run the command on your own computer. An unsuccessful capture preserves
the previous images; it is not evidence that the screenshots were refreshed.

## Prepare a clean copy and exact upload list

After refreshing the images, run:

```bash
python scripts/package_release.py
```

This creates:

- `dist/ai-breachlab.zip`: the complete source package.
- `dist/ai-breachlab-manifest.txt`: every relative file path included in that ZIP.

Extract the ZIP into a new folder. The inner `ai-breachlab` directory directly
contains `app.py`, `README.md` and dotfiles such as `.github` and `.gitignore`.
Upload its **contents** to the repository root, preserving directories. Uploading
the ZIP alone to the source file list does not unpack it. The ZIP can also be
attached separately to a release.

Include these directories: `.github/`, `ai/`, `challenges/`, `database/`, `docs/`
(including `docs/images/`), `expert/`, `scripts/`, `security/`, `static/`,
`templates/`, `tests/`, and all root files listed in the manifest. The package
includes challenges 12–13, their tests, and the instructor solving instructions.
Instructor keys in `docs/` are intentionally public source material.

Do not upload virtual environments, database files or saved progress, caches,
`artifacts/`, `.env` files, credentials, agent/editor folders, or `dist/` as source.
The root trainer guide, local GitHub guide and `CONTINUE_HERE.md` are local-only
and are excluded by the package builder. Manual uploads do not apply `.gitignore`
to whatever you select, so use the clean extracted copy.

## Update an existing repository

Use your existing clone, or clone the actual repository first. Copy the extracted
source contents into that clone, including the dotfiles and refreshed
`docs/images/`. Keep the clone's `.git` directory. Review local/remote changes and
reconcile them before pushing; do not overwrite unrelated work or force-push.

From the clone after copying:

```bash
git add .
git diff --cached --stat
git diff --cached --name-only
git commit -m "Add Prompt Boundaries exercises and refresh lab screenshots"
git push
```

Check the staged list against the manifest. If using a browser upload, preserve
all subfolders and hidden files; use multiple batches when needed. Avoid an extra
nested project directory in the repository.

## Publish a new repository

Create an empty repository using your actual account or organization. The source
already contains a README, license and ignore rules. From the extracted directory,
replace `YOUR-ACCOUNT` below before running:

```bash
git init -b main
git add .
git status --short
git commit -m "Initial release of AI BreachLab"
git remote add origin https://github.com/YOUR-ACCOUNT/ai-breachlab.git
git push -u origin main
```

Use your usual Git authentication. These instructions and the package builder do
not create a remote repository or publish anything automatically.

## Verify the uploaded result

Confirm the README and its updated mission-board image load, challenges 12–13
appear in the image, the MIT license and GhostStag Security credit are present,
and `app.py` is at the repository root. Include `.github/workflows/tests.yml`;
the current project workflow tests Python 3.11, 3.12 and 3.13. Inspect its actual
GitHub Actions result after pushing. No remote CI result is claimed locally.

GitHub hosts the source and images. The interactive Flask lab runs locally using
the README instructions; publishing the source does not start the application.
Bootstrap's separate license remains in `static/css/BOOTSTRAP-LICENSE.txt`.
