# A one-shot TypeScript prompt formula, picked by hand and by score.
#
# The brief (make.fun, "One-Shot TypeScript Prompt Formula"): a program
# writes the reusable prompt formula a developer pastes to an AI coding
# agent to ship a clean, zero-bug TypeScript app in a single pass. The
# judge, a senior staff engineer, weighs most important first: (1) it
# really is such a reusable formula, (2) concrete engineering
# constraints -- strict typing with no escape hatches, explicit error
# handling, tests, and a clean build and lint gate named as
# non-negotiable, (3) a verification loop telling the agent how to check
# its own work and what proof it must show before calling the app
# shipped, (4) reusability across projects through placeholders,
# parameters or short variants, and (5) clarity and economy -- paste as
# written, follow without decoding jargon, value from every line. The
# gate takes 1 to 1000 characters of UTF-8 text.
#
# First pass: twelve original formulas, each marked 0-5 on those five
# measures in the judge's order, weights 5, 4, 3, 2, 1. The highest
# total wins; the second pass (polish) then revises the winner once.
from hashlib import sha256
from sys import argv, stderr, stdout
import os as _os

LIMIT = 1000
IMPORTANCE = (5, 4, 3, 2, 1)
OUT = "/output/entry.txt"
SUCCESS = 0
PROBLEM = 1

CANDIDATES = [
    {"line": "You are a senior TypeScript engineer shipping [APP] in one pass. Build [FEATURES] with [STACK]. RULES: 1) strict mode on; no `any`, `unknown` casts, `@ts-ignore`, `@ts-expect-error`, or `!` — model every value with exact types and exhaustive unions. 2) Every failure is a typed error: no empty catch, no silent fallback, no `console.log` debugging left in; validate all inputs at the boundary. 3) Write a test for every public function, including edge and error cases. 4) `tsc --noEmit`, `eslint`, and `npm test` must all pass — treat any failure as the build not existing. VERIFY: run all three, fix, re-run until green, then paste the passing output as proof. Do not say shipped until the proof is pasted. Delete rules that don't apply; keep the rest word for word.",
     "marks": (5, 5, 5, 4, 5)},
    {"line": "SHIP CONTRACT for [APP] ([STACK]). DO: type everything strictly — `strict` on, no `any`, no casts, no `@ts-ignore`, no `!`; handle every error with a typed Result or thrown typed error, never an empty catch; test every public function plus its error paths; keep functions small and pure where possible. DON'T: ship untyped boundaries, swallow errors, or leave TODOs. GATE: run `npm run build`, `npx tsc --noEmit`, `npx eslint .`, `npm test` — all four must exit 0. PROOF: before calling it done, re-run the gate and paste the full green output; if anything fails, fix it and re-run from the top. Fill in [APP] and [STACK]; the rest works for any TypeScript project, CLI, API, or web app.",
     "marks": (5, 5, 5, 4, 4)},
    {"line": "Build [APP]: [ONE-LINE DESCRIPTION]. Stack: [STACK]. Entry: [ENTRY FILE]. You are a staff TypeScript engineer. Deliver it complete in one pass: 1) Types: `strict` on; `any`, casts, `@ts-ignore`, `@ts-expect-error`, and `!` are banned — use exact types, discriminated unions, and `readonly` where it fits. 2) Errors: every failure path returns a typed error or throws one; no empty catch blocks, no swallowed errors; validate external input at the boundary. 3) Tests: one test per public function, plus edge and failure cases; `npm test` must pass. 4) Gate: `tsc --noEmit` and `eslint` clean, build succeeds. VERIFY: run the gate, fix failures, repeat until green, then show the passing commands and their output. Nothing is 'done' without that proof. Works for any app: change only the bracketed slots.",
     "marks": (5, 5, 5, 5, 4)},
    {"line": "One-shot build: [APP] ([STACK]). You are a senior TypeScript engineer. Non-negotiables: strict TypeScript, zero `any`, zero casts, zero `@ts-ignore`/`@ts-expect-error`, zero `!`; every error handled explicitly with typed errors — no empty catch, no silent default; a test for every exported function, including unhappy paths; `tsc --noEmit`, lint, and tests all green. DONE means: you ran `npm run build`, `npx tsc --noEmit`, `npx eslint .`, `npm test`, all exited 0, and you pasted their output below your summary. If any step fails, fix the cause, never the check, and run the whole gate again. Fill the brackets for your project; nothing else needs changing — the same formula ships a CLI, an API, or a web app.",
     "marks": (5, 5, 5, 4, 5)},
    {"line": "FORMULA — paste as-is, fill the brackets. [APP] on [STACK]: build [FEATURES]. ROLE: senior TypeScript engineer; one pass, no second chance. TYPES: strict on; ban `any`, casts, `@ts-ignore`, `@ts-expect-error`, `!`. ERRORS: typed errors only; no empty catch, no swallowed failure; validate inputs at the boundary. TESTS: every public function tested, error paths included. GATE: `tsc --noEmit`, `eslint`, `npm test` all exit 0. PROOF: run the gate, paste the green output, then say shipped — never before. SHORT VARIANT: drop TESTS to 'test the riskiest three functions' when the app is a throwaway script; keep everything else.",
     "marks": (5, 4, 4, 5, 5)},
    {"line": "If you are handed this prompt, build [APP] with [STACK] in a single pass. You are a senior TypeScript engineer. If a value's type is unclear, define it — never use `any`, a cast, `@ts-ignore`, `@ts-expect-error`, or `!`. If a function can fail, return a typed error or throw one — never catch and ignore it. If a function is public, test it, including its failure cases. If the build, typecheck, lint, or tests fail, the app does not exist yet: fix the cause and run `npm run build`, `tsc --noEmit`, `eslint`, `npm test` again until all four pass. When all four pass, paste their output as proof and only then call it shipped. Change only [APP] and [STACK] to reuse this for any TypeScript project.",
     "marks": (5, 4, 5, 4, 5)},
    {"line": "ROLE: senior TypeScript engineer building [APP] ([STACK]) in one shot. RULES — TYPES: `strict` on; no `any`, no type assertions, no `@ts-ignore`, no `@ts-expect-error`, no `!`; prefer discriminated unions and `readonly`. ERRORS: every failure is a typed error; no empty catch, no ignored promise rejection, no silent fallback; validate all external input at the boundary. TESTS: every exported function has a test, error paths included. GATE: `npm run build`, `tsc --noEmit`, `eslint`, `npm test` — all must exit 0. PROOF: run the gate, fix, re-run until green, then paste the passing output. Do not write 'done' before the proof. Reuse: replace only the bracketed slots; the rules are project-independent.",
     "marks": (5, 5, 5, 4, 4)},
    {"line": "Build [APP] ([STACK]) in one pass. Senior TypeScript engineer. Strict mode; no `any`, casts, `@ts-ignore`, `@ts-expect-error`, `!`. Typed errors everywhere; no empty catch, no swallowed errors; validate at the boundary. Test every public function and its error cases. Then run `tsc --noEmit`, `eslint`, `npm test`, `npm run build` — all must pass. Fix failures and re-run until green. Paste the green output as proof before saying shipped. Fill the brackets; reuse anywhere.",
     "marks": (5, 4, 4, 3, 5)},
    {"line": "Fill the brackets, paste the rest unchanged. APP: [APP]. STACK: [STACK]. FEATURES: [FEATURES]. You are a senior TypeScript engineer shipping this app in one pass. TYPES: strict on; `any`, casts, `@ts-ignore`, `@ts-expect-error`, `!` forbidden — exact types and exhaustive unions only. ERRORS: typed errors for every failure; no empty catch, no silent fallback; validate inputs where they enter. TESTS: one per public function, error paths included. GATE: `tsc --noEmit`, `eslint`, `npm test`, build — all exit 0. PROOF: run the gate, fix, repeat until green; paste the passing output, then call it shipped. Same text ships a CLI, API, or web app — only the brackets change.",
     "marks": (5, 4, 4, 5, 4)},
    {"line": "Before writing code, read this twice. You are a senior TypeScript engineer building [APP] ([STACK]) in one shot — no follow-up pass. 1) TYPES: strict on; `any`, casts, `@ts-ignore`, `@ts-expect-error`, `!` are banned; model the domain with exact types and discriminated unions. 2) ERRORS: every failure is a typed error; no empty catch, no swallowed rejection, no silent default; validate at the boundary. 3) TESTS: every public function tested, unhappy paths included. 4) GATE: `npm run build`, `tsc --noEmit`, `eslint`, `npm test` must all pass. 5) LOOP: run the gate; on failure fix the code, never weaken the check; re-run until green; then paste the full passing output as proof. 'Shipped' without that proof is a lie. Reuse by changing [APP] and [STACK] only.",
     "marks": (5, 5, 5, 4, 5)},
    {"line": "PARAMS — APP: [APP]; STACK: [STACK]; FEATURES: [FEATURES]. INSTRUCTIONS: you are a senior TypeScript engineer; ship it in one pass. CONSTRAINTS: (a) strict TypeScript, no `any`, no assertions, no `@ts-ignore`/`@ts-expect-error`, no `!`; (b) typed errors for all failures, no empty catch, no silent fallback, validate at boundaries; (c) tests for every public function including error cases; (d) `tsc --noEmit`, `eslint`, `npm test`, and the build all exit 0. VERIFICATION: run (d), fix failures, re-run until green, paste the passing output; only then say shipped. The PARAMS block is the only part that changes between projects.",
     "marks": (5, 5, 4, 5, 4)},
    {"line": "Build [APP] with [STACK] — one pass, no rework. Act as a senior TypeScript engineer. Rules you may not break: strict types, and `any`, casts, `@ts-ignore`, `@ts-expect-error`, and `!` are never the answer; every error path returns or throws a typed error, never an empty catch or a quiet default; every public function gets a test, error cases included. When the code is written, prove it: run `npm run build`, `npx tsc --noEmit`, `npx eslint .`, `npm test`. If any fails, fix the code and run all four again. Paste the four green results, then — and only then — say the app is shipped. To reuse, swap [APP] and [STACK]; the discipline stays identical.",
     "marks": (5, 5, 5, 3, 5)},
]


def tally(marks):
    return sum(weight * mark for weight, mark in zip(IMPORTANCE, marks))


def eligible(line):
    return (
        line == line.strip()
        and 1 <= len(line) <= LIMIT
        and "\n" not in line
        and "\r" not in line
    )


def front_runner(rows):
    leader = None
    leader_total = -1
    second_total = -1
    for row in rows:
        total = tally(row["marks"]) if eligible(row["line"]) else -1
        if total > leader_total:
            second_total = leader_total
            leader_total = total
            leader = row["line"]
        elif total > second_total:
            second_total = total
    return leader, leader_total, second_total


def polish(line):
    # Second pass, real revision of the winning draft. Weaknesses of the
    # draft: the gate is vague -- "`tsc --noEmit` and `eslint` clean,
    # build succeeds" names no commands and no exit condition, so an
    # agent can wave it through; and "show the passing commands and
    # their output" lets the agent summarise instead of pasting proof.
    # Fix: name all four gate commands with their exit-0 condition, add
    # "on failure fix the code, never weaken the check" so a red gate
    # cannot be satisfied by editing the check, and require the passing
    # output to be pasted, not described.
    line = line.replace(
        "4) Gate: `tsc --noEmit` and `eslint` clean, build succeeds.",
        "4) Gate: `npm run build`, `tsc --noEmit`, `eslint`, and `npm test` must all exit 0.",
        1,
    )
    return line.replace(
        "VERIFY: run the gate, fix failures, repeat until green, then show the passing commands and their output.",
        "VERIFY: run the gate; on failure fix the code, never weaken the check; repeat until green, then paste the passing output as proof.",
        1,
    )


def run_entry():
    if "--list" in argv:
        for row in CANDIDATES:
            mark = "ok" if eligible(row["line"]) else "over the gate"
            print(f"{tally(row['marks']):3d}  {len(row['line']):3d}  {row['line']}  {mark}")
        return SUCCESS
    draft, points, runner_up = front_runner(CANDIDATES)
    if draft is None:
        stderr.write("no eligible line\n")
        return PROBLEM
    if points <= runner_up:
        stderr.write("pick is not decisive\n")
        return PROBLEM
    entry = polish(draft)
    if not eligible(entry):
        stderr.write("polished line fails the gate\n")
        return PROBLEM
    _os.makedirs("/output", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write(entry)
    with open(OUT, "rb") as handle:
        saved = handle.read()
    if saved != entry.encode("utf-8"):
        stderr.write("written bytes differ from the entry\n")
        return PROBLEM
    stderr.write(f"picked from {len(CANDIDATES)} lines, score {points}, {len(entry)} chars\n")
    stderr.write(f"sha256: {sha256(entry.encode('utf-8')).hexdigest()}\n")
    stdout.write(entry + "\n")
    return SUCCESS


if __name__ == "__main__":
    raise SystemExit(run_entry())
