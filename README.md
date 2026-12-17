# examshell

A 42-style exam shell with a stricter grader: **~50 tests per exercise** instead of the subject's examples.

```bash
pip install examshell
examshell
```

## How it works

Pick a language, a rank and a mode with the arrow keys.

- **Real**: random exercises, 100 points, 3 h timer.
- **Practice**: pick any exercise.

Your work lives in `./exam/`:

```
exam/word_ladder/
├── code/word_ladder.py     ← your code
└── subjects/word_ladder.en.txt
```

Type `grademe` to grade it. The shell stops at the first failing test and shows the call, the expected output and your output.

## Grading rules

- **Python**: only `typing` can be imported, and the subject's forbidden functions are checked in the AST.
- **C**: compiled with `-Wall -Wextra -Werror`, allowed functions checked with `nm`, run under AddressSanitizer.
- Every test times out after 15 s.

## Requirements

Python 3.9+. `cc` for rank 02. Linux, macOS or WSL.

## Credits

Subjects come from [examshell-python](https://pypi.org/project/examshell-python/) and [42exam.net](https://rank02.42exam.net/). See `THIRD_PARTY_NOTICES`.
