"""Correction des exos C (rang 02).

Étapes, comme la moulinette de 42 :
1. compilation de chaque .c rendu avec cc -Wall -Wextra -Werror ;
2. fonctions autorisées : nm -u sur les .o, comparé à "Allowed functions" ;
3. édition de liens (avec un main de test pour les exos de type fonction),
   avec AddressSanitizer quand le compilateur le permet ;
4. ~50 tests : chaque test lance le binaire dans un sous-processus et compare
   stdout octet par octet avec la sortie attendue.
"""
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

from . import c_tests

TEST_COUNT = 50
TIMEOUT = 15.0
CC = os.environ.get("CC", "cc")
STD = ["-std=gnu11"]
WARN = ["-Wall", "-Wextra", "-Werror"]
ASAN_EXIT = 86
# Symboles que le compilateur peut ajouter tout seul.
COMPILER_SYMBOLS = {
    "__stack_chk_fail", "__stack_chk_guard", "__chkstk_darwin", "_GLOBAL_OFFSET_TABLE_", "dyld_stub_binder",
    "memcpy", "memset", "memmove", "__memcpy_chk", "__memset_chk", "__bzero", "bzero",
}
# Parmi eux, les fonctions de la libc qu'un élève peut aussi appeler à la main :
# pour celles-là on regarde le code source.
LIBC_IN_COMPILER_SYMBOLS = ("memcpy", "memset", "memmove", "bzero")
SIGNALS = {
    signal.SIGSEGV: "Segmentation fault", signal.SIGBUS: "Bus error", signal.SIGABRT: "Abort",
    signal.SIGFPE: "Floating point exception", signal.SIGILL: "Illegal instruction",
}
_asan = None
_warn = None


def warn_flags():
    """-Wall -Wextra -Werror, sans le warning de clang sur les prototypes sans
    paramètres : le sujet ft_list_remove_if impose int (*cmp)(), que gcc accepte."""
    global _warn
    if _warn is None:
        tmp = Path(tempfile.mkdtemp(prefix="examshell-w-"))
        try:
            (tmp / "t.c").write_text("int f(void) { return 0; }\n")
            extra = ["-Wno-deprecated-non-prototype"]
            r = subprocess.run([CC, *WARN, *extra, "-c", str(tmp / "t.c"), "-o", str(tmp / "t.o")], capture_output=True)
            _warn = WARN + (extra if r.returncode == 0 else [])
        except OSError:
            _warn = WARN
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return _warn


def asan_flags():
    """-fsanitize=address si le compilateur sait le faire (testé une seule fois)."""
    global _asan
    if _asan is None:
        tmp = Path(tempfile.mkdtemp(prefix="examshell-asan-"))
        try:
            (tmp / "t.c").write_text("int main(void) { return 0; }\n")
            flags = ["-fsanitize=address", "-fno-omit-frame-pointer", "-g"]
            r = subprocess.run([CC, *flags, str(tmp / "t.c"), "-o", str(tmp / "t")], capture_output=True)
            ok = r.returncode == 0 and subprocess.run([str(tmp / "t")], capture_output=True).returncode == 0
            _asan = flags if ok else []
        except OSError:
            _asan = []
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return _asan


def allowed_functions(description):
    m = re.search(r"Allowed functions\s*:[ \t]*([^\n]*)", description)
    raw = m.group(1).strip() if m else ""
    if raw.lower() in ("", "none", "-") or raw.startswith("---"):
        return set()
    return {f.strip() for f in re.split(r"[,\s]+", raw) if f.strip()}


def strip_c(source):
    """Retire commentaires, chaînes et caractères littéraux du code C."""
    pattern = r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\''
    return re.sub(pattern, " ", source, flags=re.S)


def written_libc_calls(sources):
    """memcpy/memset/... écrits dans le code (et pas ajoutés par le compilateur)."""
    found = set()
    for src in sources:
        code = strip_c(src.read_text(encoding="utf-8", errors="replace"))
        for name in LIBC_IN_COMPILER_SYMBOLS:
            if re.search(rf"\b{name}\b", code):
                found.add(name)
    return found


def symbols(objects):
    """(définis, non définis) sur l'ensemble des .o, noms sans le _ de macOS."""
    defined, undefined = set(), set()
    for obj in objects:
        out = subprocess.run(["nm", str(obj)], capture_output=True, text=True).stdout
        for line in out.splitlines():
            parts = line.split()
            if len(parts) < 2:
                continue
            kind, name = parts[-2], parts[-1]
            if sys.platform == "darwin" and name.startswith("_"):
                name = name[1:]
            name = name.split("@")[0]
            if kind == "U":
                undefined.add(name)
            elif kind.upper() in ("T", "D", "B", "C", "S", "R"):
                defined.add(name)
    return defined, undefined


def build_tests(name, seed, examples):
    ex = c_tests.EXERCISES[name]
    rng = random.Random(seed * 1_000_003 + zlib.crc32(name.encode()))
    tests, seen = [], set()
    if ex["kind"] == "program":
        for args in examples:
            key = repr(args)
            if key not in seen:
                seen.add(key)
                tests.append({"args": args, "expected": ex["ref"](args), "label": "énoncé"})
        misses = 0
        for args, label in ex["gen"](rng):
            if len(tests) >= TEST_COUNT or misses > 500:
                break
            key = repr(args)
            if key in seen:
                misses += 1
                continue
            seen.add(key)
            tests.append({"args": args, "expected": ex["ref"](args), "label": label})
    else:
        misses = 0
        for code, expected, call, label in ex["gen"](rng):
            if len(tests) >= TEST_COUNT or misses > 500:
                break
            if code in seen:
                misses += 1
                continue
            seen.add(code)
            tests.append({"code": code, "expected": expected, "call": call, "label": label})
    return tests


def example_args(name, examples):
    """Arguments des exemples du sujet : ./prog "a b" c -> ["a b", "c"]."""
    import shlex
    out = []
    for e in examples:
        text = e.get("input", "")
        if not text.startswith("./"):
            continue
        try:
            parts = shlex.split(text)
        except ValueError:
            continue
        if parts and parts[0] == f"./{name}":
            out.append(parts[1:])
    return out


def harness_source(name, tests):
    ex = c_tests.EXERCISES[name]
    cases = "\n".join(f"\tcase {i}: {{ {t['code']} }} break;" for i, t in enumerate(tests))
    return ("#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n"
            f"{ex['prelude']}\n\nint main(int ac, char **av)\n{{\n\tif (ac < 2) return 1;\n"
            f"\tswitch (atoi(av[1]))\n\t{{\n{cases}\n\t}}\n\tfflush(stdout);\n\treturn 0;\n}}\n")


def shell_quote(arg):
    if arg and re.fullmatch(r"[A-Za-z0-9_./=+:%,@-]+", arg):
        return arg
    return '"' + arg.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("\t", "\\t").replace("\n", "\\n") + '"'


def cat_e(text, limit=12):
    """Affichage façon cat -e : $ en fin de ligne."""
    if text == "":
        return ["(rien)"]
    lines = text.split("\n")
    shown = [line + "$" for line in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
    if len(shown) > limit:
        shown = shown[:limit] + [f"… ({len(shown)} lignes)"]
    return shown


def first_lines(text, n=10):
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return lines[:n] + ([f"… ({len(lines)} lignes)"] if len(lines) > n else [])


def grade(ui, root, name, seed):
    """Corrige exam/<exo>/code/. ui = module app (couleurs, textes, verdict)."""
    T = ui.T
    info = ui.SUBJECTS[name]
    code_dir = root / name / "code"
    print()
    print(f"{ui.GREY}{Path(root.name) / name / 'code'}{ui.RESET}")

    if shutil.which(CC) is None:
        print(f"{ui.RED}✗ {T['no_cc'].format(cc=CC)}{ui.RESET}")
        ui.verdict(False, T["no_cc"].format(cc=CC))
        return False

    sources = sorted(code_dir.glob("*.c")) if code_dir.is_dir() else []
    expected_file = info["file"] if "*" not in info["file"] else None
    if not sources or (expected_file and not (code_dir / expected_file).is_file()):
        print(f"{ui.RED}✗ {T['file_missing']}{ui.RESET}")
        ui.verdict(False, T["hand_in_at"].format(p=code_dir / (expected_file or "*.c")))
        return False

    ex = c_tests.EXERCISES[name]
    tmp = Path(tempfile.mkdtemp(prefix="examshell-"))
    try:
        inc = tmp / "include"
        inc.mkdir()
        for header, content in c_tests.HEADERS.items():
            (inc / header).write_text(content)
        includes = ["-I", str(inc), "-I", str(code_dir)] if ex.get("include_first") else ["-I", str(code_dir), "-I", str(inc)]

        # 1. Compilation, sans sanitizer, pour vérifier les warnings et les symboles.
        objects = []
        for src in sources:
            obj = tmp / (src.stem + ".o")
            r = subprocess.run([CC, *STD, *warn_flags(), "-fno-builtin", *includes, "-c", str(src), "-o", str(obj)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(f"{ui.RED}✗ {T['compile_error'].format(f=src.name)}{ui.RESET}")
                for line in first_lines(r.stderr):
                    print(f"  {ui.GREY}{line}{ui.RESET}")
                ui.verdict(False, T["compile_verdict"])
                return False
            objects.append(obj)

        # 2. Fonctions autorisées.
        defined, undefined = symbols(objects)
        allowed = allowed_functions(info["description"]["en"])
        banned = sorted((undefined - defined - allowed - COMPILER_SYMBOLS)
                        | (written_libc_calls(sources) - defined - allowed))
        if banned:
            for sym in banned:
                print(f"{ui.RED}✗ {T['forbidden_c'].format(f=sym)}{ui.RESET}")
            ui.verdict(False, T["forbidden_c_verdict"].format(a=", ".join(sorted(allowed)) or "None"))
            return False

        # 3. Binaire de test.
        tests = build_tests(name, seed, example_args(name, info.get("examples", [])))
        san = asan_flags()
        link_objects = []
        for src in sources:
            obj = tmp / (src.stem + ".run.o")
            subprocess.run([CC, *STD, *san, *includes, "-c", str(src), "-o", str(obj)], capture_output=True)
            link_objects.append(obj)
        if ex["kind"] == "function":
            harness = tmp / "examshell_main.c"
            harness.write_text(harness_source(name, tests))
            hobj = tmp / "examshell_main.o"
            r = subprocess.run([CC, *STD, *san, "-w", "-I", str(inc), "-c", str(harness), "-o", str(hobj)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(f"{ui.RED}✗ {T['harness_error']}{ui.RESET}")
                for line in first_lines(r.stderr):
                    print(f"  {ui.GREY}{line}{ui.RESET}")
                ui.verdict(False, T["harness_error"])
                return False
            link_objects.append(hobj)
        binary = tmp / name
        r = subprocess.run([CC, *san, *map(str, link_objects), "-o", str(binary)], capture_output=True, text=True)
        if r.returncode != 0:
            print(f"{ui.RED}✗ {T['link_error']}{ui.RESET}")
            for line in first_lines(r.stderr):
                print(f"  {ui.GREY}{line}{ui.RESET}")
            ui.verdict(False, T["link_verdict"])
            return False

        # 4. Tests.
        env = dict(os.environ, ASAN_OPTIONS=f"detect_leaks=0:exitcode={ASAN_EXIT}:abort_on_error=0:print_legend=0")
        print(f"{T['tests']}  ", end="", flush=True)
        start = time.perf_counter()
        failure, passed = None, 0
        for i, test in enumerate(tests):
            cmd = [str(binary), *test["args"]] if ex["kind"] == "program" else [str(binary), str(i)]
            try:
                r = subprocess.run(cmd, capture_output=True, timeout=TIMEOUT, env=env, cwd=tmp)
                problem = None
                if r.returncode == ASAN_EXIT or b"ERROR: AddressSanitizer" in r.stderr:
                    m = re.search(rb"ERROR: AddressSanitizer: ([\w-]+)", r.stderr)
                    problem = "AddressSanitizer: " + (m.group(1).decode() if m else "error")
                elif r.returncode < 0:
                    problem = SIGNALS.get(-r.returncode, f"signal {-r.returncode}")
                got = r.stdout.decode("latin-1")
            except subprocess.TimeoutExpired:
                problem, got = T["timeout"].format(s=f"{TIMEOUT:g}"), ""
            if problem is None and got == test["expected"]:
                passed += 1
                print(f"{ui.GREEN}●{ui.RESET}", end="", flush=True)
                continue
            failure = (i + 1, test, problem, got)
            print(f"{ui.RED}●{ui.RESET}", end="", flush=True)
            break
        elapsed = time.perf_counter() - start
        remaining = len(tests) - passed - (1 if failure else 0)
        print(f"{ui.GREY}{'●' * remaining}{ui.RESET}  {passed}/{len(tests)}")
        seconds = f"{elapsed:.2f} s"
        if failure is None:
            note = "" if san else f" · {T['no_asan']}"
            ui.verdict(True, f"{T['n_tests'].format(p=passed, n=len(tests))} · {seconds}{note}")
            return True

        index, test, problem, got = failure
        call = f"./{name} " + " ".join(shell_quote(a) for a in test["args"]) if ex["kind"] == "program" else test["call"]
        label = T["labels"].get(test["label"], test["label"])
        width = max(len(T["call"]), len(T["expected"]), len(T["got"])) + 1
        pad = " " * width
        print()
        print(f"{ui.RED}{ui.BOLD}✗ {T['test']} {index} — {label}{ui.RESET}")
        print(f"{ui.GREY}{T['call']:<{width}}{ui.RESET}{ui.short(call.rstrip())}")
        for j, line in enumerate(cat_e(test["expected"])):
            print(f"{ui.GREY}{(T['expected'] if j == 0 else ''):<{width}}{ui.RESET}{ui.short(line)}")
        got_lines = cat_e(got) if got or not problem else []
        if problem:
            got_lines = got_lines + [problem]
        for j, line in enumerate(got_lines):
            print(f"{ui.GREY}{(T['got'] if j == 0 else ''):<{width}}{ui.RESET}{ui.RED}{ui.short(line)}{ui.RESET}")
        print(f"{ui.GREY}{pad}(cat -e){ui.RESET}")
        print()
        ui.verdict(False, f"{T['fail_detail'].format(p=passed, r=remaining)} · {seconds}")
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
