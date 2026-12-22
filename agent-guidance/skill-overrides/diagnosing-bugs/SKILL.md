---
name: diagnosing-bugs
description: Use when a difficult bug or performance regression needs investigation beyond a direct fix.
---

# Diagnosing Bugs

Use the smallest useful diagnosis loop. Adapt the steps to the evidence and risk.

## Establish evidence

- Start with the user's symptom and available tests, logs, traces, or reproduction steps.
- Choose one useful feedback loop, such as a failing test, command, captured trace, or direct reproduction.
- Add a test or throwaway harness only when it materially improves diagnosis. Do not create one only to satisfy this skill.
- For intermittent failures, use the observed failure rate and impact to choose a repetition count.
- Do not use a fixed count or probability target.
- Minimise a reproduction when that makes the cause easier to isolate. Do not require this when the existing evidence is sufficient.

## Diagnose

- Form falsifiable hypotheses from the evidence.
- Rank alternatives when that changes the next useful probe.
- Do not require a fixed hypothesis count or a user checkpoint for routine probes.
- Map each probe to a hypothesis.
- Change one variable at a time when practical.
- Prefer a debugger or focused inspection over broad logging.
- Remove temporary instrumentation when the diagnosis ends.
- If a tight reproduction is unavailable, use other available evidence.
- Narrow the claim when evidence is limited.
- State the uncertainty.
- Ask for access or artifacts only when their absence blocks useful work.

## Fix and verify

- Reproduce the reported symptom before editing when practical.
- Fix the cause supported by the evidence.
- Add a regression test when a suitable seam exists and the test captures verified behavior or an explicit requirement.
- After the fix, run the narrowest useful existing check once.
- Use an existing check as the reproducer when it covers the original symptom.
- Do not add a separate reproducer for the same symptom.
- Repeat a check only when the change affects its coverage or new evidence makes another run useful.
- Expand validation only when a failure, shared impact, or concrete risk requires it.
- Remove temporary prototypes and instrumentation.
- Report what the evidence confirms.
- State what remains uncertain.
