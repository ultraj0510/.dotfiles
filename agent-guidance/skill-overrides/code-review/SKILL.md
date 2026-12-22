---
name: code-review
description: Review a branch, pull request, or work in progress against repository standards and its originating specification.
---

# Code Review

Review the diff between `HEAD` and a fixed point supplied by the user along two axes:

- **Standards**: does the change follow the repository's documented standards?
- **Spec**: does the change meet the originating issue or specification?

Review both axes. Delegate an axis only when an independent reviewer will add useful evidence. Do not launch reviewers by default for a narrow, clear diff.

## 1. Pin the fixed point

Use the fixed point the user named. If none was supplied, ask for it. Capture `git diff <fixed-point>...HEAD` and `git log <fixed-point>..HEAD --oneline` once. Confirm the reference resolves and the diff is non-empty.

## 2. Find the specification

Use issue references, a user-provided path, or a relevant spec under `docs/`, `specs/`, or `.scratch/`. If no specification exists, skip the Spec axis and report that limitation.

## 3. Find applicable standards

Read the standards that apply to the changed code. Repository standards take precedence over general heuristics.

Use code-smell names only as prompts to inspect the diff. Report a possible smell only when the changed code shows a concrete maintainability cost or scope mismatch. A smell label alone does not require a rewrite. Prefer the smallest correction that improves the requested change.

Possible review prompts include unclear names, duplicated logic, speculative abstractions, unnecessary indirection, scattered edits, or complex control flow. Treat each as a judgement call, not a violation.

## 4. Review

Inspect the diff against the relevant standards and specification. A focused review can be done by one reviewer. Use an independent read for an axis only when it is likely to reveal a missed correctness or scope issue; parallelize only when both reviews benefit from independence.

For each finding, cite the changed file and line, explain the concrete impact, and distinguish a standard breach from a heuristic concern. Do not propose unrelated cleanup.

## 5. Report

Keep Standards and Spec findings separate. If the Spec axis has no source, say so. Report verified issues and material uncertainties. Do not add findings to fill a quota.
