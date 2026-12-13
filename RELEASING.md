# Releasing geomotif

Choose the version using the [API policy](docs/api-policy.md). Start on
`release/X.Y.Z` with the work for the release already committed. The final
commit on the branch records the bump.

## Prepare the release commit

Set the same version in these four places. Hatch reads `__version__` when it
builds the package.

| File | Where |
|---|---|
| `src/geomotif/__init__.py` | `__version__ = "X.Y.Z"` |
| `README.md` | The `"geomotif": "X.Y.Z"` line in the spec example |
| `docs/guide/export.md` | The `"geomotif": "X.Y.Z"` line in the spec example |
| `docs/guide/style.md` | The `"geomotif": "X.Y.Z"` line in the spec example |

Leave earlier version numbers in compatibility tests and historical
changelog entries alone.

- [ ] Move the release notes from `[Unreleased]` into a
      `## [X.Y.Z] — YYYY-MM-DD` section in `CHANGELOG.md`. Give the release a
      one-line summary and use `### Fixed`, `### Added`, and `### Changed` as
      applicable. Add the link to `releases/tag/vX.Y.Z` above the previous
      version's link at the bottom.
- [ ] Stage the version and changelog edits with `git add` and commit them
      with the subject `Cut X.Y.Z in the changelog`. Name the files the bump
      touches, including both catalogs, in the commit body.
- [ ] Run `make docs-gen`. Verify that `docs/catalog.md` and
      `docs/assets/explore/catalog.json` show the new version. The Explorer
      uses the JSON version to find its wheel.
- [ ] Review the generated changes. Include both catalogs in the release
      commit with `git add docs/catalog.md docs/assets/explore/catalog.json`
      and `git commit --amend --no-edit`.

## Run the preflight checks

- [ ] Run `make check` for Ruff lint and formatting, strict mypy, and pytest.
- [ ] Run `make docs-check` after committing the catalogs. It regenerates the
      docs and checks for drift in `docs/catalog.md` and `docs/assets`.
      Review and amend any generated changes, then rerun the check.
- [ ] Run `make docs` for the strict MkDocs build.
- [ ] Check `git status --porcelain`. Expect an empty result or just
      untracked planning notes in the root.
- [ ] Run `grep '__version__' src/geomotif/__init__.py` and confirm it
      matches the version you plan to tag.

To rehearse the release, push the candidate with `git push origin release/X.Y.Z`.
In **Actions → Publish → Run workflow**, select that branch with the rehearsal
workflow in place. The run builds the wheel and source distribution, runs
`twine check --strict`, and saves both files in the run's `dist` artifact.
Download it and check that both filenames carry the intended version.

## Merge and publish

1. Run `git checkout main` and `git pull --ff-only origin main`. Resolve any
   divergence before proceeding. If `main` has advanced since the preflight,
   rebase the release branch onto it and rerun the checks before merging.
2. Run `git merge --no-ff release/X.Y.Z -m "Merge branch 'release/X.Y.Z'"`.
3. Tag the merge commit with `git tag -a vX.Y.Z -m "vX.Y.Z"`.
4. Run `git push origin main`. This starts the lint, test, bare, plotter,
   plugin, docs, and build jobs in CI and starts the Pages workflow.
5. Run `git push origin tag vX.Y.Z` and open the **Publish** run for that tag.
   The tag must be exactly `v` followed by `__version__`. After the build
   passes the artifact checks, the publish job uploads both files to PyPI
   through OIDC trusted publishing.
6. Run `git push origin release/X.Y.Z` to keep the release branch on the
   remote with the earlier release branches.

## Create the GitHub release

After the tag push, check your login with `gh auth status`. If you need to sign
in, run `gh auth login` and choose GitHub.com, HTTPS, and browser login.

Set `version` to the release number and run the following from the repository
root. The command takes the notes from that version's changelog section.

```bash
version=X.Y.Z
notes=$(awk -v version="$version" '
  /^## \[/ {
    if (found) exit
    found = index($0, "## [" version "]") == 1
  }
  found
' CHANGELOG.md)
gh release create "v$version" --verify-tag --title "v$version" --notes "$notes"
```

Run `gh release view vX.Y.Z --web` to check the rendered notes.

### Attach distributions if needed

PyPI is the canonical download. To attach the same wheel and source
distribution to the GitHub release, use the run ID from the tag's **Publish**
run in the commands below.

```bash
run_id=123456789
release_files=$(mktemp -d)
gh run download "$run_id" -n dist -D "$release_files" &&
  gh release upload vX.Y.Z "$release_files"/*
```

## Verify the release

- [ ] Confirm that PyPI shows `X.Y.Z` as the latest version. If the upload
      fails, open the tag run and check the failed step. [PyPI](https://pypi.org/p/geomotif)
- [ ] Confirm that GitHub lists `vX.Y.Z` with the changelog notes.
      [GitHub releases](https://github.com/pianosuki/geomotif/releases)
- [ ] After Pages deploys, check the version in the catalog and spec examples.
      [Documentation site](https://pianosuki.github.io/geomotif/)

## Recover from a failed release

You can replace a bad tag before PyPI accepts any files for the version.
Remove it with `git tag -d vX.Y.Z && git push origin :refs/tags/vX.Y.Z`.
Fix the release branch, bring the fix into `main`, and tag the corrected commit.

Once PyPI has accepted a file, its filename is reserved. Fix a broken
published build in the next patch release (`X.Y.Z+1`).
