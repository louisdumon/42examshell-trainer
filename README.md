# examshell_trainer

A 42-style Python exam shell, with a stricter grader.

`grademe` runs **~50 tests** per exercise (edge cases, big inputs, random cases) instead of just the subject's examples.

```
Tests  ●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●  50/50
╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌
SUCCESS   50/50 tests · 0.01 s
```

## Install

```bash
uv tool install ./examshell_trainer      # or: pip install --user ./examshell_trainer
```

## Use

```bash
examshell
```

Pick a language, a rank and a mode with the arrow keys:

- **Real**: one random exercise per level, 100 points, 3 h timer.
- **Practice**: pick any exercise.

Everything happens in `./exam/`:

```
exam/
└── py_word_ladder/
    ├── code/py_word_ladder.py      ← your code goes here
    └── subjects/py_word_ladder.en.txt
```

Commands: `grademe` · `subject` · `list` · `choose` · `skip` · `lang` · `status` · `finish`

## Rules

- Only `typing` can be imported.
- Each test times out after 15 s.
- Grading stops at the first failure and shows the call, the expected value and what you returned.

## Content

29 exercises from ranks 03 (Basic), 04 (Medium) and 05 (Challenging), with subjects in 9 languages.
Python 3.9+, standard library only. Runs on Linux, macOS and WSL.

> `examshell_trainer/refs.py` holds the reference solutions. Don't open it unless you want spoilers.

## Credits

Subjects come from [examshell-python](https://pypi.org/project/examshell-python/) (MIT), see `THIRD_PARTY_NOTICES`.
