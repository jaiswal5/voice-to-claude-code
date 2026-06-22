<!--
  PULL_REQUEST_TEMPLATE.md — keep PRs reviewable in one sitting.

  The less back-and-forth between reviewer and author, the faster the
  PR gets merged. Fill in the sections below; cross out anything that
  doesn't apply.
-->

## What does this PR do?

> One paragraph, two max. "_This adds X_" + "_and enables Y_" is the
> shape we want. No marketing — concrete behaviour only.

## Why?

> Bug? Feature? Link the issue: `Closes #NNN`.
> If there's no issue, this paragraph is the justification for the
> patch standing on its own.

## How do I verify it?

> Step-by-step. The reviewer is busy; if they can't reproduce in 60
> seconds, the PR will sit. Be ruthlessly precise — exact commands,
> exact argument values, exact expected outputs.
>
> ```
> $ pip install -e .
> $ vtc --hotkey f9 --duration 6
> [paste actual transcript here]
> ```
>
> New CLI flag? Add a parse-roundtrip test:
> `pytest tests/test_dictation.py::test_my_new_flag -v`.
>
> Bug fix? Add a regression test that fails on `main` and passes on
> this branch.

## Risk

> Anything that could reasonably explode in someone else's setup? A
> new hotkey that conflicts with another app? A new optional dep?
> A version bump? Be loud about it.

## Checklist

- [ ] `pytest -q` is green locally on Python 3.10, 3.11, 3.12, 3.13.
- [ ] `ruff check src/voice_to_claude_code/ tests/ scripts/` is green.
- [ ] `ruff format --check src/voice_to_claude_code/ tests/ scripts/`
      is green.
- [ ] `mypy src/` is green (or new errors are explicitly justified).
- [ ] `README.md` updated if user-visible behaviour changed.
- [ ] `CHANGELOG.md` updated (PR description is not enough — the
      changelog is the user-facing history).
- [ ] No new top-level files outside `src/voice_to_claude_code/`.
- [ ] No new dependencies in `requirements.txt` or `pyproject.toml`
      without a paragraph in the PR body about why.
- [ ] Issue / discussion linked above.

## Screenshots / recordings (UI changes only)

> If you touched `tray.py`, `setup_ui.py`, or anything that emits
> visual artefacts, attach a screenshot or a screen recording.

