"""Rang 02 (C) : références en Python et générateurs de tests.

SPOILERS : ce fichier contient une solution pour chaque exo. Ne pas ouvrir.

Deux types d'exos :
- programme : un test = une liste d'arguments ; la référence renvoie la sortie
  attendue (stdout exact).
- fonction : un test = un bloc de code C appelé depuis un main de test ; la
  référence renvoie ce que ce bloc doit afficher.

Les générateurs ne produisent que des entrées dont la sortie ne dépend pas
d'une convention que le sujet laisse floue.
"""
import string

EXERCISES = {}
WS = " \t"


def program(name):
    def deco(fn):
        ref, gen = fn()
        EXERCISES[name] = {"kind": "program", "ref": ref, "gen": gen}
        return fn
    return deco


def function(name, prelude, include_first=False):
    """prelude : code C en tête du main de test (structures, prototype, helpers)."""
    def deco(gen):
        EXERCISES[name] = {"kind": "function", "gen": gen, "prelude": prelude, "include_first": include_first}
        return gen
    return deco


# --------------------------------------------------------------------------
# Outils
# --------------------------------------------------------------------------

def c_str(s):
    """Littéral C pour une chaîne ASCII."""
    out = []
    for ch in s:
        if ch in '"\\':
            out.append("\\" + ch)
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\v":
            out.append("\\v")
        elif ch == "\f":
            out.append("\\f")
        elif ch == "\r":
            out.append("\\r")
        elif 32 <= ord(ch) < 127:
            out.append(ch)
        else:
            out.append("\\%03o" % ord(ch))
    return '"' + "".join(out) + '"'


def show(s):
    """Doit afficher exactement comme ps() en C."""
    if s is None:
        return "NULL"
    out = ['"']
    for ch in s:
        c = ord(ch)
        if ch in '"\\':
            out.append("\\" + ch)
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif c < 32 or c > 126:
            out.append("\\x%02x" % c)
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


PS = r'''
static void ps(const char *s)
{
	if (!s) { printf("NULL"); return; }
	putchar('"');
	for (; *s; s++)
	{
		unsigned char c = (unsigned char)*s;
		if (c == '"' || c == '\\') printf("\\%c", c);
		else if (c == '\n') printf("\\n");
		else if (c == '\t') printf("\\t");
		else if (c < 32 || c > 126) printf("\\x%02x", c);
		else putchar(c);
	}
	putchar('"');
}
'''

LIST_STRUCT = r'''
typedef struct s_list
{
	struct s_list	*next;
	void			*data;
}	t_list;

static t_list *mk(char **items, int n)
{
	t_list *head = NULL, **tail = &head;
	for (int i = 0; i < n; i++)
	{
		t_list *node = malloc(sizeof(t_list));
		node->data = items[i];
		node->next = NULL;
		*tail = node;
		tail = &node->next;
	}
	return head;
}
'''


def words(s, seps=WS):
    out, cur = [], ""
    for ch in s:
        if ch in seps:
            if cur:
                out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def rand_text(rng, alphabet, lo, hi):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(lo, hi)))


def spaced_words(rng, nwords, word_alpha=string.ascii_letters + string.digits + ".,!?'*-",
                 gaps=(" ", "  ", "\t", " \t ", "     ")):
    """Phrase avec des séparateurs variés, y compris au début et à la fin."""
    parts = [rng.choice(["", "", " ", "\t", "   "])]
    for i in range(nwords):
        if i:
            parts.append(rng.choice(gaps))
        parts.append(rand_text(rng, word_alpha, 1, 8))
    parts.append(rng.choice(["", "", " ", "\t", "  "]))
    return "".join(parts)


PRINTABLE = string.ascii_letters + string.digits + " .,;:!?'-_*()[]{}@#&+=/"


def is_letter(c):
    return "a" <= c <= "z" or "A" <= c <= "Z"


def c_div(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


# ==========================================================================
# Niveau 1
# ==========================================================================

@program("first_word")
def _():
    def ref(a):
        if len(a) != 1:
            return "\n"
        w = words(a[0])
        return (w[0] if w else "") + "\n"

    def gen(rng):
        for a in [[], [""], ["   "], ["\t\t"], ["a"], ["a", "b"], [" \tword\t "], ["x y z"], ["tab\tsep"]]:
            yield a, "cas limite"
        while True:
            yield [spaced_words(rng, rng.randint(1, 5))], "aléatoire"
    return ref, gen


@program("fizzbuzz")
def _():
    def ref(a):
        out = []
        for i in range(1, 101):
            out.append("fizzbuzz" if i % 15 == 0 else "fizz" if i % 3 == 0 else "buzz" if i % 5 == 0 else str(i))
        return "\n".join(out) + "\n"

    def gen(rng):
        yield [], "sortie complète"
    return ref, gen


@program("repeat_alpha")
def _():
    def ref(a):
        if len(a) != 1:
            return "\n"
        out = []
        for c in a[0]:
            if "a" <= c <= "z":
                out.append(c * (ord(c) - 96))
            elif "A" <= c <= "Z":
                out.append(c * (ord(c) - 64))
            else:
                out.append(c)
        return "".join(out) + "\n"

    def gen(rng):
        for a in [[], [""], ["z"], ["Z"], ["az AZ"], ["a", "b"], ["123 !?"], ["@[`{"]]:
            yield a, "cas limite"
        while True:
            yield [rand_text(rng, PRINTABLE, 1, 14)], "aléatoire"
    return ref, gen


@program("rev_print")
def _():
    def ref(a):
        return (a[0][::-1] if len(a) == 1 else "") + "\n"

    def gen(rng):
        for a in [[], [""], ["a"], ["ab"], ["a", "b"], [" \t "]]:
            yield a, "cas limite"
        while True:
            yield [rand_text(rng, PRINTABLE, 1, 20)], "aléatoire"
    return ref, gen


def _rot(c, k):
    if "a" <= c <= "z":
        return chr((ord(c) - 97 + k) % 26 + 97)
    if "A" <= c <= "Z":
        return chr((ord(c) - 65 + k) % 26 + 65)
    return c


@program("rot_13")
def _():
    def ref(a):
        return ("".join(_rot(c, 13) for c in a[0]) if len(a) == 1 else "") + "\n"

    def gen(rng):
        for a in [[], [""], ["az AZ mn MN"], ["a", "b"], ["@[`{"], ["0123456789"]]:
            yield a, "cas limite"
        while True:
            yield [rand_text(rng, PRINTABLE, 1, 20)], "aléatoire"
    return ref, gen


@program("rotone")
def _():
    def ref(a):
        return ("".join(_rot(c, 1) for c in a[0]) if len(a) == 1 else "") + "\n"

    def gen(rng):
        for a in [[], [""], ["zZ aA"], ["a", "b"], ["@[`{"]]:
            yield a, "cas limite"
        while True:
            yield [rand_text(rng, PRINTABLE, 1, 20)], "aléatoire"
    return ref, gen


@program("search_and_replace")
def _():
    def ref(a):
        if len(a) != 3 or len(a[1]) != 1 or len(a[2]) != 1:
            return "\n"
        return a[0].replace(a[1], a[2]) + "\n"

    def gen(rng):
        for a in [[], ["a"], ["a", "b"], ["abc", "a", "b", "c"], ["zaz", "art", "zul"], ["aaa", "a", "a"],
                  ["", "a", "b"], ["abc", "z", "y"], ["a b", " ", "_"]]:
            yield a, "cas limite"
        while True:
            s = rand_text(rng, "abcde XYZ", 1, 16)
            yield [s, rng.choice("abcdeX "), rng.choice("vwxyz_")], "aléatoire"
    return ref, gen


@program("ulstr")
def _():
    def ref(a):
        return (a[0].swapcase() if len(a) == 1 else "") + "\n"

    def gen(rng):
        for a in [[], [""], ["a", "b"], ["@[`{"], ["MiXeD 42"]]:
            yield a, "cas limite"
        while True:
            yield [rand_text(rng, PRINTABLE, 1, 20)], "aléatoire"
    return ref, gen


# ==========================================================================
# Niveau 2 : programmes
# ==========================================================================

@program("alpha_mirror")
def _():
    def mirror(c):
        if "a" <= c <= "z":
            return chr(219 - ord(c))
        if "A" <= c <= "Z":
            return chr(155 - ord(c))
        return c

    def ref(a):
        return ("".join(mirror(c) for c in a[0]) if len(a) == 1 else "") + "\n"

    def gen(rng):
        for a in [[], [""], ["a", "b"], ["azAZmnMN"], ["@[`{ 42"]]:
            yield a, "cas limite"
        while True:
            yield [rand_text(rng, PRINTABLE, 1, 20)], "aléatoire"
    return ref, gen


@program("camel_to_snake")
def _():
    def ref(a):
        if len(a) != 1:
            return "\n"
        return "".join("_" + c.lower() if "A" <= c <= "Z" else c for c in a[0]) + "\n"

    def camel(rng):
        ws = [rand_text(rng, string.ascii_lowercase, 1, 6) for _ in range(rng.randint(1, 5))]
        return ws[0] + "".join(w.capitalize() for w in ws[1:])

    def gen(rng):
        for a in [[], ["a"], ["word"], ["aB"], ["aBC"], ["oneTwoThree"], ["a", "b"]]:
            yield a, "cas limite"
        while True:
            yield [camel(rng)], "aléatoire"
    return ref, gen


@program("do_op")
def _():
    def ref(a):
        if len(a) != 3:
            return "\n"
        x, op, y = int(a[0]), a[1], int(a[2])
        r = {"+": lambda: x + y, "-": lambda: x - y, "*": lambda: x * y,
             "/": lambda: c_div(x, y), "%": lambda: x - y * c_div(x, y)}[op]()
        return f"{r}\n"

    def gen(rng):
        for a in [[], ["1", "+"], ["1", "+", "2", "3"], ["0", "*", "0"], ["-7", "/", "2"], ["-7", "%", "2"],
                  ["7", "%", "-2"], ["2147483647", "-", "0"], ["-2147483647", "-", "1"], ["0", "+", "-0"]]:
            yield a, "cas limite"
        while True:
            op = rng.choice("+-*/%")
            x = rng.randint(-100000, 100000)
            y = rng.randint(-1000, 1000) if op != "*" else rng.randint(-1000, 1000)
            if op in "/%" and y == 0:
                continue
            yield [str(x), op, str(y)], "aléatoire"
    return ref, gen


@program("c_inter")
def _():
    def ref(a):
        if len(a) != 2:
            return "\n"
        out = ""
        for c in a[0]:
            if c in a[1] and c not in out:
                out += c
        return out + "\n"

    def gen(rng):
        for a in [[], ["a"], ["", "abc"], ["abc", ""], ["aaa", "a"], ["a", "b", "c"], ["a b", " "]]:
            yield a, "cas limite"
        while True:
            yield [rand_text(rng, "abcdefg 12", 0, 12), rand_text(rng, "abcdefg 12", 0, 12)], "aléatoire"
    return ref, gen


@program("last_word")
def _():
    def ref(a):
        if len(a) != 1:
            return "\n"
        w = words(a[0])
        return (w[-1] if w else "") + "\n"

    def gen(rng):
        for a in [[], [""], ["   "], ["a"], ["a", "b"], ["word\t"], ["x y z  "], ["\t\tend"]]:
            yield a, "cas limite"
        while True:
            yield [spaced_words(rng, rng.randint(1, 5))], "aléatoire"
    return ref, gen


@program("snake_to_camel")
def _():
    def ref(a):
        if len(a) != 1:
            return "\n"
        out, up = [], False
        for c in a[0]:
            if c == "_":
                up = True
            else:
                out.append(c.upper() if up else c)
                up = False
        return "".join(out) + "\n"

    def gen(rng):
        for a in [[], ["a"], ["word"], ["a_b"], ["one_two_three"], ["a", "b"]]:
            yield a, "cas limite"
        while True:
            yield ["_".join(rand_text(rng, string.ascii_lowercase, 1, 6) for _ in range(rng.randint(1, 5)))], "aléatoire"
    return ref, gen


@program("union")
def _():
    def ref(a):
        if len(a) != 2:
            return "\n"
        out = ""
        for c in a[0] + a[1]:
            if c not in out:
                out += c
        return out + "\n"

    def gen(rng):
        for a in [[], ["a"], ["", ""], ["", "abc"], ["aaa", "aaa"], ["a", "b", "c"]]:
            yield a, "cas limite"
        while True:
            yield [rand_text(rng, "abcdefg 12", 0, 12), rand_text(rng, "abcdefg 12", 0, 12)], "aléatoire"
    return ref, gen


def _subseq(small, big):
    i = 0
    for c in big:
        if i < len(small) and small[i] == c:
            i += 1
    return i == len(small)


@program("wdmatch")
def _():
    def ref(a):
        if len(a) != 2:
            return "\n"
        return (a[0] if _subseq(a[0], a[1]) else "") + "\n"

    def gen(rng):
        for a in [[], ["a"], ["a", "a"], ["aa", "a"], ["ab", "ba"], ["abc", "aabbcc"], ["a", "b", "c"]]:
            yield a, "cas limite"
        while True:
            big = rand_text(rng, "abcde ", 1, 16)
            small = "".join(c for c in big if rng.random() < 0.4) if rng.random() < 0.6 else rand_text(rng, "abcde", 1, 5)
            if not small:
                continue
            yield [small, big], "aléatoire"
    return ref, gen


# ==========================================================================
# Niveau 3 : programmes
# ==========================================================================

def _primes_sum(n):
    return sum(p for p in range(2, n + 1) if all(p % d for d in range(2, int(p ** 0.5) + 1)))


@program("add_prime_sum")
def _():
    def ref(a):
        if len(a) != 1:
            return "0\n"
        n = int(a[0])
        return f"{_primes_sum(n) if n > 0 else 0}\n"

    def gen(rng):
        for a in [[], ["1", "2"], ["0"], ["1"], ["2"], ["3"], ["-5"], ["100"], ["2000"]]:
            yield a, "cas limite"
        while True:
            yield [str(rng.randint(1, 1500))], "aléatoire"
    return ref, gen


@program("epur_str")
def _():
    def ref(a):
        return (" ".join(words(a[0])) if len(a) == 1 else "") + "\n"

    def gen(rng):
        for a in [[], [""], ["   "], ["\t \t"], ["a"], ["a", "b"], ["  a  "], ["a\tb"]]:
            yield a, "cas limite"
        while True:
            yield [spaced_words(rng, rng.randint(1, 6))], "aléatoire"
    return ref, gen


@program("expand_str")
def _():
    def ref(a):
        return ("   ".join(words(a[0])) if len(a) == 1 else "") + "\n"

    def gen(rng):
        for a in [[], [""], ["   "], ["a"], ["a", "b"], ["  a  "], ["a\tb"]]:
            yield a, "cas limite"
        while True:
            yield [spaced_words(rng, rng.randint(1, 6))], "aléatoire"
    return ref, gen


@program("c_hidenp")
def _():
    def ref(a):
        if len(a) != 2:
            return "\n"
        return ("1" if _subseq(a[0], a[1]) else "0") + "\n"

    def gen(rng):
        for a in [[], ["a"], ["", ""], ["", "abc"], ["a", ""], ["abc", "abc"], ["abc", "cba"], ["aa", "a"]]:
            yield a, "cas limite"
        while True:
            big = rand_text(rng, "abcd;.", 0, 14)
            small = "".join(c for c in big if rng.random() < 0.4) if rng.random() < 0.5 else rand_text(rng, "abcd", 1, 5)
            yield [small, big], "aléatoire"
    return ref, gen


@program("paramsum")
def _():
    def ref(a):
        return f"{len(a)}\n"

    def gen(rng):
        for n in [0, 1, 2, 9, 10, 11, 42, 100]:
            yield [str(i) for i in range(n)], "cas limite"
        while True:
            yield [rand_text(rng, "ab1 ", 0, 3) for _ in range(rng.randint(0, 30))], "aléatoire"
    return ref, gen


@program("pgcd")
def _():
    from math import gcd

    def ref(a):
        if len(a) != 2:
            return "\n"
        return f"{gcd(int(a[0]), int(a[1]))}\n"

    def gen(rng):
        for a in [[], ["1"], ["1", "2", "3"], ["1", "1"], ["7", "7"], ["2147483647", "1"], ["2147483646", "1073741823"],
                  ["1", "2147483647"]]:
            yield a, "cas limite"
        while True:
            k = rng.randint(1, 50)
            yield [str(k * rng.randint(1, 20000)), str(k * rng.randint(1, 20000))], "aléatoire"
    return ref, gen


@program("print_hex")
def _():
    def ref(a):
        return (format(int(a[0]), "x") if len(a) == 1 else "") + "\n"

    def gen(rng):
        for a in [[], ["1", "2"], ["0"], ["1"], ["15"], ["16"], ["255"], ["256"], ["2147483647"]]:
            yield a, "cas limite"
        while True:
            yield [str(rng.randint(0, 2 ** rng.randint(4, 31) - 1))], "aléatoire"
    return ref, gen


@program("rstr_capitalizer")
def _():
    def one(s):
        out = []
        for i, c in enumerate(s):
            if is_letter(c):
                nxt = s[i + 1] if i + 1 < len(s) else ""
                out.append(c.upper() if nxt in ("", " ", "\t") else c.lower())
            else:
                out.append(c)
        return "".join(out) + "\n"

    def ref(a):
        return "\n" if not a else "".join(one(s) for s in a)

    def gen(rng):
        for a in [[], [""], ["a"], ["A b C"], ["ab1"], ["word.", "x"], ["  aB  Cd  "], ["\tx\ty\t"]]:
            yield a, "cas limite"
        while True:
            yield [spaced_words(rng, rng.randint(1, 5)) for _ in range(rng.randint(1, 3))], "aléatoire"
    return ref, gen


@program("str_capitalizer")
def _():
    def one(s):
        out = []
        for i, c in enumerate(s):
            if is_letter(c):
                prev = s[i - 1] if i else ""
                out.append(c.upper() if prev in ("", " ", "\t") else c.lower())
            else:
                out.append(c)
        return "".join(out) + "\n"

    def ref(a):
        return "\n" if not a else "".join(one(s) for s in a)

    def gen(rng):
        for a in [[], [""], ["a"], ["A b C"], ["1ab"], ["__x", "y"], ["  aB  Cd  "], ["\tx\ty\t"]]:
            yield a, "cas limite"
        while True:
            yield [spaced_words(rng, rng.randint(1, 5)) for _ in range(rng.randint(1, 3))], "aléatoire"
    return ref, gen


@program("tab_mult")
def _():
    def ref(a):
        if len(a) != 1:
            return "\n"
        n = int(a[0])
        return "".join(f"{i} x {n} = {i * n}\n" for i in range(1, 10))

    def gen(rng):
        for a in [[], ["1"], ["9"], ["10"], ["238609294"]]:
            yield a, "cas limite"
        while True:
            yield [str(rng.randint(1, 10 ** rng.randint(1, 8)))], "aléatoire"
    return ref, gen


# ==========================================================================
# Niveau 4 : programmes
# ==========================================================================

@program("fprime")
def _():
    def ref(a):
        if len(a) != 1:
            return "\n"
        n = int(a[0])
        if n == 1:
            return "1\n"
        fs, d = [], 2
        while d * d <= n:
            while n % d == 0:
                fs.append(d)
                n //= d
            d += 1
        if n > 1:
            fs.append(n)
        return "*".join(map(str, fs)) + "\n"

    def gen(rng):
        for a in [[], ["1", "2"], ["1"], ["2"], ["4"], ["97"], ["1024"], ["9539"], ["2147483646"], ["10000019"]]:
            yield a, "cas limite"
        while True:
            yield [str(rng.randint(2, 10 ** rng.randint(2, 6)))], "aléatoire"
    return ref, gen


@program("options")
def _():
    usage = "options: abcdefghijklmnopqrstuvwxyz\n"

    def ref(a):
        if not a:
            return usage
        bits = 0
        for arg in a:
            for c in arg[1:]:
                if c == "h":
                    return usage
                if not "a" <= c <= "z":
                    return "Invalid Option\n"
                bits |= 1 << (ord(c) - 97)
        b = format(bits, "032b")
        return " ".join(b[i:i + 8] for i in range(0, 32, 8)) + "\n"

    def opt(rng, alphabet):
        return "-" + rand_text(rng, alphabet, 1, 5)

    no_h = "abcdefgijklmnopqrstuvwxyz"

    def gen(rng):
        for a in [[], ["-a"], ["-z"], ["-h"], ["-abc", "-ijk"], ["-abc", "-hijk"], ["-%"], ["-A"], ["-a", "-a"],
                  ["-zyx"], ["-abcdefgijklmnopqrstuvwxyz"]]:
            yield a, "cas limite"
        while True:
            roll = rng.random()
            args = [opt(rng, no_h) for _ in range(rng.randint(1, 4))]
            if roll < 0.15:
                args.insert(rng.randrange(len(args) + 1), opt(rng, "h") if rng.random() < 0.5 else "-a" + "h")
            elif roll < 0.3:
                bad = "-" + rand_text(rng, no_h, 0, 2) + rng.choice("ABZ%1!") + rand_text(rng, no_h, 0, 2)
                args.insert(rng.randrange(len(args) + 1), bad)
            yield args, "aléatoire"
    return ref, gen


@program("rev_wstr")
def _():
    def ref(a):
        return (" ".join(reversed(a[0].split(" "))) if len(a) == 1 else "") + "\n"

    def gen(rng):
        for a in [[], ["a"], ["a b"], ["a", "b"], ["abcdefghijklm"]]:
            yield a, "cas limite"
        while True:
            yield [" ".join(rand_text(rng, string.ascii_letters + "!?.'", 1, 7) for _ in range(rng.randint(1, 7)))], "aléatoire"
    return ref, gen


@program("rostring")
def _():
    def ref(a):
        if not a:
            return "\n"
        w = words(a[0])
        return " ".join(w[1:] + w[:1]) + "\n"

    def gen(rng):
        for a in [[], ["a"], ["abc   "], ["   abc"], ["a b"], ["first", "2", "3"], ["\ta\tb\t"]]:
            yield a, "cas limite"
        while True:
            yield [spaced_words(rng, rng.randint(1, 6))], "aléatoire"
    return ref, gen


# ==========================================================================
# Fonctions
# ==========================================================================
# Chaque générateur produit (code C, sortie attendue, appel affiché).

STRINGS_FIXED = ["", "a", "hello", "Hello World", "  spaces  ", "tab\there", "line\nbreak", "42", "!@#$%^&*()",
                 "abcdefghijklmnopqrstuvwxyz", "x" * 200]


def rand_strings(rng):
    while True:
        yield rand_text(rng, PRINTABLE + "\t", 0, 30)


@function("ft_putstr", "void ft_putstr(char *str);")
def _(rng):
    for s in STRINGS_FIXED:
        yield f"fflush(stdout); ft_putstr({c_str(s)});", s, f"ft_putstr({c_str(s)})", "cas limite"
    for s in rand_strings(rng):
        yield f"fflush(stdout); ft_putstr({c_str(s)});", s, f"ft_putstr({c_str(s)})", "aléatoire"


@function("ft_strcpy", "char *ft_strcpy(char *s1, char *s2);" + PS)
def _(rng):
    def case(s):
        code = (f"char d[512]; memset(d, 'X', 511); d[511] = 0; char *r = ft_strcpy(d, {c_str(s)}); "
                f"ps(d); printf(\" %s\\n\", r == d ? \"ok\" : \"bad return\");")
        return code, show(s) + " ok\n", f"ft_strcpy(dst, {c_str(s)})"
    for s in STRINGS_FIXED:
        yield (*case(s), "cas limite")
    for s in rand_strings(rng):
        yield (*case(s), "aléatoire")


@function("ft_strlen", "int ft_strlen(char *str);")
def _(rng):
    for s in STRINGS_FIXED + ["y" * 10000]:
        yield f"printf(\"%d\\n\", ft_strlen({c_str(s)}));", f"{len(s)}\n", f"ft_strlen({c_str(s[:40])}{'…' if len(s) > 40 else ''})", "cas limite"
    for s in rand_strings(rng):
        yield f"printf(\"%d\\n\", ft_strlen({c_str(s)}));", f"{len(s)}\n", f"ft_strlen({c_str(s)})", "aléatoire"


@function("ft_swap", "void ft_swap(int *a, int *b);")
def _(rng):
    fixed = [(0, 0), (1, 2), (-1, 1), (2147483647, -2147483647), (42, 42)]
    def case(a, b):
        return (f"int a = {a}, b = {b}; ft_swap(&a, &b); printf(\"%d %d\\n\", a, b);", f"{b} {a}\n",
                f"a = {a}, b = {b}; ft_swap(&a, &b)")
    for a, b in fixed:
        yield (*case(a, b), "cas limite")
    while True:
        yield (*case(rng.randint(-10 ** 6, 10 ** 6), rng.randint(-10 ** 6, 10 ** 6)), "aléatoire")


def py_atoi(s):
    i = 0
    while i < len(s) and s[i] in " \t\n\v\f\r":
        i += 1
    sign = 1
    if i < len(s) and s[i] in "+-":
        sign = -1 if s[i] == "-" else 1
        i += 1
    n = 0
    while i < len(s) and s[i].isdigit():
        n = n * 10 + int(s[i])
        i += 1
    return sign * n


@function("ft_atoi", "int ft_atoi(const char *str);")
def _(rng):
    fixed = ["0", "42", "-42", "+42", "   42", "\t\n\v\f\r 42", "42abc", "abc", "", "-", "+", "  -0",
             "2147483647", "-2147483648", "0000123", "12 34", "-+42"[1:], " +7x"]
    for s in fixed:
        yield f"printf(\"%d\\n\", ft_atoi({c_str(s)}));", f"{py_atoi(s)}\n", f"ft_atoi({c_str(s)})", "cas limite"
    while True:
        s = rng.choice(["", " ", "\t", "  \n"]) + rng.choice(["", "-", "+"]) + str(rng.randint(0, 2147483647)) + rng.choice(["", "", "abc", " 9"])
        yield f"printf(\"%d\\n\", ft_atoi({c_str(s)}));", f"{py_atoi(s)}\n", f"ft_atoi({c_str(s)})", "aléatoire"


@function("ft_strcmp", "int ft_strcmp(char *s1, char *s2);")
def _(rng):
    def case(a, b):
        expected = (a > b) - (a < b)
        return (f"int r = ft_strcmp({c_str(a)}, {c_str(b)}); printf(\"%d\\n\", (r > 0) - (r < 0));",
                f"{expected}\n", f"ft_strcmp({c_str(a)}, {c_str(b)})  (signe)")
    for a, b in [("", ""), ("a", ""), ("", "a"), ("abc", "abc"), ("abc", "abd"), ("abd", "abc"), ("ab", "abc"),
                 ("abc", "ab"), ("A", "a"), ("Hello", "Hello!")]:
        yield (*case(a, b), "cas limite")
    while True:
        a = rand_text(rng, "abc", 0, 5)
        b = a[:rng.randint(0, len(a))] + rand_text(rng, "abc", 0, 3) if rng.random() < 0.7 else rand_text(rng, "abc", 0, 5)
        yield (*case(a, b), "aléatoire")


def _span(s, chars, accept):
    n = 0
    for c in s:
        if (c in chars) != accept:
            break
        n += 1
    return n


@function("ft_strcspn", "#include <stddef.h>\nsize_t ft_strcspn(const char *s, const char *reject);")
def _(rng):
    def case(s, r):
        return (f"printf(\"%zu\\n\", ft_strcspn({c_str(s)}, {c_str(r)}));", f"{_span(s, r, False)}\n",
                f"ft_strcspn({c_str(s)}, {c_str(r)})")
    for s, r in [("", ""), ("abc", ""), ("", "abc"), ("abc", "c"), ("abc", "a"), ("abc", "xyz"), ("hello world", " ")]:
        yield (*case(s, r), "cas limite")
    while True:
        yield (*case(rand_text(rng, "abcdef ", 0, 12), rand_text(rng, "aeiz ", 0, 3)), "aléatoire")


@function("ft_strspn", "#include <stddef.h>\nsize_t ft_strspn(const char *s, const char *accept);")
def _(rng):
    def case(s, a):
        return (f"printf(\"%zu\\n\", ft_strspn({c_str(s)}, {c_str(a)}));", f"{_span(s, a, True)}\n",
                f"ft_strspn({c_str(s)}, {c_str(a)})")
    for s, a in [("", ""), ("abc", ""), ("", "abc"), ("abc", "abc"), ("aaab", "a"), ("abc", "xyz"), ("  x", " ")]:
        yield (*case(s, a), "cas limite")
    while True:
        yield (*case(rand_text(rng, "abcd ", 0, 12), rand_text(rng, "abc", 0, 3)), "aléatoire")


@function("ft_strdup", "char *ft_strdup(char *src);" + PS)
def _(rng):
    def case(s):
        return (f"char *src = {c_str(s)}; char *r = ft_strdup(src); ps(r); printf(\" %s\\n\", r != src ? \"ok\" : \"same pointer\");",
                show(s) + " ok\n", f"ft_strdup({c_str(s)})")
    for s in STRINGS_FIXED:
        yield (*case(s), "cas limite")
    for s in rand_strings(rng):
        yield (*case(s), "aléatoire")


@function("ft_strpbrk", "char *ft_strpbrk(const char *s1, const char *s2);")
def _(rng):
    def case(s, a):
        idx = next((i for i, c in enumerate(s) if c in a), None)
        code = (f"const char *s = {c_str(s)}; char *r = ft_strpbrk(s, {c_str(a)}); "
                f"if (!r) printf(\"NULL\\n\"); else printf(\"s + %ld\\n\", (long)(r - s));")
        return code, ("NULL\n" if idx is None else f"s + {idx}\n"), f"ft_strpbrk({c_str(s)}, {c_str(a)})"
    for s, a in [("", ""), ("abc", ""), ("", "abc"), ("abc", "c"), ("abc", "cba"), ("abc", "xyz"), ("a b", " ")]:
        yield (*case(s, a), "cas limite")
    while True:
        yield (*case(rand_text(rng, "abcdef ", 0, 12), rand_text(rng, "aeiz ", 0, 3)), "aléatoire")


@function("ft_strrev", "char *ft_strrev(char *str);" + PS)
def _(rng):
    def case(s):
        return (f"char b[512]; strcpy(b, {c_str(s)}); char *r = ft_strrev(b); ps(b); printf(\" %s\\n\", r == b ? \"ok\" : \"bad return\");",
                show(s[::-1]) + " ok\n", f"ft_strrev({c_str(s)})")
    for s in ["", "a", "ab", "abc", "abcd", "racecar", "  x  "]:
        yield (*case(s), "cas limite")
    while True:
        yield (*case(rand_text(rng, PRINTABLE, 0, 30)), "aléatoire")


@function("is_power_of_2", "int is_power_of_2(unsigned int n);")
def _(rng):
    def case(n):
        expected = 1 if n and not (n & (n - 1)) else 0
        return f"printf(\"%d\\n\", is_power_of_2({n}u));", f"{expected}\n", f"is_power_of_2({n})"
    for n in [0, 1, 2, 3, 4, 6, 8, 1024, 1023, 2 ** 31, 2 ** 31 + 1, 2 ** 32 - 1]:
        yield (*case(n), "cas limite")
    while True:
        yield (*case(2 ** rng.randint(0, 31) if rng.random() < 0.5 else rng.randint(0, 2 ** 32 - 1)), "aléatoire")


@function("max", "int max(int *tab, unsigned int len);")
def _(rng):
    def case(tab):
        init = ", ".join(map(str, tab)) if tab else "-5"
        n = len(tab)
        return (f"int t[] = {{{init}}}; printf(\"%d\\n\", max(t, {n}));", f"{max(tab) if tab else 0}\n",
                f"max({{{', '.join(map(str, tab))}}}, {n})")
    for tab in [[], [1], [-1], [-5, -2, -9], [3, 3, 3], [2147483647, 0], [-2147483647, -2147483647]]:
        yield (*case(tab), "cas limite")
    while True:
        yield (*case([rng.randint(-1000, 1000) for _ in range(rng.randint(1, 12))]), "aléatoire")


@function("print_bits", "void print_bits(unsigned char octet);")
def _(rng):
    order = [0, 1, 2, 127, 128, 255, 42] + rng.sample(range(256), 256)
    for n in order:
        yield f"fflush(stdout); print_bits({n});", format(n, "08b"), f"print_bits({n})", "valeur"


@function("reverse_bits", "unsigned char reverse_bits(unsigned char octet);")
def _(rng):
    order = [0, 1, 2, 38, 128, 255] + rng.sample(range(256), 256)
    for n in order:
        yield (f"printf(\"%u\\n\", (unsigned)reverse_bits({n}));", f"{int(format(n, '08b')[::-1], 2)}\n",
               f"reverse_bits({n})", "valeur")


@function("swap_bits", "unsigned char swap_bits(unsigned char octet);")
def _(rng):
    order = [0, 1, 65, 16, 128, 255] + rng.sample(range(256), 256)
    for n in order:
        yield (f"printf(\"%u\\n\", (unsigned)swap_bits({n}));", f"{((n >> 4) | (n << 4)) & 0xFF}\n",
               f"swap_bits({n})", "valeur")


# ---- niveau 3

def to_base(n, b, rng=None):
    digits = "0123456789abcdef"
    if n == 0:
        return "0"
    out = ""
    m = abs(n)
    while m:
        out = digits[m % b] + out
        m //= b
    if rng:
        out = "".join(c.upper() if rng.random() < 0.5 else c for c in out)
    return ("-" if n < 0 else "") + out


@function("ft_atoi_base", "int ft_atoi_base(const char *str, int str_base);")
def _(rng):
    def case(s, b, n):
        return f"printf(\"%d\\n\", ft_atoi_base({c_str(s)}, {b}));", f"{n}\n", f"ft_atoi_base({c_str(s)}, {b})"
    for s, b, n in [("0", 10, 0), ("10", 2, 2), ("ff", 16, 255), ("FF", 16, 255), ("-ff", 16, -255), ("12fdb3", 16, 1244595),
                    ("12FDB3", 16, 1244595), ("777", 8, 511), ("-1", 2, -1), ("7fffffff", 16, 2147483647), ("123", 4, 27)]:
        yield (*case(s, b, n), "cas limite")
    while True:
        b = rng.randint(2, 16)
        n = rng.randint(-10 ** 6, 10 ** 6)
        yield (*case(to_base(n, b, rng), b, n), "aléatoire")


@function("ft_list_size", LIST_STRUCT + "int ft_list_size(t_list *begin_list);")
def _(rng):
    def case(n):
        items = ", ".join(['"x"'] * max(n, 1))
        return (f"char *it[] = {{{items}}}; printf(\"%d\\n\", ft_list_size(mk(it, {n})));", f"{n}\n",
                f"ft_list_size(<liste de {n} éléments>)")
    for n in [0, 1, 2, 3, 10, 100]:
        yield (*case(n), "cas limite")
    while True:
        yield (*case(rng.randint(0, 60)), "aléatoire")


def _range_case(name, a, b, rev):
    vals = list(range(a, b + 1)) if a <= b else list(range(a, b - 1, -1))
    if rev:
        vals = vals[::-1]
    n = len(vals)
    code = (f"int *r = {name}({a}, {b}); if (!r) {{ printf(\"NULL\\n\"); }} else {{ "
            f"for (int i = 0; i < {n}; i++) printf(i ? \" %d\" : \"%d\", r[i]); printf(\"\\n\"); free(r); }}")
    return code, " ".join(map(str, vals)) + "\n", f"{name}({a}, {b})"


@function("ft_range", "int *ft_range(int start, int end);")
def _(rng):
    for a, b in [(1, 3), (-1, 2), (0, 0), (0, -3), (5, 5), (-5, -10), (-2147483648, -2147483640), (2147483640, 2147483647)]:
        yield (*_range_case("ft_range", a, b, False), "cas limite")
    while True:
        yield (*_range_case("ft_range", rng.randint(-30, 30), rng.randint(-30, 30), False), "aléatoire")


@function("ft_rrange", "int *ft_rrange(int start, int end);")
def _(rng):
    for a, b in [(1, 3), (-1, 2), (0, 0), (0, -3), (5, 5), (-5, -10), (-2147483648, -2147483640), (2147483640, 2147483647)]:
        yield (*_range_case("ft_rrange", a, b, True), "cas limite")
    while True:
        yield (*_range_case("ft_rrange", rng.randint(-30, 30), rng.randint(-30, 30), True), "aléatoire")


@function("lcm", "unsigned int lcm(unsigned int a, unsigned int b);")
def _(rng):
    from math import gcd

    def case(a, b):
        expected = 0 if a == 0 or b == 0 else a * b // gcd(a, b)
        return f"printf(\"%u\\n\", lcm({a}u, {b}u));", f"{expected}\n", f"lcm({a}, {b})"
    for a, b in [(0, 0), (0, 5), (5, 0), (1, 1), (1, 7), (4, 6), (6, 4), (7, 7), (12, 18), (997, 991)]:
        yield (*case(a, b), "cas limite")
    while True:
        yield (*case(rng.randint(1, 2000), rng.randint(1, 2000)), "aléatoire")


# ---- niveau 4

FLOOD_PRELUDE = r'''
typedef struct s_point
{
	int x;
	int y;
}	t_point;

void flood_fill(char **tab, t_point size, t_point begin);

static char **make_area(char **zone, t_point size)
{
	char **new = malloc(sizeof(char *) * size.y);
	for (int i = 0; i < size.y; ++i)
	{
		new[i] = malloc(size.x + 1);
		for (int j = 0; j < size.x; ++j)
			new[i][j] = zone[i][j];
		new[i][size.x] = '\0';
	}
	return new;
}
'''


def _flood(rows, bx, by):
    g = [list(r) for r in rows]
    h, w = len(g), len(g[0])
    target = g[by][bx]
    stack = [(bx, by)]
    while stack:
        x, y = stack.pop()
        if 0 <= x < w and 0 <= y < h and g[y][x] == target:
            g[y][x] = "F"
            stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return ["".join(r) for r in g]


@function("flood_fill", FLOOD_PRELUDE)
def _(rng):
    def case(rows, bx, by):
        h, w = len(rows), len(rows[0])
        zone = ", ".join(c_str(r) for r in rows)
        code = (f"t_point size = {{{w}, {h}}}; char *zone[] = {{{zone}}}; char **area = make_area(zone, size); "
                f"t_point begin = {{{bx}, {by}}}; flood_fill(area, size, begin); "
                f"for (int i = 0; i < size.y; ++i) printf(\"%s\\n\", area[i]);")
        shown = "\\n".join(rows) if h * w <= 40 else f"<grille {w}x{h}>"
        return code, "\n".join(_flood(rows, bx, by)) + "\n", f"flood_fill({shown}, size={{{w}, {h}}}, begin={{{bx}, {by}}})"
    example = ["11111111", "10001001", "10010001", "10110001", "11100001"]
    for rows, bx, by in [(example, 7, 4), (example, 1, 1), (["0"], 0, 0), (["01", "10"], 0, 0), (["000", "000"], 2, 1),
                         (["1" * 60] * 60, 30, 30)]:
        yield (*case(rows, bx, by), "cas limite")
    while True:
        w, h = rng.randint(1, 12), rng.randint(1, 8)
        alpha = rng.choice(["01", "01", "012"])
        rows = ["".join(rng.choice(alpha) for _ in range(w)) for _ in range(h)]
        yield (*case(rows, rng.randrange(w), rng.randrange(h)), "aléatoire")


@function("ft_itoa", "char *ft_itoa(int nbr);" + PS)
def _(rng):
    def case(n):
        lit = "(-2147483647 - 1)" if n == -2147483648 else str(n)
        return f"char *r = ft_itoa({lit}); ps(r); printf(\"\\n\"); free(r);", show(str(n)) + "\n", f"ft_itoa({n})"
    for n in [0, 1, -1, 9, 10, -10, 42, 2147483647, -2147483648, 100, -100]:
        yield (*case(n), "cas limite")
    while True:
        yield (*case(rng.randint(-2 ** 31, 2 ** 31 - 1) if rng.random() < 0.5 else rng.randint(-1000, 1000)), "aléatoire")


@function("ft_list_foreach", LIST_STRUCT + "void ft_list_foreach(t_list *begin_list, void (*f)(void *));\n"
          "static void pr(void *d) { printf(\"[%s]\", (char *)d); }")
def _(rng):
    def case(items):
        lit = ", ".join(c_str(s) for s in items) if items else '""'
        return (f"char *it[] = {{{lit}}}; ft_list_foreach(mk(it, {len(items)}), pr); printf(\"\\n\");",
                "".join(f"[{s}]" for s in items) + "\n", f"ft_list_foreach({items}, f)")
    for items in [[], ["a"], ["a", "b"], ["one", "two", "three"]]:
        yield (*case(items), "cas limite")
    while True:
        yield (*case([rand_text(rng, string.ascii_lowercase, 1, 4) for _ in range(rng.randint(0, 8))]), "aléatoire")


@function("ft_list_remove_if", LIST_STRUCT + "void ft_list_remove_if(t_list **begin_list, void *data_ref, int (*cmp)());\n"
          "static int cmp(void *a, void *b) { return strcmp((char *)a, (char *)b); }\n"
          "static void dump(t_list *l) { for (; l; l = l->next) printf(\"[%s]\", (char *)l->data); printf(\"\\n\"); }")
def _(rng):
    def case(items, ref):
        lit = ", ".join(c_str(s) for s in items) if items else '""'
        code = (f"char *it[] = {{{lit}}}; t_list *head = mk(it, {len(items)}); "
                f"ft_list_remove_if(&head, {c_str(ref)}, cmp); dump(head);")
        return code, "".join(f"[{s}]" for s in items if s != ref) + "\n", f"ft_list_remove_if({items}, {c_str(ref)}, cmp)"
    for items, ref in [([], "a"), (["a"], "a"), (["a"], "b"), (["a", "a", "a"], "a"), (["a", "b", "a"], "a"),
                       (["b", "a", "b"], "a"), (["x", "y", "z"], "z")]:
        yield (*case(items, ref), "cas limite")
    while True:
        items = [rng.choice(["a", "b", "c"]) for _ in range(rng.randint(0, 10))]
        yield (*case(items, rng.choice("abc")), "aléatoire")


@function("ft_split", "char **ft_split(char *str);" + PS)
def _(rng):
    def case(s):
        code = (f"char **r = ft_split({c_str(s)}); if (!r) {{ printf(\"NULL\\n\"); }} else {{ "
                f"for (int i = 0; r[i]; i++) {{ ps(r[i]); printf(\", \"); }} printf(\"NULL\\n\"); }}")
        return code, "".join(show(w) + ", " for w in words(s, " \t\n")) + "NULL\n", f"ft_split({c_str(s)})"
    for s in ["", " ", "a", "  a  ", "hello world", "a\tb\nc", "\n\t \n", "one  two   three"]:
        yield (*case(s), "cas limite")
    while True:
        yield (*case(spaced_words(rng, rng.randint(0, 6), gaps=(" ", "\t", "\n", "  ", " \n\t"))), "aléatoire")


@function("sort_int_tab", "void sort_int_tab(int *tab, unsigned int size);")
def _(rng):
    def case(tab):
        n = len(tab)
        init = ", ".join(map(str, tab)) if tab else "0"
        code = (f"int t[] = {{{init}}}; sort_int_tab(t, {n}); "
                f"for (int i = 0; i < {n}; i++) printf(i ? \" %d\" : \"%d\", t[i]); printf(\"\\n\");")
        return code, " ".join(map(str, sorted(tab))) + "\n", f"sort_int_tab({{{', '.join(map(str, tab))}}}, {n})"
    for tab in [[], [1], [2, 1], [1, 2], [3, 3, 3], [5, -1, 5, -1], [2147483647, -2147483647, 0]]:
        yield (*case(tab), "cas limite")
    while True:
        yield (*case([rng.randint(-50, 50) for _ in range(rng.randint(1, 15))]), "aléatoire")


SORT_LIST_PRELUDE = r'''
#include "list.h"
t_list *sort_list(t_list *lst, int (*cmp)(int, int));
static int ascending(int a, int b) { return (a <= b); }
static int descending(int a, int b) { return (a >= b); }
static t_list *mki(int *v, int n)
{
	t_list *head = NULL, **tail = &head;
	for (int i = 0; i < n; i++)
	{
		t_list *node = malloc(sizeof(t_list));
		node->data = v[i];
		node->next = NULL;
		*tail = node;
		tail = &node->next;
	}
	return head;
}
'''


@function("sort_list", SORT_LIST_PRELUDE, include_first=True)
def _(rng):
    def case(vals, asc):
        n = len(vals)
        init = ", ".join(map(str, vals))
        fn = "ascending" if asc else "descending"
        code = (f"int v[] = {{{init}}}; t_list *l = sort_list(mki(v, {n}), {fn}); "
                f"for (int i = 0; l; l = l->next, i++) printf(i ? \" %d\" : \"%d\", l->data); printf(\"\\n\");")
        return code, " ".join(map(str, sorted(vals, reverse=not asc))) + "\n", f"sort_list({vals}, {fn})"
    for vals, asc in [([1], True), ([2, 1], True), ([1, 2], False), ([3, 3, 3], True), ([5, -1, 5, -1], True),
                      ([4, 3, 2, 1], True), ([1, 2, 3, 4], False)]:
        yield (*case(vals, asc), "cas limite")
    while True:
        yield (*case([rng.randint(-50, 50) for _ in range(rng.randint(1, 15))], rng.random() < 0.6), "aléatoire")


# Headers fournis par la moulinette quand l'élève ne les rend pas (ou ne doit
# pas les rendre, comme list.h pour sort_list).
HEADERS = {
    "ft_list.h": "#ifndef FT_LIST_H\n# define FT_LIST_H\n\ntypedef struct s_list\n{\n\tstruct s_list\t*next;\n\tvoid\t\t\t*data;\n}\tt_list;\n\n#endif\n",
    "list.h": "#ifndef LIST_H\n# define LIST_H\n\ntypedef struct s_list\tt_list;\n\nstruct s_list\n{\n\tint\t\tdata;\n\tt_list\t*next;\n};\n\n#endif\n",
    "flood_fill.h": "#ifndef FLOOD_FILL_H\n# define FLOOD_FILL_H\n\ntypedef struct s_point\n{\n\tint\tx;\n\tint\ty;\n}\tt_point;\n\nvoid\tflood_fill(char **tab, t_point size, t_point begin);\n\n#endif\n",
}
