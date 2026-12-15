# gen_cas_eval.py — genereaza problems CAS cu ground truth sympy
# ruleaza cu venv-soup python (are sympy). seed fix -> reproductibil.
import sympy as sp, json, random

random.seed(42)
x = sp.Symbol('x')
y_ = sp.Symbol('y')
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


# ================= v2: utilitate + transcendente + fiscal RO =================
from fractions import Fraction as _Fr

# --- salariu RO: CAS 25% + CASS 10%, impozit 10% pe rest ---
for brut in (5000, 8000, 10000, 15000):
    cas = _Fr(brut) * _Fr(25, 100)
    cass = _Fr(brut) * _Fr(10, 100)
    imp = (_Fr(brut) - cas - cass) * _Fr(10, 100)
    net = _Fr(brut) - cas - cass - imp
    add(f"salariu brut {brut}", "salariu",
        {"CAS": float(cas), "CASS": float(cass),
         "impozit": float(imp), "net": float(net)}, "dictnum")

# --- tvacalc ---
for v in (119, 238, 595):
    fara = _Fr(v) / _Fr(119, 100)
    add(f"fara tva din {v}", "tvacalc",
        {"fara_tva": float(fara), "tva": float(_Fr(v) - fara)},
        "dictnum")

# --- afirm ---
for q, a in [("e adevarat ca 2+2=4", "ADEVARAT"),
             ("e adevarat ca 2+2=5", "FALS"),
             ("e adevarat ca x^2-1=(x-1)(x+1)", "ADEVARAT"),
             ("verifica daca sin(x)^2+cos(x)^2=1", "ADEVARAT"),
             ("demonstrati ca x+x=2x", "ADEVARAT"),
             ("e adevarat ca 10/2=6", "FALS")]:
    add(q, "afirm", a, "substr")

# --- incert ---
for a, da, b, db in [(10, "0.5", 20, "0.4"), (5, "0.1", 8, "0.2")]:
    va, vb = _Fr(a), _Fr(b)
    vda, vdb = _Fr(da), _Fr(db)
    add(f"{a}±{da} + {b}±{db}", "incert",
        {"valoare": float(va + vb), "eroare": float(vda + vdb)},
        "dictnum")
    add(f"{a}±{da}*{b}±{db}", "incert",
        {"valoare": float(va * vb),
         "eroare": float(abs(va * vb) * (vda / va + vdb / vb))},
        "dictnum")

# --- pasi: ecuatie gr.2 cu radacini intregi ---
for r1, r2 in [(2, 3), (-1, 5), (-3, -2)]:
    e = sp.expand((x - r1) * (x - r2))
    add(f"rezolva cu pasi {e}=0", "pasi", [r1, r2], "setnum")

# --- gradient / hessian ---
for e in [x**2 + y_**2, x * y_, x**3 + y_**3]:
    add(f"gradientul lui {e}", "gradient",
        {"grad_x": sp.diff(e, x), "grad_y": sp.diff(e, y_)}, "dict")
add("matricea hessiana a lui x^2+y^2", "hessian",
    sp.Matrix([[2, 0], [0, 2]]), "matrix")

# --- interpol ---
for x1, y1, x2, y2, xx in [(0, 10, 10, 30, 5), (2, 4, 6, 12, 4)]:
    add(f"interpolare ({x1},{y1}) ({x2},{y2}) la {xx}", "interpol",
        _Fr(y1) + _Fr(y2 - y1) * _Fr(xx - x1) / _Fr(x2 - x1), "num")

# --- romanx ---
for n, ro in [(2024, "MMXXIV"), (1999, "MCMXCIX"), (58, "LVIII"),
              (400, "CD")]:
    add(f"cifre romane {n}", "romanx", ro, "exact")
for ro, n in [("MCMXCIV", 1994), ("XLII", 42)]:
    add(f"din roman {ro}", "romanx", n, "num")

# --- trigsolv ---
add("rezolva sin(x)=1/2", "trigsolv", [sp.pi / 6, 5 * sp.pi / 6],
    "setexpr")
add("rezolva cos(x)=0", "trigsolv", [sp.pi / 2, 3 * sp.pi / 2],
    "setexpr")

# --- explog ---
for b_, r_ in [(2, 8), (3, 81), (2, 32)]:
    sol = sp.solve(sp.Eq(sp.Integer(b_)**x, r_), x)[0]
    add(f"rezolva {b_}^x={r_}", "explog", sol, "setexpr")
for bs, a_, sol in [(2, 5, 32), (3, 4, 81), (10, 3, 1000)]:
    add(f"log{bs}(x)={a_}", "explog", sol, "setexpr")

# --- cplxpow ---
for e_, ans in [("(1+i)^2", 2 * sp.I), ("(1-i)^4", -4),
                ("(2+i)^3", 2 + 11 * sp.I)]:
    add(e_, "cplxpow", {"valoare": sp.sympify(ans)}, "dict")

# --- cmmdcpoly ---
add("cmmdc polinoamelor x^2-1 si x^2-2x+1", "cmmdcpoly", x - 1)
add("cmmdc polinoamelor x^2-4 si x^2+4x+4", "cmmdcpoly", x + 2)

# --- dividende ---
for b_, r_ in [(10000, 10), (5000, 8)]:
    imp = _Fr(b_) * _Fr(r_, 100)
    add(f"dividende {b_} lei impozit {r_}", "dividende",
        {"impozit": float(imp), "net": float(_Fr(b_) - imp)},
        "dictnum")

# --- matmul / matrang / transp ---
add("inmulteste matricile 1,2,3,4 si 5,6,7,8", "matmul",
    sp.Matrix([[19, 22], [43, 50]]), "matrix")
add("inmulteste matricile 1,0,0,1 si 2,3,4,5", "matmul",
    sp.Matrix([[2, 3], [4, 5]]), "matrix")
add("rangul matricei 1 2 3 4", "matrang", 2, "num")
add("rangul matricei 1 2 2 4", "matrang", 1, "num")
add("transpusa matricei 1 2 3 4", "transp",
    sp.Matrix([[1, 3], [2, 4]]), "matrix")

# --- fval ---
for e_, a_ in [("x^2+3", 2), ("2x-1", 5), ("x^3", -2)]:
    add(f"f(x)={e_}, f({a_})", "fval",
        sp.sympify(e_).subs(x, a_), "num")

# --- intdef ---
add("integrala de la 0 la 1 din x^2", "intdef", _Fr(1, 3), "sym")
add("integrala de la 0 la infinit din e^-x", "intdef", 1, "num")

# --- radical ---
for n_, ans_ in [(72, 6 * sp.sqrt(2)), (200, 10 * sp.sqrt(2)),
                 (50, 5 * sp.sqrt(2)), (98, 7 * sp.sqrt(2))]:
    add(f"radical din {n_}", "radical", ans_, "sym")

# --- volrev ---
add("volumul rotatiei x^2 de la 0 la 2", "volrev",
    sp.pi * sp.integrate(x**4, (x, 0, 2)), "sym")
add("volumul rotatiei x de la 0 la 3", "volrev",
    sp.pi * sp.integrate(x**2, (x, 0, 3)), "sym")

# --- arclen ---
add("lungimea arcului x^2 de la 0 la 1", "arclen",
    sp.integrate(sp.sqrt(1 + 4 * x**2), (x, 0, 1)), "sym")

# --- asimptote ---
add("asimptotele lui 1/(x-2)", "asimptote",
    {"verticale": [2], "orizontala": "0"}, "asimp")
add("asimptotele lui 2x/(x-1)", "asimptote",
    {"verticale": [1], "orizontala": "2"}, "asimp")

# --- inflexiune ---
add("punctele de inflexiune x^3-3x", "inflexiune", [0], "puncte")
add("punctele de inflexiune x^3", "inflexiune", [0], "puncte")

# --- impozitm / impauto ---
for ven_, fara_, cota in [(50000, False, 1), (50000, True, 3)]:
    imp = _Fr(ven_) * _Fr(cota, 100)
    q = f"impozit micro {ven_}" + (" fara salariati" if fara_ else "")
    add(q, "impozitm",
        {"impozit": float(imp), "ramas": float(_Fr(ven_) - imp)},
        "dictnum")
for cmc, tarif in [(1400, 8), (1998, 18), (2200, 72), (3200, 290)]:
    unit = -(-cmc // 200)
    add(f"impozit auto {cmc} cmc", "impauto",
        {"impozit_lei": unit * tarif}, "dictnum")

# --- unitvechi ---
for n_, u_, v_, um in [(3, "stanjeni", _Fr(147, 25), "m"),
                       (2, "pogoane", 10024, "m2"),
                       (4, "oca", _Fr(641, 125), "kg")]:
    add(f"{n_} {u_}", "unitvechi", {"valoare": float(v_)}, "dictnum")


with open("./cas_problems.jsonl", "w",
          encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("generate:", len(rows))
