# Upstream drafts (not posted)

These are texts for the repository owner to review, edit and post upstream under their own
account. Claude Code prepared them, and it does not write upstream. Whatever has been posted
upstream, the owner posted; the table says what.

| file | what | where it would go |
| --- | --- | --- |
| `01-gp5427-regression-issue.md` | bug report for the GP-5427 rel16 regression (fork issue 1) | **filed** by the owner as upstream issue 10546 on 2026-12-17. As checked at ~03:35 UTC, the stored body is **truncated**: it ends at "It does not", without the draft's last line. The fix is in `04-followups.md`, A |
| `02-gp5427-regression-pr.md` | description for a PR carrying the fix `ca5b673442` | **opened** by the owner as upstream PR 10547 on 2026-12-17, from fork branch `x86-16-rel16-regression` |
| `03-pr9849-review.md` | results of upstream PR 9849 on two real executables (fork issue 2) | **posted** by the owner as a comment on upstream PR 9849 on 2026-12-17; its text matches this draft |
| `04-followups.md` | the correction for 10546's truncated body, replies ready for likely maintainer questions, and a timing note to hold | not posted |

Notes from preparing them (all three are now posted; status in `../README.md`, "Status and open work"):

- **Order and timing.** File the issue before the PR, and put its number into the PR's
  "Fixes #" line (done: 10546). GP-5427 is milestoned for 12.2.1, so the regression ships with that release
  unless it is reported first. On 2026-12-17, 12.2.1 had not been released, and no upstream
  issue or PR reported the regression.
- **Commit hygiene for the PR.** Upstream CONTRIBUTING.md asks for one squashed commit, no
  self-generated binaries, and AI-generated unit tests only when they extend an existing test
  file. Commit `ca5b673442` has author `Claude` and `Co-Authored-By` / `Claude-Session`
  trailers. Re-author it as yourself and decide which trailers to keep. CONTRIBUTING asks for
  extra scrutiny of AI-assisted changes but does not require a disclosure line; whether to
  disclose is your call.
- **Links.** The drafts write upstream items as `#N`. That is correct once posted upstream; do
  not paste them into fork issues, where they resolve to fork numbers.
- **Private data.** The drafts contain synthetic fixture bytes and addresses, lengths and counts
  from the two games. They contain no game bytes.
