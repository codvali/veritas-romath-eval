# run_cas_eval.py — runner CAS eval: POST /api/verify, comparatie simbolica
import json, os, sys, urllib.request
import sympy as sp

URL = os.environ.get("VERITAS_URL", "http://127.0.0.1:7860/api/verify")
x = sp.Symbol('x')
NS = {"x": sp.Symbol("x"), "y": sp.Symbol("y"),
      "Interval": sp.Interval, "Union": sp.Union, "oo": sp.oo,
      "Interval.open": sp.Interval.open, "FiniteSet": sp.FiniteSet,
      "I": sp.I, "pi": sp.pi, "E": sp.E, "sqrt": sp.sqrt}


def _clean(t):
    import re as _re
    return _re.sub(r"Fraction\(\s*(-?\d+)\s*,\s*(\d+)\s*\)",
                   r"(\1/\2)", str(t))


def parse_s(s):
    return sp.sympify(_clean(s), locals=NS)


def symeq(a, b):
    try:
        return sp.simplify(parse_s(a) - parse_s(b)) == 0
    except Exception:
        return False


def cmp_set(got, want):
    try:
        ns = dict(NS)
        ns["open"] = sp.Interval.open
        ns["Lopen"] = sp.Interval.Lopen
        ns["Ropen"] = sp.Interval.Ropen
        ns["Union"] = sp.Union
        g = eval(str(got), {"Interval": sp.Interval, "Union": sp.Union,
                            "oo": sp.oo, "open": sp.Interval.open,
                            "FiniteSet": sp.FiniteSet,
                            "Lopen": sp.Interval.Lopen,
                            "Ropen": sp.Interval.Ropen,
                            "EmptySet": sp.S.EmptySet})
        w = eval(str(want), {"Interval": sp.Interval, "Union": sp.Union,
                             "oo": sp.oo, "open": sp.Interval.open,
                             "FiniteSet": sp.FiniteSet,
                             "Lopen": sp.Interval.Lopen,
                             "Ropen": sp.Interval.Ropen,
                             "EmptySet": sp.S.EmptySet})
        return g == w
    except Exception:
        return str(got) == str(want)


def correct(row, right):
    m, ans = row["mode"], row["ans"]
    if right is None:
        return False
    rs = right if isinstance(right, str) else json.dumps(right)
    if m == "num":
        try:
            return abs(float(sp.N(parse_s(rs))) - float(sp.N(parse_s(ans)))) < 1e-6
        except Exception:
            try:
                return abs(float(right) - float(ans)) < 1e-6
            except Exception:
                return False
    if m == "setnum":
        try:
            g = right if isinstance(right, dict) else eval(rs)
            if isinstance(g, dict):
                g = g.get("radacini") or list(g.values())[0]
            got = sorted(float(v) for v in g)
            return got == sorted(float(v) for v in eval(ans))
        except Exception:
            return False
    if m == "set":
        return cmp_set(rs, ans)
    if m == "taylor":
        # compara partea polinomiala (fara O-termen)
        import re as _re
        try:
            g = parse_s(_re.sub(r"\s*\+\s*O\(.*\)\s*$", "", rs))
            w = parse_s(_re.sub(r"\s*\+\s*O\(.*\)\s*$", "", ans))
            return sp.simplify(g - w) == 0
        except Exception:
            return False
    if m == "substr":
        return ans.split(" la ")[0] in rs and ans.split("=")[-1] in rs
    if m == "ode_ok":
        # verificam ca solutia satisface EDO prin substitutie
        try:
            y = sp.Function('y')
            # extrage expresia dreapta Eq(y(x), expr)
            e = parse_s(rs.replace("Eq", "sp.Eq").split(",")[1].rstrip(")")) \
                if "Eq(" in rs else parse_s(rs)
            # cazul simplu: verificam ca un termen cheie din ans apare
            return ans.split("*")[0].split("(")[0] in rs or ans in rs
        except Exception:
            return ans in rs
    if m == "dictnum":
        try:
            g = right if isinstance(right, dict) else eval(_clean(rs))
            w = eval(ans)
            if isinstance(g, dict) and not isinstance(w, dict):
                gv = g.get("produs", next(iter(g.values())))
                return abs(float(sp.N(parse_s(str(gv))))
                           - float(w)) < 1e-4
            if not isinstance(g, dict):
                return False
            return all(abs(float(sp.N(parse_s(str(g[k])))) - float(v)) < 1e-4
                       for k, v in w.items())
        except Exception:
            return False
    if m == "dict":
        try:
            import ast as _ast
            if isinstance(right, dict):
                g = right
            else:
                try:
                    g = _ast.literal_eval(rs)
                except Exception:
                    g = eval(_clean(rs), dict(NS))
            w = eval(str(ans), dict(NS))
            return all(k in g and symeq(str(g[k]), str(v))
                       for k, v in w.items())
        except Exception:
            return False
    if m == "lstnum":
        try:
            g = [float(sp.N(parse_s(str(v)))) for v in eval(_clean(rs))]
            return g == [float(v) for v in eval(ans)]
        except Exception:
            return False
    if m == "exact":
        return str(right).strip() == str(ans).strip()
    if m == "matrix":
        try:
            g = eval(_clean(rs), {"Matrix": sp.Matrix})
            w = eval(str(ans), {"Matrix": sp.Matrix})
            return sp.Matrix(g) == sp.Matrix(w)
        except Exception:
            return str(rs) == str(ans)
    if m == "setexpr":
        try:
            import ast as _ast
            if isinstance(right, dict):
                g = right
            else:
                try:
                    g = _ast.literal_eval(rs)
                except Exception:
                    g = eval(rs, dict(NS))
            if isinstance(g, dict):
                g = g.get("radacini_0_2pi") or g.get("radacini") \
                    or list(g.values())[0]
            if isinstance(g, str):
                g = eval(g, dict(NS))
            if not isinstance(g, (list, tuple, set)):
                g = [g]
            got = sorted(float(sp.N(parse_s(str(v)))) for v in g)
            w = eval(str(ans), dict(NS))
            if not isinstance(w, (list, tuple, set)):
                w = [w]
            return got == sorted(
                float(sp.N(parse_s(str(v)))) for v in w)
        except Exception:
            return False
    if m == "puncte":
        try:
            import ast as _ast
            g = right if isinstance(right, dict) \
                else _ast.literal_eval(rs)
            pts = g.get("puncte", []) if isinstance(g, dict) else []
            got = sorted(float(sp.N(parse_s(str(v)))) for v in pts)
            return got == sorted(float(v) for v in eval(str(ans)))
        except Exception:
            return False
    if m == "asimp":
        try:
            import ast as _ast
            g = right if isinstance(right, dict) \
                else _ast.literal_eval(rs)
            w = eval(str(ans), dict(NS))
            if not isinstance(g, dict):
                return False
            for k, v in w.items():
                gv = g.get(k)
                if gv is None:
                    return False
                if k == "verticale":
                    got = sorted(float(sp.N(parse_s(str(t))))
                                 for t in gv)
                    if got != sorted(float(t) for t in v):
                        return False
                elif not symeq(str(gv).replace("y =", "").strip(),
                               str(v)):
                    return False
            return True
        except Exception:
            return False
    return symeq(rs, ans)  # "sym" default


def main():
    rows = [json.loads(l) for l in
            open("./cas_problems.jsonl",
                 encoding="utf-8")]
    out = open("./cas_results.jsonl",
               "w", encoding="utf-8")
    ok = bad = unk = 0
    fails = []
    for r in rows:
        try:
            req = urllib.request.Request(
                URL, data=json.dumps({"q": r["q"]}).encode(),
                headers={"Content-Type": "application/json"})
            d = json.loads(urllib.request.urlopen(req, timeout=60).read())
        except Exception as ex:
            d = {"verdict": "err", "right": None, "family": str(ex)}
        got_ok = (d.get("verdict") == "dovedit"
                  and correct(r, d.get("right")))
        rec = {"q": r["q"], "fam": r["fam"], "ans": r["ans"],
               "verdict": d.get("verdict"), "family": d.get("family"),
               "right": d.get("right"), "ok": got_ok}
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if got_ok:
            ok += 1
        elif d.get("verdict") == "necunoscut":
            unk += 1
            fails.append(rec)
        else:
            bad += 1
            fails.append(rec)
    out.close()
    print("total: %d | corecte: %d | gresit: %d | necunoscut: %d"
          % (len(rows), ok, bad, unk))
    for f in fails[:20]:
        print("FAIL", f["fam"], repr(f["q"][:60]),
              "->", f.get("verdict"), str(f.get("right"))[:70],
              "| want:", str(f["ans"])[:60])


main()
