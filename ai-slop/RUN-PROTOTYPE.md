# TypeTrack standalone prototype

First generated implementation by Codex, December 12, 2026. Created in the
existing workspace at the user's request, without a refinement or redesign pass.
This is a newly generated prototype, not a historical TypeTrack version or an
independent blind generation experiment. The pre-existing comparison-planning
files remain unchanged; they refer to a separate prompt and workflow.

From PowerShell:

```powershell
cd C:\typetrack-cs27\ai-slop
..\.venv\Scripts\python.exe app.py
```

Open **http://127.0.0.1:5057**. Press Ctrl+C in the terminal to stop.
Uses Flask already installed in the parent project's virtual environment; no
dependency installation or changes are needed. Python, Flask, HTML, CSS and
vanilla browser JavaScript only. No Node.js, database, network API, production
configuration, account system or parent-application imports.

The 60-second timer begins with the first typed character. Completing the passage
also finishes a test. Restart discards the current test and retains completed
history. The browser stores the latest ten results under a prototype-specific
localStorage key. Clearing browser storage removes that history. Dashboard
numbers and bars come from completed tests; there is no fabricated sample data.

Python calculates WPM from correct final characters divided by five and elapsed
minutes. Accuracy compares the current final text to the same-length target
prefix; corrections therefore replace earlier errors. Untyped trailing characters
are not errors. These are local practice estimates: elapsed time/text are supplied
by the browser and results are not official or suitable for ranked comparisons.

Kept as the first implementation. No browser verification or refinement pass
was performed. This prototype does not claim the main application's security,
validation, pipeline, scoring-contract or academic-compliance coverage.
