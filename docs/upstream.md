# Updating the official firmware base

This is an extension repository, not a copy of the complete Keychron fork. The lockfile stores the exact upstream SHA. Preparation checks out that SHA, applies `patches/0001-lighting-hooks.patch`, copies the custom keymap and builds the result in `.work/`. The official sources remain reproducible and the extension stays separately reviewable.

## Local update

1. Commit any extension work and create a branch, e.g. `git switch -c update/keychron-2026-12-12`.
2. Run `python tools/upstream.py check` to compare the pin with the official branch head.
3. Run `python tools/upstream.py update` to move the pin. This resets `hardware_verified` to false for the new revision.
4. Run `python tools/upstream.py prepare --submodules`. A new commit creates a new default workspace. An existing workspace is never removed or overwritten; use `--workspace .work/another-name` when needed.
5. Read the upstream comparison, run `python tools/check.py`, then `python tools/upstream.py build`.
6. Resolve any failed patch or API integration explicitly. Commit the new pin together with necessary adapter/patch changes, push and open a PR.

The tool intentionally supports a single reviewed integration patch. If the patch needs more hooks or a different board target, update the tool and documentation together. A failed patch check is a compatibility finding, not something to bypass with string replacement.

Prepared workspaces also record a fingerprint of the extension files. If you edit `firmware/` or the integration patch, prepare a new workspace (for example `--workspace .work/dev-2`) and pass that workspace to `build`. The tool refuses to build stale copies. Preparation also rejects a detected upstream use of the project's HID command group `0xB0`.

For inspection using an existing local upstream clone:

```bash
python tools/upstream.py check-patches --source /path/to/clean-upstream
python tools/upstream.py prepare --source /path/to/upstream --workspace .work/local-reference
```

## GitHub Actions

**CI** runs on pushes, pull requests and manual dispatch. Host tests validate configuration and the portable C protocol core. The reference build prepares the pinned upstream and builds the ISO adapter with an ARM compiler. Generated binaries are not published as releases or uploaded as artifacts.

**Check latest Keychron** is manual. It resolves the latest official branch head in a temporary runner, prepares it, and compiles the extension. It does not change this repository, open/merge a PR or flash anything. A green check shows source/build compatibility only; hardware validation remains separate.

To adopt a successful latest-upstream result, follow the local update steps. The lockfile changes in a normal PR so the chosen source revision and any required integration changes can be reviewed together. There is no scheduled check or automatic merge by default.
