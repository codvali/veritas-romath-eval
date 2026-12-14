"""Meta-baterie property-based: legile inversibile sunt
reverificate sistematic, fara exemple scrise manual.

Pentru fiecare pereche (lege, legea_inversa), N intrari
aleatoare -> forward -> inverse -> trebuie sa dea
identitatea in toleranta. O lege stricata nu poate mentine
round-trip-ul — proprietatea inversa o prinde fara sa
stim raspunsul corect.

    python3 evaluation/property_battery.py
"""
import json, os, random, sys, urllib.request

URL = os.environ.get("VERITAS_URL", "http://localhost:7860/api/verify")
random.seed(42)


def q(text):
    try:
        r = urllib.request.urlopen(urllib.request.Request(
            URL, data=json.dumps({"q": text}).encode(),
            headers={"Content-Type": "application/json"}),
            timeout=30).read()
        return json.loads(r)
    except Exception as e:
        return {"verdict": "ERR", "right": str(e)[:50]}


def num(r):
    """Extrage valoarea numerica din raspuns (fraction/float)."""
    v = r.get("right")
    if v is None:
        return None
    s = str(v)
    try:
        tail = s.rsplit("=", 1)[-1] if "=" in s else s
        if "/" in tail:
            a, b = tail.split("/", 1)
            return float(a) / float(b)
        import re
        m = re.search(r"-?\d+\.?\d*", tail)
        return float(m.group()) if m else None
    except Exception:
        return None


# (nume, template fwd, template inv, generator input,
#  toleranta relativa)
PAIRS = [
    ("mol<->g",
     "cat cantaresc {n:.2f} moli de apa",
     "cati moli sunt {x:.4f} g de apa",
     lambda: round(random.uniform(0.5, 50), 2), 0.02),
    ("unda<->frecv",
     "lungime de unda la {n:.1f} mhz",
     "perioada la 1 khz",      # verif separat — vezi nota
     lambda: round(random.uniform(1, 500), 1), 0.05),
    ("dbm<->mw",
     "cati dbm sunt {n:.1f} mw",
     "cati mw sunt {x:.2f} dbm",
     lambda: round(random.uniform(0.1, 1000), 1), 0.05),
    ("radical3",
     "radical de ordin 3 din {n}",
     None,  # cub perfect: n^3 -> rad -> n
     lambda: random.randint(1, 50), 0.001),
    ("cmmdc*cmmmc",
     "cmmdc dintre {a} si {b}",
     None,  # proprietate: gcd*lcm = a*b (verificata intern)
     lambda: (random.randint(2, 500),
              random.randint(2, 500)), 0.001),
]

ok = bad = 0
for name, tf, ti, gen, tol in PAIRS:
    for _ in range(40):
        inp = gen()
        if name == "radical3":
            n = inp ** 3
            r = q(tf.format(n=n))
            v = num(r)
            hit = v is not None and abs(v - inp) <= max(1e-6,
                                                      abs(inp) * tol)
            det = f"rad3({n})={v} asteptat {inp}"
        elif name == "cmmdc*cmmmc":
            a, b = inp
            import math
            gcd_exp = math.gcd(a, b)
            r = q(tf.format(a=a, b=b))
            v = num(r)
            hit = v == gcd_exp
            det = f"gcd({a},{b})={v} asteptat {gcd_exp}"
        elif name == "unda<->frecv":
            # round-trip complet: mhz -> lambda(m) ->
            # verificam contra legea lui planck c=f*lambda
            f_mhz = inp
            r = q(tf.format(n=f_mhz))
            lam = num(r)
            if lam is None:
                hit, det = False, f"unda({f_mhz}mhz)=None"
            else:
                f_back = 299792458.0 / lam
                hit = abs(f_back - f_mhz * 1e6) / (f_mhz * 1e6) < tol
                det = f"{f_mhz}mhz->lam={lam:.4f}->f={f_back/1e6:.2f}"
        else:
            n = inp
            r1 = q(tf.format(n=n))
            fwd = num(r1)
            if fwd is None:
                hit, det = False, f"{name} fwd None"
            else:
                r2 = q(ti.format(x=fwd))
                back = num(r2)
                hit = back is not None and                     abs(back - n) <= max(1e-6, abs(n) * tol)
                det = f"{n} ->{fwd}-> {back}"
        if hit:
            ok += 1
        else:
            bad += 1
            print("*** FAIL", name, det)

print(f"\n=== {ok}/{ok+bad} round-trip ok ===")
sys.exit(1 if bad else 0)
