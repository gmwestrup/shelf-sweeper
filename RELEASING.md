# Releasing a new version

Releases are automatic. You change the version, commit and push; GitHub does the rest.
There is no manual tagging.

## Every release

1. **Write down what changed.** In `CHANGELOG.md`, add lines under `## [Unreleased]`, sorted under
   `### Added`, `### Changed`, `### Fixed` or `### Removed`.
2. **Bump the version.** In a Command Prompt in the repository folder (in GitHub Desktop:
   **Repository → Open in Command Prompt**):
   ```
   python tools/bump_version.py 3.9.2
   ```
   This updates `APP_VERSION` in `windows/shelf_sweeper.pyw` **and** `docker/shelf_sweeper.pyw`, the
   version badge in `README.md`, turns the `[Unreleased]` notes into `## [3.9.2] - <today>`, and fixes the
   links at the bottom of `CHANGELOG.md`. It refuses to run if `[Unreleased]` is empty.
3. **Commit and push.** In GitHub Desktop: write a summary such as `Release 3.9.2`, click
   **Commit to main**, then **Push origin**.
4. **Wait about 10 minutes**, then open the **Actions** tab. *Release*, then *Publish Docker image*, should
   turn green. The new version is on the **Releases** page.

## What happens automatically

| When | Workflow | What it does |
|---|---|---|
| Every push to `main`, every pull request | **CI** | Byte-compiles, runs `tests/test_smoke.py` on Python 3.10 and 3.12, validates the workflow and compose files, checks every version spot agrees and `CHANGELOG.md` has a section for the version. |
| A push to `main` that changes `windows/shelf_sweeper.pyw` or `docker/shelf_sweeper.pyw` | **Release** | Checks the versions agree and are `X.Y.Z`. If release `vX.Y.Z` already exists it stops there, so ordinary pushes are harmless. Otherwise: runs the smoke test, takes the release notes from the `CHANGELOG.md` section, builds `shelf-sweeper-vX.Y.Z.zip`, `shelf-sweeper-windows-vX.Y.Z.zip` and `shelf-sweeper-docker-vX.Y.Z.zip`, creates release and tag `vX.Y.Z`, starts the Docker image build, and builds and attaches `ShelfSweeper.exe`. |
| A push to `main` that changes `docker/`, or a new `v*` tag | **Publish Docker image** | Builds `docker/Dockerfile` for amd64 and arm64 and pushes `ghcr.io/gmwestrup/shelf-sweeper:latest` (from `main`) or `:X.Y.Z` and `:X.Y` (from the tag). |

You can also start the Release workflow by hand: **Actions → Release → Run workflow**.

## If a run fails

- Click the red run in the **Actions** tab and open the failed step; the error says what is wrong.
- **"Version mismatch"**: one of the version spots was edited by hand. Run `python tools/bump_version.py`
  with the version you want, or make `APP_VERSION` in both `.pyw` files and the README badge agree.
- **"CHANGELOG.md has no notes for version …"**: add a `## [X.Y.Z] - YYYY-MM-DD` section with at least one
  line, commit and push.
- **Smoke test failed**: run `python tests/test_smoke.py` on your PC to see which check broke.
- **"Resource not accessible by integration"** when creating the release: on github.com open
  **Settings → Actions → General → Workflow permissions**, choose **Read and write permissions**, **Save**.
- After fixing, click **Re-run all jobs** on the failed run (or **Actions → Release → Run workflow**).
  A failed release run publishes nothing, so re-running is always safe.
- If the release was created but the exe is missing, re-run only the failed **exe** job.

## First Docker image

After the first image is published, set it to public once so a NAS can pull it without logging in:
your GitHub profile → **Packages** → **shelf-sweeper** → **Package settings** → **Change visibility** →
**Public**.
