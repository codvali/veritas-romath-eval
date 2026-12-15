# gen_cas_eval.py — genereaza problems CAS cu ground truth sympy
# ruleaza cu venv-soup python (are sympy). seed fix -> reproductibil.
import sympy as sp, json, random

random.seed(42)
x = sp.Symbol('x')
rows = []


def rp(deg=3, coef=(-9, 10)):
    return sum(random.randint(*coef) * x**i for i in range(deg + 1))


def add(q, fam, ans, mode="sym"):
    rows.append({"q": q, "fam": fam, "ans": str(ans), "mode": mode})


# --- solve: cuadratica cu radacini intregi ---
for _ in range(12):
    r1, r2 = random.sample(range(-9, 10), 2)
    e = sp.expand((x - r1) * (x - r2))
    add(f"rezolva {e}=0", "solve", sorted([r1, r2]), "setnum")

# --- deriv: polinoame + trigo/exp mix ---
exprs_d = [rp(random.randint(2, 5)) for _ in range(10)] + [
    x * sp.sin(x), sp.sin(x)**2, x**2 * sp.exp(x), sp.log(x) / x]
for e in exprs_d:
    add(f"derivata {e}", "deriv", sp.diff(e, x))

# --- integr: nedefinita + definita ---
exprs_i = [rp(random.randint(1, 4)) for _ in range(8)] + [
    sp.sin(x), sp.cos(x), sp.exp(x), 1 / x]
for e in exprs_i:
    add(f"integrala {e}", "integr", sp.integrate(e, x))
for _ in range(8):
    e = rp(2)
    a, b = random.randint(-3, 0), random.randint(1, 5)
    add(f"integrala {e} de la {a} la {b}", "integr",
        sp.integrate(e, (x, a, b)), "num")

# --- limite ---
for e, t, a in [("sin(x)/x", "0", 1), ("(1+1/x)**x", "infinit", sp.E),
                ("x**2", "3", 9), ("1/x", "infinit", 0),
                ("(x**2-1)/(x-1)", "1", 2)]:
    add(f"limita {e} la {t}", "limite", a)

# --- ineq: (x-r1)(x-r2) OP 0 ---
for _ in range(8):
    r1, r2 = sorted(random.sample(range(-6, 7), 2))
    e = sp.expand((x - r1) * (x - r2))
    for op, rel in [(">", sp.Gt), ("<", sp.Lt)]:
        sol = sp.solve_univariate_inequality(rel(e, 0), x,
                                             relational=False)
        add(f"inecuatia {e}{op}0", "ineq", sol, "set")

# --- taylor ---
for e, n in [("sin(x)", 5), ("cos(x)", 4), ("E**x", 4),
             ("1/(1-x)", 5), ("log(1+x)", 4), ("sqrt(1+x)", 4)]:
    ser = sp.series(sp.sympify(e), x, 0, n + 1)
    add(f"taylor {e} la 0 ordin {n}", "taylor", ser, "taylor")

# --- zerouri ---
for _ in range(8):
    r1, r2 = random.sample(range(-8, 9), 2)
    e = sp.expand((x - r1) * (x - r2))
    add(f"zerourile functiei {e}", "zerouri",
        sp.solveset(e, x, domain=sp.S.Reals), "set")

# --- extreme: f = a(x-h)^2+k ---
for _ in range(8):
    a = random.choice([-3, -2, -1, 1, 2, 3])
    h, k = random.randint(-5, 6), random.randint(-9, 10)
    e = sp.expand(a * (x - h)**2 + k)
    tip = "minim" if a > 0 else "maxim"
    add(f"{tip}ul lui {e}", "extreme", f"{tip} la x={h}", "substr")

# --- ode ---
add("rezolva y'=y", "ode", "exp(x)", "ode_ok")
add("rezolva y'=3y", "ode", "exp(3*x)", "ode_ok")
add("rezolva y'=-2y", "ode", "exp(-2*x)", "ode_ok")
add("ecuatia diferentiala y'=x", "ode", "x**2/2", "ode_ok")
add("ecuatia diferentiala y''+y=0", "ode", "sin", "ode_ok")
add("rezolva y'=2x", "ode", "x**2", "ode_ok")

# --- sumasim ---
add("suma k de la 1 la 100", "sumasim", 5050, "num")
add("suma k de la 1 la n", "sumasim", sp.summation(
    sp.Symbol('k'), (sp.Symbol('k'), 1, sp.Symbol('n'))))
add("suma k^2 pentru k de la 1 la 10", "sumasim", 385, "num")
add("suma 2^k pentru k de la 0 la 10", "sumasim", 2047, "num")
add("suma 1/k^2 pentru k de la 1 la infinit", "sumasim",
    sp.pi**2 / 6)

# --- progresii ---
for _ in range(6):
    a1, r_, n = random.randint(1, 20), random.randint(2, 9), \
        random.randint(3, 15)
    an = a1 + (n - 1) * r_
    sn = n * (a1 + an) // 2
    add(f"progresie aritmetica a1={a1} r={r_} n={n}", "progarit",
        {"an": an, "Sn": sn}, "dictnum")
for _ in range(6):
    b1, q_, n = random.randint(1, 9), random.randint(2, 5), \
        random.randint(3, 8)
    bn = b1 * q_**(n - 1)
    sn = b1 * (q_**n - 1) // (q_ - 1)
    add(f"progresie geometrica b1={b1} q={q_} n={n}", "proggeom",
        {"bn": bn, "Sn": sn}, "dictnum")

# --- cplx ---
for _ in range(8):
    a, b, c, d = [random.randint(-5, 6) for _ in range(4)]
    v = sp.expand((a + b * sp.I) * (c + d * sp.I))
    add(f"numar complex ({a}+{b}i)*({c}+{d}i)", "cplx",
        {"valoare": str(v)}, "dict")

# --- vectori ---
for _ in range(6):
    u = [random.randint(-9, 10) for _ in range(3)]
    v = [random.randint(-9, 10) for _ in range(3)]
    dot = sum(a * b for a, b in zip(u, v))
    add(f"produs scalar {tuple(u)} {tuple(v)}", "vectps",
        dot, "dictnum")
    cr = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
    add(f"produs vectorial {tuple(u)} {tuple(v)}", "vectpv",
        cr, "lstnum")

# --- polydiv ---
for _ in range(6):
    r = random.randint(-4, 5)
    q_ = rp(2)
    P = sp.expand(q_ * (x - r)) + random.randint(-9, 10)
    qq, rr = sp.div(P, x - r, x)
    add(f"restul impartirii {P} la x-({r})", "polydiv",
        {"cat": str(qq), "rest": str(rr)}, "dict")

# --- fracp ---
for e in ["1/(x**2-1)", "(x+1)/(x**2+3*x)", "x/(x**2-4)",
          "1/(x*(x+1))"]:
    add(f"descompune in fractii simple {e}", "fracp",
        sp.apart(sp.sympify(e), x))

# --- cnk ---
for _ in range(6):
    n, k = random.randint(5, 15), random.randint(1, 4)
    add(f"combinari de {n} luate cate {k}", "cnk",
        sp.binomial(n, k), "num")

with open("./cas_problems.jsonl", "w",
          encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("generate:", len(rows))
