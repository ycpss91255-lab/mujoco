Closes #N

## Summary

Describe the change and the behavior it addresses.

## Verification

| Check | Host | Command | Result or evidence |
| --- | --- | --- | --- |
| | | | |

For a regression, include the failing test name, command, and assertion excerpt from before the fix.

## Visual evidence

For native viewer or browser stream changes, verify the affected scene manually. Attach a 60 fps recording and include screenshots or charts where they show the result. Record the scene, host, GPU model, driver version, and commands in the verification table. Mark this section not applicable if there is no on-screen change.

| Scene and recording | FFprobe frame rate and input frames | Frames retained by `mpdecimate=hi=0:lo=0:frac=0` | Per-frame hashes and consecutive duplicates | Screenshots or charts |
| --- | --- | --- | --- | --- |
| | | | | |

## Checklist

- [ ] The issue is linked with `Closes #N`.
- [ ] Relevant checks pass and the evidence table lists the commands and hosts used.
- [ ] Author and committer use GitHub noreply addresses, and commits, this description, and evidence omit AI attribution.
