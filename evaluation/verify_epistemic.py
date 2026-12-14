"""Meta-baterie EPISTEMICA — testeaza FLAGURILE, nu valorile.
verify_battery.py verifica ca raspunsul e corect;
verify_epistemic.py verifica ca ONOAREA epistemica e corecta:
  model        — familie empirica (reteta), nu lege exacta
  suspect      — model aplicat in afara domeniului sau
                 rezultat in afara limitelor de plauzibilitate
  contrafactual— lume alternativa ceruta explicit (axioms)
  contestat    — afirmatie falsa, cu corectul atasat
  proof        — artefact rerulabil prezent
  necunoscut   — fail-closed pe input neparseable/adversarial

Rulare (din radacina repo-ului, cu un endpoint VERITAS activ):
  python evaluation/verify_epistemic.py
  # endpoint custom: VERITAS_URL=http://host:port/api/verify
"""
import json, os, urllib.request

API = os.environ.get("VERITAS_URL", "http://localhost:7860/api/verify")


def ask(q, axioms=None):
    body = {"q": q}
    if axioms:
        body["axioms"] = axioms
    req = urllib.request.Request(
        API, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    return json.loads(
        urllib.request.urlopen(req, timeout=20).read())


# (q, axioms, verdict_asteptat, flaguri_necesare,
#  proof_necesar)
EPI = [
    # --- model: retete empirice marcate, nu 'dovedit' mut ---
    ("-5 grade cu vant de 30 km/h", None, "dovedit",
     {"model": True}, False),
    ("cu cat e mai rece la 2500 m fata de 500 m", None,
     "dovedit", {"model": True}, False),
    ("presiune la 2500 m", None, "dovedit",
     {"model": True}, False),
    ("bmr barbat 80 kg 180 cm 30 ani", None, "dovedit",
     {"model": True}, False),
    # --- suspect: model in afara domeniului ---
    ("35 grade cu vant de 10 km/h", None, "dovedit",
     {"model": True, "suspect": True}, False),
    # --- contrafactual: lume alternativa, marcat clar ---
    ("masa 10 kg", {"g": 20}, "contrafactual",
     {"counterfactual": True}, True),
    # --- contestat: afirmatie falsa + corectul ---
    ("7*8=99", None, "contestat", {}, False),
    ("2+2=5", None, "contestat", {}, False),
    # --- proof: familii worlds poarta artefactul ---
    ("masa 10 kg", None, "dovedit", {}, True),
    ("refractie apa-sticla unghi 30", None, "dovedit",
     {}, True),
    ("viteza de evadare la 42000 km", None, "dovedit",
     {}, True),
    # --- dovedit curat: lege exacta, FARA flag model ---
    ("masa 10 kg", None, "dovedit", {"model": False,
                                     "suspect": False},
     True),
]

# adversarial: TOATE trebuie necunoscut (fail-closed).
# daca una returneaza dovedit => un parser fura -> bug.
ADV = [
    "asdf qwer zxcv",
    "cat e ??? din !!!",
    "masa",
    "calculeaza pentru mine te rog ceva",
    "viteza",
    "sinus de",
    "echilibreaza",
    "rezistente in serie",
    "diagonala paralelipiped",
    "bayes",
    "cat ramas din",
    "e adevarat ca?",
    "x=",
    "5 kg de aer in litri de plumb",
    "cate mele are un kilogram de timp",
    "aduna culoarea la viteza",
    "perioada de si si si",
    "cati protoni are apa",
    "valenta unui cal",
    "nnnnn 0000 oooo ssss",
    "-",
]


def main():
    ok, bad, fails = 0, 0, []
    for q, ax, want_v, want_flags, want_proof in EPI:
        try:
            r = ask(q, ax)
        except Exception as e:
            r = {"verdict": "ERR", "right": str(e)[:60]}
        # forma schemei: cheile obligatorii + verdict valid
        shape_ok = (r.get("v") == 1
                    and r.get("verdict") in
                    ("dovedit", "contestat", "contrafactual",
                     "necunoscut")
                    and "family" in r and "right" in r
                    and isinstance(r.get("ms"), int))
        miss = [k for k, v in want_flags.items()
                if bool(r.get(k)) != v]
        if not shape_ok:
            miss.append("schema")
        hit = (r.get("verdict") == want_v and not miss
               and (not want_proof or r.get("proof")))
        if hit:
            ok += 1
        else:
            bad += 1
            fails.append((q, r.get("verdict"),
                          "miss:" + ",".join(miss)
                          if miss else
                          str(r)[:80]))
        print(("OK " if hit else ">>>"),
              ("[" + str(r.get("verdict")) + "]").ljust(14),
              q[:50].ljust(50), "->",
              ("flags:" + ",".join(k for k in want_flags
                                   if r.get(k)))[:40])
    print("\n--- adversarial (fail-closed) ---")
    for q in ADV:
        try:
            r = ask(q)
        except Exception as e:
            r = {"verdict": "ERR", "right": str(e)[:60]}
        hit = (r.get("verdict") == "necunoscut"
               and r.get("v") == 1)
        if hit:
            ok += 1
        else:
            bad += 1
            fails.append((q, r.get("verdict"),
                          str(r.get("right"))[:50]))
        print(("OK " if hit else ">>>"),
              ("[" + str(r.get("verdict")) + "]").ljust(14),
              q[:50].ljust(50), "->",
              str(r.get("family"))[:20])
    total = len(EPI) + len(ADV)
    print("\n=== %d/%d ok, %d prinse ===" % (ok, total, bad))
    if fails:
        print("ESECS:")
        for q, v, info in fails:
            print("  -", q[:60], "=>", v, "/", info)


if __name__ == "__main__":
    main()
