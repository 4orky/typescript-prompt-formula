#!/usr/bin/env python3
# A chooser for the make.fun bounty "One-Shot TypeScript Prompt Formula".
# It scores twelve hand-written prompt formulas against the brief, keeps the
# strongest, revises that draft once in a second pass, and writes the result
# to /output/entry.txt. The brief asks for a reusable formula a developer can
# paste to a coding agent to ship a clean TypeScript app in a single pass.
# The judge, a senior staff engineer, ranks the measures in this order:
# (a) it really is a reusable one-shot formula, (b) concrete engineering
# constraints -- strict typing with no escape hatches, typed errors, tests,
# and a build/lint gate that is non-negotiable, (c) a verification loop that
# makes the agent check its own work and show proof before calling anything
# shipped, (d) reuse across projects through slots or short variants, and
# (e) clarity and economy -- paste as written, follow without decoding
# jargon, value from every line. Weights 5, 4, 3, 2, 1 follow that order,
# each measure marked 0-5, and the gate takes 1 to 1000 characters of UTF-8.
import hashlib
import sys
from pathlib import Path
MAX_CHARS = 1000
WEIGHTS = (5, 4, 3, 2, 1)
DESTINATION = Path("/output/entry.txt")
EXIT_OK = 0
EXIT_BAD = 1
_DRAFT_HEAD = "Build [APP]: [ONE-LINE DESCRIPTION]. Stack: [STACK]. Entry: [ENTRY FILE]. "
_DRAFT_ROLE = "You are a staff TypeScript engineer. Deliver it complete in one pass: "
_DRAFT_TYPES = "1) Types: `strict` on; `any`, casts, `@ts-ignore`, `@ts-expect-error`, and `!` are banned — use exact types, discriminated unions, and `readonly` where it fits. "
_DRAFT_ERRORS = "2) Errors: every failure path returns a typed error or throws one; no empty catch blocks, no swallowed errors; validate external input at the boundary. "
_DRAFT_TESTS = "3) Tests: one test per public function, plus edge and failure cases; `npm test` must pass. "
_DRAFT_GATE = "4) Gate: `tsc --noEmit` and `eslint` clean, build succeeds. "
_DRAFT_VERIFY = "VERIFY: run the gate, fix failures, repeat until green, then show the passing commands and their output. "
_DRAFT_TAIL = "Nothing is 'done' without that proof. Works for any app: change only the bracketed slots."
DRAFT = _DRAFT_HEAD + _DRAFT_ROLE + _DRAFT_TYPES + _DRAFT_ERRORS + _DRAFT_TESTS + _DRAFT_GATE + _DRAFT_VERIFY + _DRAFT_TAIL
FORMULAS = [
    {"text": "Paste this, fill the brackets, ship [APP] in one pass. Stack: [STACK]. Entry: [ENTRY FILE]. You are a staff TypeScript engineer. Types: `strict` on; `any`, casts, `@ts-ignore`, `@ts-expect-error`, and `!` are out — exact types and discriminated unions only. Errors: typed errors for every failure path, no empty catch, nothing swallowed; validate external input at the boundary. Tests: one per public function plus edge and failure cases; `npm test` must pass. Gate: `npm run build`, `tsc --noEmit`, `eslint`, `npm test` all exit 0. VERIFY: run the gate; fix the code, never the check; repeat until green, then paste the passing output as proof. Nothing is 'done' without that proof. Reuse it anywhere: only the brackets change.", "score": (5, 5, 5, 4, 5)},
    {"text": "ONE-SHOT CONTRACT for [APP] on [STACK]. You are a staff TypeScript engineer delivering it complete in a single pass. Rule one — types: strict on, no `any`, no casts, no `@ts-ignore`, no `@ts-expect-error`, no `!`; model the domain with exact types and readonly fields where they fit. Rule two — errors: every failure returns or throws a typed error; no empty catch blocks, no silent fallbacks; validate inputs at the boundary. Rule three — tests: every public function tested, unhappy paths included. Rule four — gate: `npm run build`, `tsc --noEmit`, `eslint`, `npm test` must all exit 0. PROOF: run the gate, fix failures, re-run until green, paste the green output, then call it shipped. Change only [APP] and [STACK] to reuse.", "score": (5, 5, 5, 4, 4)},
    {"text": DRAFT, "score": (5, 5, 5, 5, 4)},
    {"text": "Ship [APP] ([STACK]) in a single pass — no second attempt. You are a staff TypeScript engineer. Non-negotiables: strict TypeScript with zero `any`, zero casts, zero `@ts-ignore` or `@ts-expect-error`, zero `!`; every error handled as a typed error, never an empty catch or a quiet default; a test for every public function including its failure modes. Done means you ran `npm run build`, `tsc --noEmit`, `eslint`, and `npm test`, all exited 0, and you pasted their output underneath your summary. A red step means fixing the code and running the whole gate again — never editing the check to make it pass. Fill the brackets for your project; the same text ships a CLI, an API, or a web app.", "score": (5, 5, 5, 4, 5)},
    {"text": "FORMULA — paste as written, fill the brackets. [APP] on [STACK], entry [ENTRY FILE]: build it in one pass. ROLE: staff TypeScript engineer. TYPES: strict on; ban `any`, casts, `@ts-ignore`, `@ts-expect-error`, `!`; prefer exact types, discriminated unions, readonly. ERRORS: typed errors only; no empty catch, no swallowed failure; validate inputs where they arrive. TESTS: every public function tested, error paths included. GATE: `npm run build`, `tsc --noEmit`, `eslint`, `npm test` — all exit 0. PROOF: run the gate, paste the green output, then say shipped — never before. SHORT VARIANT: for a throwaway script, test only the riskiest three functions; keep everything else.", "score": (5, 4, 4, 5, 5)},
    {"text": "If this prompt reaches you, build [APP] with [STACK] in one pass. You are a staff TypeScript engineer. If a value's type is unclear, define it — never reach for `any`, a cast, `@ts-ignore`, `@ts-expect-error`, or `!`. If a function can fail, return a typed error or throw one — never catch it and move on in silence. If a function is public, test it, including the ways it fails. If the build, typecheck, lint, or tests fail, the app does not exist yet: fix the cause and run `npm run build`, `tsc --noEmit`, `eslint`, `npm test` again until all four pass. Paste their output as proof and only then call it shipped. Change only [APP] and [STACK] to reuse this for any TypeScript project.", "score": (5, 4, 5, 4, 5)},
    {"text": "You are the staff TypeScript engineer on [APP] ([STACK]), and you get one pass. Types first: `strict` on; `any`, assertions, `@ts-ignore`, `@ts-expect-error`, and `!` are all banned — reach for discriminated unions and `readonly` instead. Errors next: every failure surfaces as a typed error; empty catches, dropped rejections, and quiet defaults are all out; validate external input at the boundary. Tests: one for every exported function, failure cases included. Gate: `npm run build`, `tsc --noEmit`, `eslint`, `npm test`, each exiting 0. Proof: run the gate, fix what fails, re-run until green, paste the passing output — 'done' comes after the proof, never before. Reuse it by swapping the bracketed slots only.", "score": (5, 5, 5, 4, 4)},
    {"text": "One pass, [APP], [STACK]. You are a staff TypeScript engineer and this is the whole spec: strict types with no `any`, no casts, no `@ts-ignore`, no `@ts-expect-error`, no `!`; typed errors on every failure path, no empty catch, nothing swallowed, inputs validated at the boundary; a test for each public function plus its error cases. Close it out by running `npm run build`, `tsc --noEmit`, `eslint`, and `npm test` until every one exits 0, fixing the code — never the check — whenever one goes red, and paste the green output as proof before claiming it is shipped. Swap the brackets; the discipline stays the same.", "score": (5, 4, 4, 3, 5)},
    {"text": "PARAMS — APP: [APP]; STACK: [STACK]; ENTRY: [ENTRY FILE]. INSTRUCTIONS: you are a staff TypeScript engineer; ship it in one pass. TYPES: strict on; `any`, casts, `@ts-ignore`, `@ts-expect-error`, `!` forbidden — exact types and exhaustive unions only. ERRORS: a typed error for every failure; no empty catch, no silent fallback; validate inputs where they enter. TESTS: one per public function, error paths included. GATE: `npm run build`, `tsc --noEmit`, `eslint`, `npm test` — all exit 0. PROOF: run the gate, fix, repeat until green; paste the passing output, then call it shipped. The PARAMS block is the only part that changes between projects.", "score": (5, 4, 4, 5, 4)},
    {"text": "Read this twice before you write a line of code. You are a staff TypeScript engineer, and [APP] ([STACK]) gets exactly one pass. 1) TYPES: strict on; `any`, casts, `@ts-ignore`, `@ts-expect-error`, `!` are banned; model the domain with exact types and discriminated unions. 2) ERRORS: every failure is a typed error; no empty catch, no swallowed rejection, no silent default; validate at the boundary. 3) TESTS: every public function tested, unhappy paths included. 4) GATE: `npm run build`, `tsc --noEmit`, `eslint`, `npm test` must all pass. 5) LOOP: run the gate; on failure fix the code, never weaken the check; re-run until green; then paste the full passing output as proof. 'Shipped' without that proof is a lie. Reuse by changing [APP] and [STACK] only.", "score": (5, 5, 5, 4, 5)},
    {"text": "CONFIG — APP: [APP]; STACK: [STACK]; FEATURES: [FEATURES]. You are a staff TypeScript engineer; ship it in one pass. CONSTRAINTS: (a) strict TypeScript, no `any`, no assertions, no `@ts-ignore` or `@ts-expect-error`, no `!`; (b) typed errors for all failures, no empty catch, no silent fallback, validate at the boundaries; (c) a test for every public function including its error cases; (d) `npm run build`, `tsc --noEmit`, `eslint`, `npm test` all exit 0. VERIFICATION: run (d), fix what fails, re-run until green, paste the passing output; only then say shipped. The CONFIG block is the only part that changes between projects.", "score": (5, 5, 4, 5, 4)},
    {"text": "Build [APP] with [STACK] — one pass, no rework. You are a staff TypeScript engineer, and these rules do not bend: strict types, with `any`, casts, `@ts-ignore`, `@ts-expect-error`, and `!` never the answer; every error path returns or throws a typed error, never an empty catch or a quiet default; every public function gets a test, error cases included. When the code is written, prove it: run `npm run build`, `tsc --noEmit`, `eslint`, `npm test`. If any fails, fix the code and run all four again. Paste the four green results, then — and only then — say the app is shipped. To reuse, swap [APP] and [STACK]; the discipline stays identical.", "score": (5, 5, 5, 3, 5)},
]  # end of the twelve formulas
def weighted(marks):
    total = 0
    for weight, mark in zip(WEIGHTS, marks):
        total += weight * mark
    return total
def admissible(text):
    return text == text.strip() and 1 <= len(text) <= MAX_CHARS and "\n" not in text and "\r" not in text
def pick_best(entries):
    best_text = None
    best_points = -1
    runner_points = -1
    for entry in entries:
        points = weighted(entry["score"]) if admissible(entry["text"]) else -1
        if points > best_points:
            runner_points = best_points
            best_points = points
            best_text = entry["text"]
        elif points > runner_points:
            runner_points = points
    return best_text, best_points, runner_points
def refine(text):
    # Second pass, a real revision of the winning draft. Two soft spots in
    # the draft: the gate is vague -- "`tsc --noEmit` and `eslint` clean,
    # build succeeds" names no commands and no exit condition, so an agent
    # can wave it through; and "show the passing commands and their output"
    # lets the agent summarise instead of pasting proof. The fix names all
    # four gate commands with their exit-0 condition, adds "on failure fix
    # the code, never weaken the check" so a red gate cannot be satisfied
    # by editing the check, and requires the passing output to be pasted.
    weak_gate = "4) Gate: `tsc --noEmit` and `eslint` clean, build succeeds."
    strong_gate = "4) Gate: `npm run build`, `tsc --noEmit`, `eslint`, and `npm test` must all exit 0."
    weak_proof = "VERIFY: run the gate, fix failures, repeat until green, then show the passing commands and their output."
    strong_proof = "VERIFY: run the gate; on failure fix the code, never weaken the check; repeat until green, then paste the passing output as proof."
    fixed = text.replace(weak_gate, strong_gate, 1)
    fixed = fixed.replace(weak_proof, strong_proof, 1)
    # Guard: a silent no-op replace would ship the unrevised draft, so fail
    # loudly here if either swap missed instead of writing it out unrevised.
    if fixed == text or strong_gate not in fixed or strong_proof not in fixed:
        raise ValueError("second-pass revision did not land on the draft")
    return fixed
def list_formulas():
    for entry in FORMULAS:
        verdict = "ok" if admissible(entry["text"]) else "over the gate"
        print(f"{weighted(entry['score']):3d}  {len(entry['text']):3d}  {entry['text']}  {verdict}")
    return EXIT_OK
def main():
    if "--list" in sys.argv:
        return list_formulas()
    choice, points, runner_up = pick_best(FORMULAS)
    if choice is None:
        sys.stderr.write("no admissible formula\n")
        return EXIT_BAD
    if runner_up >= points:
        sys.stderr.write("pick is not decisive\n")
        return EXIT_BAD
    entry = refine(choice)
    if not admissible(entry):
        sys.stderr.write("revised formula fails the gate\n")
        return EXIT_BAD
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    DESTINATION.write_text(entry, encoding="utf-8")
    if DESTINATION.read_bytes() != entry.encode("utf-8"):
        sys.stderr.write("written bytes differ from the entry\n")
        return EXIT_BAD
    digest = hashlib.sha256(entry.encode("utf-8")).hexdigest()
    sys.stderr.write(f"picked from {len(FORMULAS)} formulas, score {points}, runner-up {runner_up}, {len(entry)} chars\n")
    sys.stderr.write(f"sha256: {digest}\n")
    sys.stdout.write(entry + "\n")
    return EXIT_OK
raise SystemExit(main())
