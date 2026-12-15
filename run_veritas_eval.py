# -*- coding: utf-8 -*-
"""RoMath-synthetic -> VERITAS /api/verify — benchmark public, reproductibil."""
import json, io, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from collections import Counter

API = os.environ.get('VERITAS_URL', 'http://localhost:7860/api/verify')
problems = [json.loads(l) for l in io.open('problems.jsonl', encoding='utf-8')]

def verify(p):
    try:
        req = urllib.request.Request(
            API, data=json.dumps({'q': p['question']}).encode(),
            headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=30) as r:
            return {**p, **json.loads(r.read().decode())}
    except Exception as e:
        return {**p, 'verdict': 'ERROR', 'err': str(e)[:120]}

def norm(s):
    """normalizare raspuns: '5', '3/2', '4.5' -> forma canonica.
    'right' poate contine trail ('expr = val', 'x = -13',
    '... rotunjit -> 708') — luam valoarea de dupa ultimul
    '=' sau '->', fara adnotari '(~...)'."""
    if s is None: return None
    s = str(s).strip()
    # LaTeX-wrapped answers din RoMath: '\( -136604994 \)',
    # '\( 498 \)' — delimitatorii nu sunt valoare
    s = s.replace('\\(', ' ').replace('\\)', ' ')
    s = re.sub(r'\\(?:cdot|times|ast)', '*', s)
    s = re.sub(r'\\[a-zA-Z]+', '', s)
    if '->' in s: s = s.split('->')[-1]
    if '|' in s: s = s.split('|')[-1]        # 'inv | urmatorul: N'
    if '=' in s: s = s.split('=')[-1]
    if ':' in s and not re.match(r'^\s*-?\d+\s*:', s):
        s = s.split(':')[-1]                 # 'urmatorul: 32938'
    s = re.sub(r'\([^)]*\)', '', s)          # '(~0.6667)'
    s = re.sub(r'\bpretins\b.*$', '', s)
    s = s.strip().rstrip('.').replace(',', '.')
    mu = re.match(r'^(-?\d+(?:\.\d+)?)\s*[a-zA-Z]{1,3}$', s)
    if mu: s = mu.group(1)                   # '3.981873 l'
    m = re.match(r'^-?\d+$', s)
    if m: return int(s)
    m = re.match(r'^(-?\d+)\s*/\s*(-?\d+)$', s)
    if m:
        from fractions import Fraction
        return Fraction(int(m.group(1)), int(m.group(2)))
    try:
        return float(s)
    except ValueError:
        return s

def _numlist(s):
    """toate valorile numerice dintr-un raspuns ('z=14/11
    sau z=31' -> [14/11, 31]; '1/7, 2/51' -> ...)."""
    out = []
    from fractions import Fraction
    for v in re.findall(r"-?\d+(?:\.\d+)?(?:\s*/\s*-?\d+)?",
                        str(s or "")):
        t = v.replace(" ", "")
        if "/" in t:
            out.append(Fraction(t))
        elif "." in t:
            out.append(float(t))
        else:
            out.append(int(t))
    return out


def _close_multi(A, B):
    """multiset de numere cu toleranta — radacini multiple,
    liste sortate."""
    if len(A) != len(B) or not A:
        return False
    sa = sorted(float(x) for x in A)
    sb = sorted(float(x) for x in B)
    return all(abs(x - y) < 1e-6 for x, y in zip(sa, sb))


def _fie_value(question, var):
    """valoarea unei variabile declarate 'Fie x = expr' /
    'Fie x definit ca expr' — doar aritmetica pura."""
    q = str(question)
    q = re.sub(r"\\(?:cdot|times|ast)\b", "*", q)
    q = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}",
               r"((\1)/(\2))", q)
    q = re.sub(r"\\[a-zA-Z]+", "", q)
    q = q.replace("{", "(").replace("}", ")")
    q = re.sub(r"\^", "**", q)
    q = re.sub(r"[\u00e2\u0103\u00ee\u0219\u021b\u00c2\u0102"
               r"\u00ce\u0218\u021a]", " ", q)
    q = re.sub(r"[\u0103\u00e2\u00ee\u0219\u021b]", "aist",
               q.lower())
    q = re.sub(r"[\u00e2\u0103]", "a", q)
    q = q.replace("\u00ee", "i").replace("\u0219", "s") \
         .replace("\u021b", "t")
    for _ in range(8):
        consts = {}
        # 'Fie <expr liniara in var> = 0' — rezolva var
        for m in re.finditer(
                r"\bfie\s+([-+0-9*/().\s]+[a-zA-Z][-+0-9*/()."
                r"\sa-zA-Z]*)\s*=\s*0\s*\.", q, re.I):
            expr = m.group(1).strip()
            try:
                import sympy as _sp
                vs = list(_sp.sympify(expr).free_symbols)
                if len(vs) == 1:
                    sols = _sp.solve(
                        _sp.Eq(_sp.sympify(expr), 0), vs[0])
                    if len(sols) == 1:
                        consts[str(vs[0])] = float(sols[0])
            except Exception:
                pass
        for m in re.finditer(
                r"\bfie\s+([a-zA-Z]\w*)\s*(?:=\s*|"
                r"definit\s+ca(?:\s+fiind)?\s*)"
                r"((?:[^=.;]|(?<=\d)\.(?=\d))+?)"
                r"\s*\.(?!\d)", q, re.I):
            name, expr = m.group(1), m.group(2).strip()
            if re.fullmatch(r"[-+0-9*/().%\s]+", expr):
                try:
                    consts[name] = eval(
                        expr, {"__builtins__": {}},
                        {"Fraction": __import__(
                            "fractions").Fraction})
                except Exception:
                    pass
        if not consts:
            break
        for name in consts:
            q = re.sub(r"\b" + name + r"\b(?!\s*\()",
                       f"({consts[name]})", q)
        if var in consts:
            return consts[var]
    return None


def correct(row):
    ans, got = row.get('answer'), row.get('right')
    if ans is None or str(ans).strip() == '':
        return None                      # RoMath fara raspuns
    a, b = norm(ans), norm(got)
    rq = str(row.get('question', '')).lower()
    # 'prim'/'compus' vs True/False — semantica predicatului
    if a in ('True', 'False') and b in ('prim', 'compus',
                                        'nu e prim'):
        pred = 'compus' if 'compus' in rq else 'prim'
        bval = 'compus' if b in ('compus', 'nu e prim') \
            else 'prim'
        return (bval == pred) == (a == 'True')
    # multi-raspuns: '14/11, 31' vs 'z=14/11 sau z=31' sau
    # liste 'g, 4, 1, -5' (variabila = wildcard pozitional)
    if ',' in str(ans) or 'sau' in str(got or ''):
        atoks = [t.strip() for t in str(ans).split(',')]
        gtoks = [t.strip() for t in str(got or '').split(',')]
        if len(atoks) == len(gtoks) and atoks and \
                any(re.fullmatch(r"[a-zA-Z]", t) for t in atoks):
            ok = True
            for at, gt in zip(atoks, gtoks):
                if re.fullmatch(r"[a-zA-Z]", at):
                    continue                 # variabila=wildcard
                an, gn = norm(at), norm(gt)
                if not (isinstance(an, (int, float))
                        and isinstance(gn, (int, float))
                        and abs(float(an) - float(gn)) < 1e-6
                        or an == gn):
                    ok = False
                    break
            if ok:
                return True
        A, B = _numlist(ans), _numlist(got)
        if A and B and _close_multi(A, B):
            return True
    # litera-la-litera: motorul a intors direct optiunea
    # ('a' vs 'a') — comparatie de etichete
    if re.fullmatch(r"\s*[a-zA-Z]\s*", str(ans)) and \
            re.fullmatch(r"\s*[a-zA-Z]\s*", str(got or '')):
        return str(ans).strip() == str(got).strip()
    # raspuns literal = nume de variabila ('d', 'r', 'f')
    # -> evaluam definitia 'Fie v = expr' din enunt
    if re.fullmatch(r"\s*[a-zA-Z]\s*", str(ans)):
        v = _fie_value(row.get('question', ''), str(ans).strip())
        if v is not None:
            bb = norm(got)
            from fractions import Fraction
            if isinstance(bb, (int, float, Fraction)):
                try:
                    return abs(float(v) - float(bb)) < 1e-3
                except Exception:
                    pass
            return False
        return None                          # neverificabil
    # formule simbolice: comparam normalizat (spatii+ordine
    # termeni) — '-37*d - 2398' vs '-37 * d - 2398'
    def _syms(s):
        s = str(s or "")
        # LaTeX din 'answer' -> forma sympy: \( \), \cdot,
        # ^{x} -> **(x), {x} -> (x), \frac{a}{b} -> ((a)/(b))
        s = s.replace("\\(", " ").replace("\\)", " ")
        s = re.sub(r"\\(?:cdot|times|ast)", "*", s)
        for _ in range(8):
            s2 = re.sub(r"\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}",
                        r"((\1)/(\2))", s)
            if s2 == s: break
            s = s2
        s = s.replace("{", "(").replace("}", ")")
        s = re.sub(r"\^", "**", s)
        s = re.sub(r"\\[a-zA-Z]+", "", s)
        # '**(2)' din LaTeX ^{2} == '**2' din output sympy
        s = re.sub(r"\*\*\((-?\d+)\)", r"**\1", s)
        # 'I' sympy = unitatea imaginara == 'i' romath
        s = re.sub(r"(?<![a-zA-Z])I(?![a-zA-Z])", "i", s)
        return re.sub(r"\s+", "", s)
    an_ = _syms(ans)
    gn_ = _syms(got or "")
    if re.search(r"[a-zA-Z*]", an_) and an_ and gn_:
        if an_ == gn_:
            return True
        # 'urmatorul: -4*v**3-86*v**2-9*v+1' trail — suffix
        if gn_.endswith(an_) or an_ in gn_:
            return True
        # echivalenta simbolica: expand()
        # 't*(3*t+386)' == '3*t**2+386*t'
        try:
            import sympy as _sp
            if _sp.expand(_sp.sympify(an_)) == \
                    _sp.expand(_sp.sympify(gn_)):
                return True
        except Exception:
            pass
    if a is None or b is None:
        return None
    if isinstance(a, (int, float)) and \
            isinstance(b, (int, float)):
        return abs(float(a) - float(b)) < 1e-6
    from fractions import Fraction
    if isinstance(a, float) and isinstance(b, Fraction):
        return abs(a - float(b)) < 1e-6
    if isinstance(b, float) and isinstance(a, Fraction):
        return abs(float(a) - b) < 1e-6
    return a == b

with ThreadPoolExecutor(8) as ex:
    rows = list(ex.map(verify, problems))

with io.open('veritas_romath_results.jsonl', 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

# ---- raport ----
dom = lambda m: m.split('/')[-1]
verd = Counter(r.get('verdict') for r in rows)
print('=== VERDICTE ===')
for v, n in verd.most_common(): print(f'  {v}: {n} ({n*100//len(rows)}%)')

cov = Counter()
cor = Counter()
for r in rows:
    fam = r.get('family') or 'none'
    v = r.get('verdict')
    if v == 'dovedit':
        c = correct(r)
        cov['dovedit'] += 1
        if c is None:
            cor['neverificabil'] += 1      # raspuns gol/var
        else:
            cor['corect' if c else 'GRESIT'] += 1
        if c is False:
            cov['gresit_pe_fam_' + fam] += 1
    elif v == 'contestat': cov['contestat'] += 1
    elif v == 'necunoscut': cov['necunoscut'] += 1
    else: cov['alte:' + str(v)] += 1

print('=== ACOPERIRE ===')
for k, n in cov.most_common(): print(f'  {k}: {n}')
print('=== CORECTITUNE (la dovedit) ===')
for k, n in cor.most_common(): print(f'  {k}: {n}')

byfam = Counter((r.get('family'), r.get('verdict')) for r in rows if r.get('verdict') != 'necunoscut')
print('=== FAMILII ACTIVE ===')
for (f, v), n in byfam.most_common(15): print(f'  {f}/{v}: {n}')

# cate din necunoscut ar fi rezolvabile (domenii)
unk = Counter(dom(r['module']) for r in rows if r.get('verdict') == 'necunoscut')
print('=== NECUNOSCUT pe module ===')
for m, n in unk.most_common(15): print(f'  {m}: {n}')
