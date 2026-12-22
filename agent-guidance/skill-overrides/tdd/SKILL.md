---
name: tdd
description: Test-driven development. Use when the user requests test-first work, names red-green-refactor, or requests integration tests.
---

# Test-Driven Development

Use the red-green loop for the behavior the user asked to build or fix. Write tests that describe observable behavior through public interfaces.

When exploring, read `GLOSSARY.md` if it exists and respect relevant ADRs. See [tests.md](tests.md) and [mocking.md](mocking.md) for test examples and mock guidance.

## Choose a seam

A **seam** is the public boundary where a test observes behavior. Choose the narrowest existing seam that reaches the requested behavior. State the choice and what it covers. Ask the user only when the seam choice changes the public contract or materially changes task scope. Do not ask for approval to use an evident existing interface.

## Avoid weak tests

- Test behavior, not private implementation details.
- Use an independent expected value from a contract, example, or known result.
- Add one test for each distinct behavior needed by the request. Do not create tests for hypothetical behavior.

## Run the loop

- Write one failing test, then implement only enough to pass it.
- Use one vertical slice at a time. Let evidence from that slice guide the next one.
- After a test passes, refactor only when the task requires it or the necessary change can be made simpler without changing scope.
- Use the existing `using-simplify` closeout for behavior changes. Do not invoke the full `code-review` workflow automatically.
