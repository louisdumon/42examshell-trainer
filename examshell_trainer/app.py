"""Shell d'exam interactif (rangs 3, 4 et 5) avec moulinette étendue.

Commande : examshell
Dossier de travail : ./exam/ dans le répertoire où on lance la commande.

    exam/
      <exercice>/
        code/<fichier>.py        <- ton rendu
        subjects/<exercice>.<langue>.txt

Python 3.9+, bibliothèque standard uniquement (Linux, macOS, WSL).
"""
import argparse
import ast
import contextlib
import copy
import importlib.util
import io
import json
import random
import re
import signal
import shutil
import sys
import threading
import time
import unicodedata
import zlib
from pathlib import Path

try:
    import readline  # flèches haut/bas : historique des commandes
    readline.set_auto_history(False)
except ImportError:
    readline = None

from . import c_grader, refs
from .i18n import LANGUAGES, strings

SUBJECTS = json.loads((Path(__file__).with_name("subjects.json")).read_text(encoding="utf-8"))
TEST_COUNT = 50
EXAM_SECONDS = 3 * 60 * 60
RANK_NAMES = {
    2: "C Programming Fundamentals",
    3: "Basic Python Algorithms",
    4: "Medium Python Algorithms",
    5: "Challenging Python Algorithms",
    6: "In-Depth Python Algorithms",
}

# --------------------------------------------------------------------------
# Affichage
# --------------------------------------------------------------------------

COLOR = sys.stdout.isatty()


def sgr(code):
    return f"\033[{code}m" if COLOR else ""


RESET, BOLD, DIM = sgr("0"), sgr("1"), sgr("2")
GREEN, RED, YELLOW, CYAN, MAGENTA, GREY = (
    sgr("38;5;114"), sgr("38;5;203"), sgr("38;5;221"), sgr("38;5;80"), sgr("38;5;176"), sgr("38;5;240"),
)
ANSI = re.compile(r"\033\[[0-9;]*m")
T = strings("en")


def vlen(text):
    """Largeur affichée : les caractères CJK prennent deux colonnes."""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in ANSI.sub("", text))


def clear():
    if COLOR:
        print("\033[2J\033[H", end="")


def panel(lines, title="", color=CYAN, heavy=False):
    h, v, tl, tr, bl, br = ("━", "┃", "┏", "┓", "┗", "┛") if heavy else ("─", "│", "╭", "╮", "╰", "╯")
    width = max([vlen(line) for line in lines] + [vlen(title) + 2])
    top = f" {title} " if title else ""
    print(f"{color}{tl}{h}{RESET}{BOLD}{top}{RESET}{color}{h * (width + 1 - vlen(top))}{tr}{RESET}")
    for line in lines:
        print(f"{color}{v}{RESET} {line}{' ' * (width - vlen(line))} {color}{v}{RESET}")
    print(f"{color}{bl}{h * (width + 2)}{br}{RESET}")


def rule(text, color=CYAN, width=64):
    side = max(2, (width - vlen(text) - 2) // 2)
    print(f"{color}{'─' * side}{RESET} {BOLD}{color}{text}{RESET} {color}{'─' * side}{RESET}")


def short(text, limit=300):
    return text if len(text) <= limit else text[:limit] + f"{GREY} … ({len(text)} {T['chars']}){RESET}"


def ask(prompt, choices=None):
    while True:
        try:
            answer = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            raise SystemExit(0)
        if choices is None or answer in choices:
            return answer
        print(f"{RED}{T['invalid_choice']}{RESET} {DIM}({' / '.join(choices)}){RESET}")


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------

class Timeout(Exception):
    pass


def _on_alarm(signum, frame):
    raise Timeout()


def call_with_timeout(func, args, timeout):
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return "ok", func(*args)
    except Timeout:
        return "timeout", None
    except KeyboardInterrupt:
        raise
    except BaseException as exc:
        return "error", f"{type(exc).__name__}: {exc}"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def parse_call(text):
    expr = ast.parse(text, mode="eval").body
    return expr.func.id, tuple(ast.literal_eval(a) for a in expr.args)


def build_tests(name, seed):
    """Exemples de l'énoncé, puis cas limites, perf et aléatoires.

    Pour un énoncé ambigu, l'exo déclare plusieurs interprétations (alts) :
    on ne garde que les tests où elles donnent toutes la même réponse.
    """
    ex = refs.EXERCISES[name]
    tests, seen = [], set()

    def add(fname, args, label, check_alts=True):
        key = repr((fname, args))
        if key in seen:
            return False
        expected = ex["funcs"][fname](*copy.deepcopy(args))
        if check_alts:
            for alt in ex["alts"]:
                if alt.get(fname, ex["funcs"][fname])(*copy.deepcopy(args)) != expected:
                    return False
        seen.add(key)
        tests.append({"fname": fname, "args": args, "expected": expected, "label": label})
        return True

    for example in SUBJECTS[name]["examples"]:
        fname, args = (ex["parse"] or parse_call)(example["input"])
        add(fname, args, "énoncé", check_alts=False)

    rng = random.Random(seed * 1_000_003 + zlib.crc32(name.encode()))
    misses = 0
    for item in ex["gen"](rng):
        if len(tests) >= TEST_COUNT or misses > 2000:
            break
        label = item[2] if len(item) > 2 else "aléatoire"
        if not add(item[0], tuple(item[1]), label):
            misses += 1
    return tests


ALLOWED_IMPORTS = ["typing"]

# Prototypes des exos à plusieurs fonctions (subjects.json n'en donne qu'une).
PROTOTYPES = {
    "compress_decompress": ["def compress(s: str) -> str:", "def decompress(s: str) -> str:"],
}


def forbidden_functions(name):
    return sorted(set(SUBJECTS[name]["forbidden"] + refs.EXERCISES[name]["forbidden"]))


def subject_lang(name, lang):
    """Langue réellement disponible pour l'énoncé : lang si traduit, sinon "en"."""
    desc = SUBJECTS[name]["description"]
    text = (desc.get(lang) or "").strip()
    if lang != "en" and (not text or text == desc["en"].strip()):
        return "en"
    return lang


def format_subject(name, lang):
    """Énoncé standardisé : définition, puis en-tête fixe, puis exemples."""
    info = SUBJECTS[name]
    description = info["description"][subject_lang(name, lang)]
    if info.get("lang") == "c":
        return description  # format 42 natif : en-tête, consigne et exemples
    # L'interdiction dans le texte de cryptic_sorter passe dans l'en-tête.
    lines = [l for l in description.strip().splitlines() if not ("sorted()" in l and "list.sort()" in l)]
    description = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    forbidden = ", ".join(forbidden_functions(name)) or "none"
    prototype = "\n".join(PROTOTYPES.get(name, [l for l in info["signature"].splitlines()
                                                 if l.lstrip().startswith(("def ", "class "))]))
    examples = "".join(f"\t\nInput: {e['input']}\nOutput: {e['output']}\n" for e in info["examples"])
    return (f"Assignment name:   {name}\n"
            f"Expected files:    {info['file']}\n"
            f"Allowed functions: all built-in functions\n"
            f"Allowed imports:   {', '.join(ALLOWED_IMPORTS) or 'none'}\n"
            f"Forbidden:         {forbidden}\n\n"
            f"{'-' * 80}\n\n"
            f"{description}\n\n"
            f"{prototype}\n\n"
            f"Examples:\n{examples}")


def import_usages(source):
    """Imports hors ALLOWED_IMPORTS : (module, ligne)."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            mods = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mods = [node.module or "."]
        else:
            continue
        for mod in mods:
            if mod.split(".")[0] not in ALLOWED_IMPORTS:
                found.append((mod, node.lineno))
    return found


def forbidden_usages(source, forbidden):
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    found = []
    for spec in forbidden:
        ident = spec.replace("()", "").strip().rsplit(".", 1)[-1]
        method = "." in spec
        for node in ast.walk(tree):
            hit = (
                (not method and isinstance(node, ast.Name) and node.id == ident)
                or (method and isinstance(node, ast.Attribute) and node.attr == ident)
                or (method and isinstance(node, ast.ImportFrom) and any(a.name == ident for a in node.names))
            )
            if hit:
                found.append((spec, node.lineno))
    return found


def verdict(ok, detail):
    print(f"{GREY}{'╌' * 64}{RESET}")
    label = f"{GREEN}{BOLD}{T['success']}{RESET}" if ok else f"{RED}{BOLD}{T['failure']}{RESET}"
    print(f"{label}   {GREY}{detail}{RESET}")


def grademe(root, name, seed):
    """Corrige exam/<exo>/code/<fichier>. Renvoie True si tout passe."""
    info = SUBJECTS[name]
    if info.get("lang") == "c":
        return c_grader.grade(sys.modules[__name__], root, name, seed)
    path = root / name / "code" / info["file"]
    print()
    print(f"{GREY}{Path(root.name) / path.relative_to(root)}{RESET}")

    if not path.is_file():
        print(f"{RED}✗ {T['file_missing']}{RESET}")
        verdict(False, T["hand_in_at"].format(p=path))
        return False

    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        compile(source, str(path), "exec")
    except SyntaxError as exc:
        print(f"{RED}✗ {T['syntax_error'].format(l=exc.lineno, m=exc.msg)}{RESET}")
        verdict(False, T["no_compile"])
        return False

    imports = import_usages(source)
    if imports:
        for mod, line in imports:
            print(f"{RED}✗ {T['import_forbidden'].format(m=mod, l=line)}{RESET}")
        verdict(False, T["import_forbidden_verdict"].format(a=", ".join(ALLOWED_IMPORTS)))
        return False

    banned = forbidden_usages(source, forbidden_functions(name))
    if banned:
        for spec, line in banned:
            print(f"{RED}✗ {T['forbidden'].format(f=spec, l=line)}{RESET}")
        verdict(False, T["forbidden_verdict"])
        return False

    spec = importlib.util.spec_from_file_location(f"rendu_{name}", path)
    module = importlib.util.module_from_spec(spec)
    status, detail = call_with_timeout(spec.loader.exec_module, (module,), 15.0)
    if status != "ok":
        why = T["infinite_import"] if status == "timeout" else detail
        print(f"{RED}✗ {T['import_fail'].format(e=why)}{RESET}")
        verdict(False, T["no_import"])
        return False

    missing = [f for f in refs.EXERCISES[name]["required"] if not callable(getattr(module, f, None))]
    if missing:
        print(f"{RED}✗ {T['func_missing'].format(f=', '.join(missing))}{RESET}")
        verdict(False, T["func_missing_verdict"])
        return False

    tests = build_tests(name, seed)
    timeout = refs.EXERCISES[name]["timeout"]
    print(f"{T['tests']}  ", end="", flush=True)
    start = time.perf_counter()
    failure = None
    passed = 0
    for test in tests:
        student = refs.EXERCISES[name]["student"].get(test["fname"])
        func = student(module) if student else getattr(module, test["fname"])
        status, got = call_with_timeout(func, copy.deepcopy(test["args"]), timeout)
        if status == "ok" and got == test["expected"]:
            passed += 1
            print(f"{GREEN}●{RESET}", end="", flush=True)
            continue
        failure = (passed + 1, test, status, got)
        print(f"{RED}●{RESET}", end="", flush=True)
        break
    elapsed = time.perf_counter() - start
    remaining = len(tests) - passed - (1 if failure else 0)
    print(f"{GREY}{'●' * remaining}{RESET}  {passed}/{len(tests)}")
    seconds = f"{elapsed:.2f} s"

    if failure is None:
        verdict(True, f"{T['n_tests'].format(p=passed, n=len(tests))} · {seconds}")
        return True

    index, test, status, got = failure
    show = refs.EXERCISES[name]["show"].get(test["fname"])
    call = show(test["args"]) if show else f"{test['fname']}({', '.join(repr(a) for a in test['args'])})"
    label = T["labels"].get(test["label"], test["label"])
    width = max(len(T["call"]), len(T["expected"]), len(T["got"])) + 1
    print()
    print(f"{RED}{BOLD}✗ {T['test']} {index} — {label}{RESET}")
    print(f"{GREY}{T['call']:<{width}}{RESET}{short(call)}")
    print(f"{GREY}{T['expected']:<{width}}{RESET}{short(repr(test['expected']))}")
    if status == "timeout":
        got_text = T["timeout"].format(s=f"{timeout:g}")
    elif status == "error":
        got_text = f"{T['exception']} {got}"
    else:
        got_text = repr(got)
    print(f"{GREY}{T['got']:<{width}}{RESET}{RED}{short(got_text)}{RESET}")
    print()
    verdict(False, f"{T['fail_detail'].format(p=passed, r=remaining)} · {seconds}")
    return False


# --------------------------------------------------------------------------
# Session d'exam
# --------------------------------------------------------------------------

class Session:
    def __init__(self, root, rank, mode, seed, lang):
        self.root = root
        self.rank = rank
        self.mode = mode
        self.seed = seed
        self.lang = lang
        self.tasks = sorted(n for n, s in SUBJECTS.items() if s["rank"] == rank)
        # Tous les exos sont au même niveau : le mode réel en tire autant au hasard qu'il y avait d'étapes.
        self.levels = list(range(len({SUBJECTS[n]["level"] for n in self.tasks})))
        self.queue = random.sample(self.tasks, len(self.levels))
        self.level_idx = 0
        self.points = 0
        self.message = ""
        self.deadline = time.monotonic() + EXAM_SECONDS if mode == "real" else None
        self.ticking = threading.Event()
        self.out_lock = threading.Lock()
        if self.deadline:
            threading.Thread(target=self._tick, daemon=True).start()
        self.task = random.choice(self.by_level()) if mode == "real" else self.tasks[0]
        self.prepare()

    def time_left(self):
        return max(0, int(self.deadline - time.monotonic())) if self.deadline else None

    def clock(self):
        """Temps restant, coloré : jaune sous 30 min, rouge sous 10 min."""
        left = self.time_left()
        color = RED if left < 600 else YELLOW if left < 1800 else GREEN
        h, rem = divmod(left, 3600)
        return f"{color}{BOLD}⏱ {h}:{rem // 60:02d}:{rem % 60:02d}{RESET}"

    def draw_clock(self):
        """Dessine le timer en haut à droite sans déplacer le curseur."""
        if not (self.deadline and COLOR):
            return
        text = self.clock()
        col = max(1, shutil.get_terminal_size().columns - vlen(text) + 1)
        with self.out_lock:
            sys.stdout.write(f"\0337\033[1;{col}H{text}\0338")
            sys.stdout.flush()

    def _tick(self):
        """Thread : rafraîchit le timer chaque seconde pendant que le prompt attend."""
        while True:
            self.ticking.wait()
            self.draw_clock()
            time.sleep(1)

    def prompt(self, text, history=False):
        self.draw_clock()
        self.ticking.set()
        if readline:
            # \001/\002 : readline ignore les codes couleur pour calculer la largeur du prompt.
            text = ANSI.sub(lambda m: f"\001{m.group(0)}\002", text)
        try:
            answer = ask(text)
        finally:
            self.ticking.clear()
        if history and readline and answer:
            n = readline.get_current_history_length()
            if not n or readline.get_history_item(n) != answer:
                readline.add_history(answer)
        return answer

    def by_level(self):
        return [self.queue[self.level_idx]]

    def prepare(self):
        """Crée exam/<exo>/code/ et écrit l'énoncé dans exam/<exo>/subjects/."""
        base = self.root / self.task
        (base / "code").mkdir(parents=True, exist_ok=True)
        (base / "subjects").mkdir(parents=True, exist_ok=True)
        (base / "subjects" / f"{self.task}.{subject_lang(self.task, self.lang)}.txt").write_text(
            format_subject(self.task, self.lang), encoding="utf-8")

    def points_bar(self):
        filled = self.points * 40 // 100
        return (f"{BOLD}{T['points']}{RESET}  {GREEN}{'━' * filled}{RESET}"
                f"{GREY}{'━' * (40 - filled)}{RESET}  {BOLD}{self.points}{RESET}/100"
                f"  {GREY}·{RESET}  {BOLD}{T['level_of'].format(i=self.level_idx, n=len(self.levels))}{RESET}")

    def screen(self):
        clear()
        info = SUBJECTS[self.task]
        real = self.mode == "real"
        color = CYAN if real else YELLOW
        title = T["welcome_real"] if real else T["welcome_practice"]
        panel([f"{BOLD}{title}{RESET} {GREY}· {RANK_NAMES.get(self.rank, '')} · {LANGUAGES[self.lang]}{RESET}"],
              color=color, heavy=True)
        if real and not COLOR:
            print(self.clock())
        print()
        rule(self.task, color)
        if real:
            print(self.points_bar())
        labels = [T["subject"], T["code"]]
        w = max(len(x) for x in labels) + 2
        here = Path(self.root.name) / self.task
        print(f"{BOLD}{T['subject']:<{w}}{RESET}{DIM}{here / 'subjects' / f'{self.task}.{subject_lang(self.task, self.lang)}.txt'}{RESET}")
        print(f"{BOLD}{T['code']:<{w}}{RESET}{DIM}{here / 'code' / info['file']}{RESET}")
        print()
        commands = [("grademe", T["cmd_grademe"]), ("subject", T["cmd_subject"])]
        if not real:
            commands += [("choose", T["cmd_choose"]), ("skip", T["cmd_skip"])]
        commands += [("lang", T["cmd_lang"]), ("status", T["cmd_status"]), ("finish", T["cmd_finish"])]
        print(f"{MAGENTA}{BOLD}{T['commands']}{RESET}")
        for cmd, desc in commands:
            print(f"  {color}{BOLD}{cmd:<9}{RESET} {GREY}{desc}{RESET}")
        if self.message:
            print(f"\n{self.message}")
            self.message = ""

    def show_subject(self):
        print()
        rule(f"{T['subject']} · {self.task}", MAGENTA)
        text = format_subject(self.task, self.lang)
        text = re.sub(r"^(Assignment name:|Expected files:|Allowed functions:|Allowed imports:|Forbidden:|Examples:|Input:|Output:)", f"{BOLD}\\1{RESET}",
                      text, flags=re.M)
        print(re.sub(r"^>>> ", f"{GREY}>>>{RESET} ", text, flags=re.M))

    def choose_task(self):
        options = list(self.tasks)
        i = select(T["cmd_choose"], options, YELLOW, start=self.tasks.index(self.task), cancel=True)
        if i is not None:
            self.task = self.tasks[i]
            self.prepare()
        self.screen()

    def on_success(self):
        if self.mode != "real":
            self.message = f"{GREEN}{T['validated_practice']}{RESET}"
            return True
        self.level_idx += 1
        self.points = 100 * self.level_idx // len(self.levels)
        if self.level_idx >= len(self.levels):
            print()
            panel([f"{GREEN}{BOLD}{T['exam_passed']}{RESET}", f"{BOLD}{self.points}/100{RESET}"],
                  color=GREEN, heavy=True)
            return False
        self.task = random.choice(self.by_level())
        self.prepare()
        self.message = f"{GREEN}{T['validated_real'].format(p=self.points, t=f'{BOLD}{self.task}{RESET}{GREEN}')}{RESET}"
        self.prompt(f"\n{GREY}{T['press_enter']}{RESET}")
        return True

    def loop(self):
        global T
        self.screen()
        while True:
            prompt = f"\n{CYAN if self.mode == 'real' else YELLOW}{BOLD}examshell{RESET}> "
            cmd = self.prompt(prompt, history=True)
            if cmd == "grademe" and self.deadline and self.time_left() == 0:
                print(f"{RED}{BOLD}{T['time_up']}{RESET} {BOLD}{self.points}/100{RESET}")
                return
            if cmd == "grademe":
                self.screen()
                if grademe(self.root, self.task, self.seed):
                    if not self.on_success():
                        return
                    if self.mode == "real":
                        self.screen()
            elif cmd == "subject":
                self.show_subject()
            elif cmd == "status":
                self.screen()
            elif cmd == "lang":
                self.lang = choose_lang()
                T = strings(self.lang)
                self.prepare()
                self.screen()
            elif cmd == "finish":
                score = f" {BOLD}{self.points}/100{RESET}" if self.mode == "real" else ""
                print(f"{YELLOW}{T['exam_over']}{RESET}{score}")
                return
            elif self.mode == "practice" and cmd == "choose":
                self.choose_task()
            elif self.mode == "practice" and cmd == "skip":
                i = self.tasks.index(self.task)
                self.task = self.tasks[(i + 1) % len(self.tasks)]
                self.prepare()
                self.screen()
            elif cmd:
                print(f"{RED}{T['unknown_cmd']}{RESET} {cmd!r}")


def read_key():
    """Lit une touche en mode raw : 'up', 'down', 'enter', 'quit' ou le caractère."""
    import termios
    import tty
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            seq = sys.stdin.read(2)
            return {"[A": "up", "[B": "down", "OA": "up", "OB": "down"}.get(seq, "")
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)
    if ch in ("\r", "\n"):
        return "enter"
    if ch in ("\x03", "\x04"):
        return "abort"
    if ch == "q":
        return "quit"
    return {"k": "up", "j": "down"}.get(ch, ch)


def select(title, options, color=CYAN, start=0, cancel=False):
    """Menu : flèches haut/bas (ou j/k) puis Entrée. Renvoie l'indice choisi.

    Sans terminal interactif (entrée redirigée), on tape le numéro de l'option.
    Avec cancel=True, q renvoie None au lieu de quitter.
    """
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        clear()
        panel([f"{opt} {GREY}({i}){RESET}" for i, opt in enumerate(options, start=1)], title=title)
        answer = ask("\n> ", [str(i) for i in range(1, len(options) + 1)])
        return int(answer) - 1

    index, top = start, 0
    print("\033[?25l", end="")
    try:
        while True:
            clear()
            rows = max(3, shutil.get_terminal_size().lines - 6)
            top = min(max(top, index - rows + 1), index, max(0, len(options) - rows))
            lines = [f"{color}{BOLD}❯ {opt}{RESET}" if i == index else f"{GREY}  {ANSI.sub('', opt)}{RESET}"
                     for i, opt in enumerate(options) if top <= i < top + rows]
            panel(lines, title=title)
            print(f"\n{GREY}↑ ↓  ·  {T['nav_hint']}{RESET}", flush=True)
            key = read_key()
            if key == "up":
                index = (index - 1) % len(options)
            elif key == "down":
                index = (index + 1) % len(options)
            elif key.isdigit() and 1 <= int(key) <= len(options) <= 9:
                return int(key) - 1
            elif key == "enter":
                return index
            elif key == "quit" and cancel:
                return None
            elif key in ("quit", "abort"):
                print("\033[?25h")
                raise SystemExit(0)
    finally:
        print("\033[?25h", end="", flush=True)


def choose_lang():
    codes = list(LANGUAGES)
    return codes[select("Language · Langue", [LANGUAGES[c] for c in codes])]


def choose_rank():
    ranks = sorted({s["rank"] for s in SUBJECTS.values()})
    options = [RANK_NAMES.get(r, str(r)) for r in ranks]
    return ranks[select(T["choose_rank"], options)]


def choose_mode():
    options = [f"{T['mode_real']}  {GREY}{T['mode_real_desc']}{RESET}",
               f"{T['mode_practice']}  {GREY}{T['mode_practice_desc']}{RESET}",
               T["back"]]
    return ["real", "practice", None][select(T["choose_mode"], options)]


def main():
    global T
    parser = argparse.ArgumentParser(prog="examshell", description="Exam shell with extended grading (~50 tests).")
    parser.add_argument("--seed", type=int, default=42, help="seed for random tests")
    opts = parser.parse_args()

    signal.signal(signal.SIGALRM, _on_alarm)
    root = Path.cwd() / "exam"
    root.mkdir(exist_ok=True)

    lang = choose_lang()
    T = strings(lang)
    while True:
        rank = choose_rank()
        mode = choose_mode()
        if mode:
            Session(root, rank, mode, opts.seed, lang).loop()
            return


if __name__ == "__main__":
    main()
