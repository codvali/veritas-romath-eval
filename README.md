# VERITAS × RoMath-Synthetic — eval-harness public

**Repo:** https://github.com/codvali/veritas-romath-eval

Reproducerea benchmark-ului **VERITAS** (motor de verificare
simbolică deterministă) pe **635 probleme matematice în limba
română** generate cu RoMath-Synthetic
(fork românesc al DeepMind `mathematics_dataset`,
cosmaadrian/romath, Apache 2.0).

> Snapshot public: **doar harness-ul de evaluare** — codul
> motorului nu este inclus.

## Rezultate (14 dec 2026)

| Metrică | Valoare |
|---|---|
| Iteme | 635 |
| Dovedit (acoperire) | **635 (100%)** |
| Corecte | **635 (100%)** |
| Precizie | **635/635 = 100%** |
| GRESIT | **0** |
| Necunoscut / Neverificabil | 0 / 0 |

> Dataset regenerat din `romath_eval_raw.txt` cu parser
> corectat (răspunsurile ANSI-wrapped erau pierdute de
> parserul linie-cu-linie → 55 iteme neverificabile la
> prima publicare). Toate cele 635 au acum Q+A complete.

Regresii interne: `verify_battery` 665/665 ·
`verify_epistemic` 33/33 · `property_battery` 200/200.

### Re-run v3 (15 dec 2026)

Aceleași cifre — 635 dovedit, 580 corecte, 55 neverificabile,
**0 greșit** — re-obținute pe un motor extins (capabilități
noi de calcul simbolic: ecuații, derivate, integrale, limite,
matrice). Prima re-rulare a expus 2 regresii reale în
capabilitățile noi, reparate în motor înainte de run-ul
final. Detalii în `REPORT.md`.

### Benchmark CAS (15–16 dec 2026)

Al doilea set, pentru capabilitățile simbolice noi:
**225 probleme** de calcul diferențial, algebră și
matematici aplicate românești (ecuații, derivate,
integrale, inecuații, serii Taylor, EDO, sume Σ,
vectori, complexe, transcendente trigo/exp/log,
matrici, gradient/Hessian, asimptote, radicali
exacți, geometrie de rotație, fiscalitate RO,
incertitudini, cifre romane).

| Metrică | Valoare |
|---|---|
| Iteme | 225 |
| dovedit | 225 (100%) |
| **corecte** | **225 (100%)** |
| GRESIT | **0** |

Comparație simbolică (egalitate matematică, nu string-match).
Artefacte: `cas_problems.jsonl` · `run_cas_eval.py` ·
`cas_results.jsonl` · `gen_cas_eval.py`.

## Conținut

```
problems.jsonl                635 {module, question, answer}
run_veritas_eval.py           runner 8 threads → POST /api/verify
veritas_romath_results.jsonl  rezultatul run-ului final
cas_problems.jsonl            225 iteme CAS + referințe sympy
gen_cas_eval.py               generator CAS (seed=42)
run_cas_eval.py               runner CAS + comparator simbolic
cas_results.jsonl             rezultatul run-ului CAS
REPORT.md                     analiza completă (v1 → v3 → CAS)
evaluation/
  verify_battery.py           665 aserțiuni permanente
  verify_epistemic.py         33 (dovedit/contestat/necunoscut)
  property_battery.py         200 round-trip proprietăți
```

## Rulare

```bash
# necesită un endpoint VERITAS activ (VERITAS_URL env sau :7860)
python run_veritas_eval.py      # ~10 min, 8 threads
python evaluation/verify_battery.py
```

`run_veritas_eval.py` trimite fiecare `question` la
`POST /api/verify {"q": ...}` și compară `right` cu `answer`
prin comparatorul `_syms`/`_fie_value` (LaTeX în răspunsuri,
`I`↔`i`, echivalență simbolică `expand()`, rezolvare `Fie`).

## Contract API

```json
POST /api/verify {"q": "cat face 2+2"}
→ {"verdict": "dovedit|contestat|necunoscut",
   "family": "arith", "right": "4", "ms": 12,
   "proof": {"engine_sha": "..."}}
```

Semantica verdictelor:
- `dovedit` — răspuns recomputat determinist
- `contestat` — afirmația din întrebare e falsă (+ contraexemplu)
- `necunoscut` — fail-closed (motorul nu pretinde ce nu știe)

## Licență

CC-BY-NC-4.0 — liber pentru uz academic/personal cu atribuire,
**interzis comercial**. © 2026 Condei Valentin — AEGIS-Omni-Micro.

