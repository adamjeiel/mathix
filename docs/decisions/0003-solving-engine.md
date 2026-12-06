# 0003 - Step-by-step solving engine (after the MVP)

Status: DIRECTION DECIDED, NOT STARTED (2026-12-05, project owner)

## Decision
The "show answers" box and step-by-step solving will be a **separate engine written by the
project owner as a side project, in C**, working on the formula **as text**. The MVP does not
depend on it and contains no code for it.

Why: the goal is teaching-quality steps ("chain rule", "complete the square"), where every
step is a named rule. A rule-based engine of our own suits that better than a general
algebra library, and the owner wants to build it.

## Contract with the app (draft, to be fixed when work starts)
```
solve(expression: text, task: text) -> list of steps
step: rule name, expression before (LaTeX), expression after (LaTeX)
```
- The app only displays the steps: each one is LaTeX drawn by the renderer of ADR 0002.
- The engine must not know anything about Qt, Markdown or the notes.
- How C is called from Python (ctypes, cffi, pybind11) is decided later.

## Suggested plan for the engine (not part of the app)
1. Parse text into an expression tree; print it back as LaTeX.
2. Algebra of polynomials and fractions; linear and quadratic equations.
3. Derivatives by rules; then integrals by table; then limits.
4. Systems of equations and matrices.

## Testing aid
SymPy may be used **only as a development-time oracle**: for many generated expressions,
compare the engine's final answer with SymPy's. SymPy is not shipped with the app and is not
a runtime dependency.

## Rules for agents
Do not implement, stub or add dependencies for this engine until the owner starts it and this
file is updated.
