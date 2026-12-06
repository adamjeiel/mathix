# Translations

Every text the user reads comes from a translation file, never from the code. This keeps
adding or fixing a language a job for anyone, with no programming.

## Where things are

- `src/mathix/i18n/locales/en.json`, `pt_BR.json`, `es.json`, `de.json`: one file per
  language, a flat list of `"key": "text"`.
- `src/mathix/i18n/catalog.py`: the code that loads them (`tr`, `tr_plural`, `tr_symbol`).
- English (`en.json`) is the reference. A key missing from another language shows the
  English text; a key missing everywhere shows the key itself, which makes the gap easy to
  spot.

## Using a text in code

```python
from mathix.i18n import tr, tr_plural

tr("sidebar.open_library")                       # "Open Library" / "Abrir biblioteca" ...
tr("main.error_rename", error=str(exc))          # fields: "Could not rename: {error}"
tr_plural("status.words", count)                 # uses status.words.one / status.words.other
```

Rules:

1. Ask for a text when it is **shown**, never in a module-level constant (the language is
   chosen after the modules are imported).
2. Fields are written `{name}` and must be the same in every language (a test checks it).
3. Do not build a sentence from pieces; give the translator the whole sentence.
4. Keys are `area.what`, in English and lowercase (`settings.show_grid`).

## Adding a text

1. Add the key to **all four** files (use the English text as a placeholder if you do not
   know the translation yet; a translator can improve it later).
2. Use it with `tr("area.what")`.
3. Run `pytest tests/unit/i18n`. It fails if a language is missing a key, if a `{field}`
   differs, if the code asks for a key that does not exist, or if a key is no longer used.

Two families of keys are built at run time and checked by their own tests:
`cheat.<id>.name` / `.note` (the Markdown reference in Settings) and `symbol.<name>` (the
tooltips of the math symbols).

## Adding a language

1. Copy `en.json` to `<code>.json` (for example `fr.json`) and translate the values.
2. Add the code to `LANGUAGES` and its own name to `LANGUAGE_NAMES` in `i18n/catalog.py`,
   and a rule for it in `_match_language` if the operating system uses a different code.
3. Run `pytest tests/unit/i18n`.

## How the language is chosen

Settings > General > Language: "System default" or one language. With "System default"
Mathix reads `LC_ALL`, `LC_MESSAGES`, `LANGUAGE` and `LANG`, and uses English when none of
them matches. The choice is applied **when Mathix starts** (the Settings window says so),
so no open window has to change its texts. Qt's own buttons (OK, Cancel, Yes, No) follow
the same language through Qt's translation files.

## What is not translated on purpose

- Technical error details that come from the system (file paths, `OSError` messages).
- Code, LaTeX and Markdown syntax shown in the reference.
- The names "Mathix" and "Markdown".
