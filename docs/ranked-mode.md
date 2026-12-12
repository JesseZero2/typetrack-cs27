# Ranked typing review — December 12, 2026

Developer: Codex. Starting commit: `183442a19e1dea716dba6f62daf45c6a03250a50`.

## Confirmed behavior and scoped changes

`services/attempt_service.py::build_target` repeats the stored benchmark up to
8,000 characters. The former `0 / 8000` counter therefore showed the actual
immutable attempt snapshot length, not a required completion target. The shared
8,000-character replay limit is a separate safety boundary and remains intact.

The old frontend discarded and rebuilt a moving 240-character slice at each
120-character step. Removing its prefix changed line wrapping and cursor geometry,
which made the passage appear to jump. Repeated benchmark content made later
portions look like a return to the start; event indices themselves did not wrap.

`passage.js` now keeps word-aligned blocks, retaining the current block and its
neighbors. At most 360 character spans are rendered. Removed prefix blocks are
compensated using the retained block's viewport position. Scrolling changes only
the target container; highlighting uses absolute snapshot indices. Viewport
resizing reveals the active character without focusing or scrolling the page.

Ranked counters show actual characters typed. The progress bar's accessible text
reports the attempted portion of the available snapshot, without implying full
completion is required. Practice retains its actual-length denominator and early
completion behavior. Existing keyboard restrictions, including disabled Backspace,
paste, replacement text and shortcuts, remain unchanged.

The synchronized performance clock and automatic submission implementation from
Jake's commits are preserved. The inspected main configured preparation as five
seconds, despite the requested three seconds; only that configuration constant is
set to three. Ranked duration remains exactly 60 seconds, starting after preparation.
The server still rejects early ranked submission, accepts arrival through the
existing five-second grace period, and rejects later arrivals. Grace does not
extend event timestamps or scored duration. Network outages, background-tab
suspension and excessive latency can still prevent timely receipt.

## Scores, exhaustion and leaderboard

Python calculates WPM as `(correct_final_chars / 5) / elapsed_minutes`, and
accuracy as `correct_keystrokes / total_keystrokes * 100`, with four-place decimal
rounding. Incorrect characters are attempted keystrokes minus correct keystrokes.
Untyped trailing target characters never enter those counts. Zero input produces
zero WPM and zero accuracy. These formulas and six-stage pipeline are unchanged.

Reaching the final target character disables additional input. Ranked attempts
wait for automatic deadline submission and use the full 60-second denominator;
they never wrap, append generated text or receive an early-finish speed bonus.
Practice may submit a completed passage early under its existing server rules.

Ranked eligibility still requires 60,000 ms, at least 90% accuracy, classroom
membership, an active matching benchmark key/revision/difficulty and scoring
version v1. Low WPM and incomplete passage progress are not exclusions. Ordinary
errors can remain eligible at 90% or higher; the recommendation to accept errors
conflicts with the existing rule when accuracy falls below 90%. Those attempts
are saved successfully but excluded from rankings; eligibility was not weakened.

Leaderboards select completed eligible attempts for the authorized class,
difficulty, active benchmark revision and scoring version. Each student's best
attempt wins, ordered by WPM, accuracy, earliest completion and earliest ID.
Student and owning instructor use the same endpoint. An empty eligible set
correctly produces unassigned podium positions and the existing empty state.
No production record inspection or claim about production population is made.

## Approximately 2,000-character benchmark rollout — pending Jake's data workflow

Changing Revision 1's generation or replacing its text would silently change
comparable conditions. No benchmark rows or historical attempts were modified.
The current repeated Revision 1 targets therefore remain active. This delivery
improves the safe UI behavior; it does **not** activate redesigned difficulty text.

For a separately approved rollout, prepare original, non-repeating passages of
approximately 2,000 printable ASCII characters, ending at complete sentences:

| Difficulty | Required textual progression |
| --- | --- |
| Beginner | Familiar words, short sentences, simple capitalization and basic punctuation |
| Intermediate | Longer words and sentences, subordinate clauses and moderate punctuation |
| Advanced | Technical vocabulary, varied capitalization, numbers and supported punctuation |

The stored passage model currently permits at most 2,000 characters, so choose
complete text just under that boundary; no schema change is needed. A new revision
also needs an explicitly versioned target-generation policy that uses its original
text once instead of `build_target` repetition. Do not apply that policy to an
already used revision. Allocate the next unused revision for each key (do not
assume revision 2 is unused), preserve old rows/snapshots, and coordinate activation
so only one benchmark per difficulty is active. The existing leaderboard resolves
the active revision and never combines its rows with older revision results.
Historical results remain saved and accessible; the current leaderboard is not
a historical-revision browser. Rehearse this operation in an isolated database
before any separately authorized persistent-data update. No rollout script,
seeding, migration or deployment was executed for this delivery.

## Verification scope

Python unittest exercises the actual frontend modules through embedded V8 and a
DOM double; those tests do not establish real-browser layout correctness. Tests
also submit genuine event streams through the full API/pipeline into isolated
in-memory databases, checking scores, saved results and student/instructor
leaderboard consistency for all difficulties. Existing focused tests cover
eligibility exclusion, class/revision/difficulty isolation, ties, empty rankings,
late rejection and duplicate prevention. No full regression run is required for
this scoped delivery. Actual Render functionality remains unverified until the
coordinated deployment and a live ranked attempt/leaderboard check.
