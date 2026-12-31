# Contributing to MuJoCo

## No code comments

Keep new and modified MuJoCo code free of comments. Explain why the change is needed in the commit message.

Preserve existing comments that come from the project template or upstream sources.

- Keep `# managed by template (do not remove)` in `.gitignore` and `.dockerignore`.
- Keep both markers around the template-managed line endings block in `.gitattributes`.
- Preserve the template comments in `Dockerfile`.
- Keep the comments in the generated `.github/workflows/base-version-monitor.yaml` workflow.
- Leave the vendored `.base/` subtree and its upstream comments intact.

## Start with an issue

Open or find an issue before starting work. Keep each pull request scoped to that issue and use `Closes #N` in the description. Before opening the pull request, rebase on or merge the latest `origin/main`.

Use your GitHub-provided noreply address for both the author and committer. Set `user.name` and `user.email` in the repository and check `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT` before committing. Omit AI attribution from commits, pull requests, and evidence.

Keep commits small and single-purpose, and keep every commit passing. For a regression, run the new test before the fix and record the failing assertion. Commit the test and fix together and report the test name, command, and failure excerpt in the pull request.

## Run the relevant tests

Run the checks that cover the change. From the checkout root, run the documentation checks with `python3 -m pytest -q test/test_docs.py` in an environment with pytest installed.

For runtime changes, follow the [test guide](doc/test/TEST.md). The standard test build and unit suite run as follows.

```sh
./script/checkout_identity.sh isolate
just docker build -t test
just docker run -t test -- bash script/ci/unit.sh
```

Run the stream, headless, browser visual, or ROS checks from the test guide when changing those paths. For lab runs, report the NUC used as `core.cyc-nuc-00X` with the actual host digit. Use a dedicated checkout and label every test container with `owner=<task-id>`. Leave other containers alone and clean up your own. Keep external lab models out of Git. File vendored base fixes in the base repository and bring them in through a subtree update.

Before pushing, review the diff against `origin/main` for private absolute paths, real names, personal email addresses, and hostnames outside the lab NUC naming scheme.

## Verify on-screen changes

Manually verify native viewer and browser stream changes. Capture a 60 fps recording that shows the viewer running the affected scene and exercising the changed behavior. Include screenshots or charts when they help show the result. Record the scene, launch and recording commands, host, GPU model, and driver version. Follow the [PR video checklist](doc/test/TEST.md#pr-video-checklist) to record the demo and use the [browser frame and stream rate instructions](doc/test/TEST.md#measure-browser-frame-and-stream-rates) for browser measurements.

Run the following checks on the actual video attached to the pull request.

```sh
ffprobe -v error -select_streams v:0 \
  -show_entries stream=avg_frame_rate,r_frame_rate,nb_frames -of default=nw=1 demo.mp4
ffmpeg -i demo.mp4 -map 0:v:0 -vf 'mpdecimate=hi=0:lo=0:frac=0,showinfo' -an -f null -
ffmpeg -i demo.mp4 -map 0:v:0 -an -f framehash -hash sha256 demo.framehash
```

Report the frame rate, input and retained frame counts, and consecutive duplicate hashes in the evidence table. Link the video, frame hashes, and any measurement charts. For changes without an on-screen effect, mark the visual evidence as not applicable.

## Promote a release candidate

1. The lead tags a commit on `main` as `vX.Y.Z-rcN` and pushes the tag. If the contents change, the lead cuts a new candidate with a higher number.
2. Wait for the latest `main.yaml` push run to succeed for the numerically highest candidate of that version. For example, `v1.2.0-rc011` outranks `v1.2.0-rc10`. Keep the original spelling when looking up the tag.
3. The maintainer creates and pushes the final `vX.Y.Z` tag on the validated candidate's commit. For example, after fetching tags, run `git tag v1.2.0 'v1.2.0-rc011^{commit}'` and `git push origin refs/tags/v1.2.0`.

For final `vX.Y.0` tags, `release-tree` requires a matching candidate, identical Git trees for the final and highest candidate, and a successful latest `main.yaml` push run for that candidate's exact tag and commit. The commits may differ if the trees match. RC tags and patch releases with a nonzero patch number use regular CI.

## Maintain CI

The [Base Version Monitor workflow](.github/workflows/base-version-monitor.yaml) checks the vendored base pin and opens a tracking issue when a newer stable base release is available. It uses the built-in token with read access to contents and write access to issues. Run the workflow manually from Actions when checking the monitor after a pin or workflow change.

The [Bot: MuJoCo Version workflow](.github/workflows/bot-mujoco-version.yaml) checks for new MuJoCo releases every Monday. Its tracking job has write access to Actions, repository contents, and pull requests.

The bot uses the built-in GitHub token to open pull requests. In the repository, go to **Settings → Actions → General → Workflow permissions** and enable **Allow GitHub Actions to create and approve pull requests**. If organization policy controls this setting, the organization must allow it first.

To preview an update without writing or publishing changes, run the workflow manually from Actions with `dry_run` enabled.
