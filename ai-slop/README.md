# Controlled comparison — generation pending

Prepared by Codex for Jesse on December 12, 2026. This directory contains a
protocol and prompt, **not generated baseline code**. Jesse confirmed that no
verified historical unreviewed baseline is available. No teammate's work is
classified as AI Slop. A future baseline must be labeled a newly generated
experiment, never the historical first TypeTrack version.

1. Submit the exact single paragraph in [prompt.txt](prompt.txt) once to an
   independent generation session. Record the actual tool/model, creation time
   and output limits. Do not send repository code, secrets or private data.
2. Save the entire first response unchanged as `raw-output.txt`. Record its
   SHA-256 and actual provenance in `provenance.json`. Accept the output as is:
   no inserted faults, repair prompts or corrective edits. If incomplete, record
   that fact. The baseline need not fail to be a valid comparison.
3. Preserve extracted HTML/CSS/JS and Python byte-for-byte separately, documenting
   extraction boundaries. Any interface adapter belongs in a separate file and
   may only map names/arguments/return fields; it must not repair behavior.
4. Review execution hazards before running the untrusted output. Use a separate
   disposable environment with no network, credentials or application database.
   Do not import it into Flask or copy it to `typetrack_ui/static` or templates.
   This batch does not execute or publicly serve baseline code.
5. Use [scoring-cases.json](scoring-cases.json) and
   `tests.test_comparison.TestEngineeredScoringContract` for both implementations.
   The common contract is the exact prompt. Preserve exceptions, returned values
   and actual pass/fail results. Counts mean keystrokes and final correct
   characters, not a guessed string-distance metric.
6. Add a separate Python unittest baseline adapter after genuine output exists.
   The current pending test deliberately skips; it is not a baseline result.
7. Capture the generated dashboard and engineered dashboard at identical
   **1440 × 900 desktop** and **390 × 844 phone** viewports. Use fictional data,
   matching scenario/zoom, and record dates and browser. Retain originals; do not
   manufacture, retouch or claim historical screenshots. Screenshots are deferred.
8. Update `docs/comparison.json`, the `/compare` evidence slots, README section 15
   and verification report with actual evidence. The ten-row comparison may show
   strengths and weaknesses on either side. Measure performance before claims.

Batch 6 owns generation, safe baseline execution and matching screenshot evidence.
The prompt/specification and engineered test outcomes alone do not satisfy the
instructor's complete AI Slop comparison requirement.
