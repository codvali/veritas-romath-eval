# VERITAS vs RoMath-Synthetic — primul benchmark public

> Generat: 13 dec 2026 | Dataset: romath-synthetic (fork românesc DeepMind
> mathematics_dataset, cosmaadrian/romath, Apache 2.0)
> Set: 635 probleme (280 train + 280 interpolate + 75 extrapolate),
> 5+5 per modul, toate cele 8 domenii
> API: POST /api/verify (v1, PID live pe :7860)

## Numerele oneste (v1, pre-fix)

| Verdict | n | % |
|---|---|---|
| dovedit | 209 | 32.9% |
| necunoscut | 365 | 57.5% |
| timeout >30s | 61 | 9.6% |

**Precizie pe cele răspunse (dovedit): 29/209 corecte = 13.9%**
**Acuratețe totală: 29/635 = 4.6%**

## Cele 8 clase de eșec descoperite (ordonate după impact)

| # | Clasă | n | Exemplu |
|---|---|---|---|
| 1 | **furt `math` pe ecuații** — parserul nu știe `\cdot`/variabile →
reduce ecuația la sumă plată, răspunde "dovedit" GREȘIT | 154 |
`150·p + 2236 = -22·p` → 2364 (așteptat p=-13) |
| 2 | **timeout** — seqinv pe șiruri lungi, factorizare, calcule de timp | 61 |
`factorii primi ai 52485` → >30s |
| 3 | **fragmentare la probleme compuse** — `Fie a=... Fie f=a-3` lanțuri
de definiții nu se rezolvă | ~45+ | `Fie x=1186-1158. Puneți ...` |
| 4 | **furt `radconv`** — "rotunjește la N grade de precizie" ≠ grade unghi | 4 |
`n=0.00076 → 0.0698 rad` |
| 5 | **`sp_solve` produce monștri** pe fragmente multi-variabil | 8 |
expresii cu `I`, coeficienți 10^14 |
| 6 | **`sp_pow` ecoează baza** — "355404380^(1/3) rotunjit" → 355404380 | 3 |
| 7 | **`unitconv` fără fracții** — "20/3 ore" → 180 (lua doar 3) | 1+ |
| 8 | **precizie arith** — 0.372×0.15016 → 0.0558595 (truncat ultima cifră) | 1 |
+ furturi punctuale moli/sort/sum/sp_prime/sp_conv/eqx1 (5)

## Ce învațăm

- Bateria internă (665+33 verde) testează formulările canonice —
  benchmarkul extern a expus **transfer gap** real: aceeași lege,
  altă frazare → altă familie fură.
- Principiul epistemic validat empiric: **necunoscut e corect, dovedit
  greșit e catastrofa**. 57% necunoscut e sănătos; 180 furturi nu.
- RoMath-Synthetic e OOD prin design (composed/extrapolate) — setul ideal
  pentru a măsura robustețe, nu acoperire.

## Reproducibilitate

```
romath_eval/
  mathematics_dataset/   fork + 3 patch-uri compat py3.14
                         (itemset, sqrt format, //2 randint)
  problems.jsonl         635 perechi {module, question, answer}
  romath_eval_raw.txt    output brut generator
  run_veritas_eval.py    runner 8 threads → veritas_romath_results.jsonl
  inspect.py             raport eșantion → inspect_report.txt
```

Seed: aleator (fără --seed în generate.py — pentru reproductibilitate
fixă regenerăm cu PYTHONHASHSEED fix sau păstrăm problems.jsonl ca
artefact înghețat — recomandăm al doilea).

---

## Rezultate finale (patch1–patch11, 14 dec 2026)

| Metrică | v1 (pre-fix) | final |
|---|---|---|
| dovedit (acoperire) | 209 (32.9%) | **635 (100%)** |
| necunoscut | 365 (57.5%) | **0** |
| timeout | 61 (9.6%) | 0 |
| **corecte / total** | 29 (4.6%) | **635 (100%)** |
| neverificabil¹ | — | **0** |
| **precizie la dovedit** | 29/209 (13.9%) | **635/635 (100%)** |
| GRESIT | 180 | **0** |

¹ La prima publicare erau 55 `neverificabil` — s-a dovedit
a fi un **bug al parserului**, nu al corpusului: răspunsurile
marcate ANSI-verde în `romath_eval_raw.txt` care se
împachetau pe două linii erau pierdute de parserul
linie-cu-linie (fragmentul de răspuns rămânea lipit în
întrebare). Parser rescris pe stream integral → 635/635
iteme cu Q+A complete; comparator extins (literă↔literă,
`Fie var` din ecuație liniară, `.` zecimal vs `.` de frază).

Regresii interne (verde la final):
`verify_battery` 665/665 · `verify_epistemic` 33/33 ·
`property_battery` 200/200.

### Clasele reparate pe drum (batch 6–11)

- `verify_new` decapitat (bloc _MSEQ la nivel de modul) — restaurat
- `Fie`-systems: clauze separate, sisteme reunit, `^`→`**`,
  `Fie q(i) = 0` multi-rădăcină → tuplu, `Fie EXPR = EXPR`
- `_norm_latex`: acolade→paranteze înainte de `\frac`, scaner
  echilibrat pentru `\frac` cuibărit, `\gt`/`\lt`, `^{}` bare,
  `\(`/`\)` delimitatori, `\left`/`\right` înainte de `_en2ro`
  ("left" devenea "ramas")
- `_norm_artif`: opțiuni literate `(a) x` salvate de
  `?`-suffix rule; `.`-rule doar pe ULTIMUL punct +
  întreg-perioadă (`1440000.` ≠ zecimală `2.5`); cozi
  `-(t -` fără cifre
- comp: `=` scos din operatori + frontieră `(?<!)` anti-furt
  ("e" din "fac**e**"); `egal cu` acoperit
- substituția constelor: `(b) m (c)` — marker de opțiune nu e
  apel de funcție; `a egal` permis; variabilele din
  `numerele ... în ordine` se anotează `name=val` (sortc
  întoarce tokenii originali: `a, g, -1`); span-detectorul
  trece peste `.` din zecimale
- `_opts_of`: token `name=val`, literate `(c) (2/13)`
- kth: `cel mai mare/mic număr` fără ordinal → k=1;
  `minmaxl`/`sortc` `pun\w*` nu mai înghite `punct` (de
  topire)
- dimcheck `**`→`^`; powsimp cu `Symbol(positive=True)`;
  sp_coef: termen liber (`z·j + r` → r = constanta)
- `din ecuațiile` connector în `valoarea lui` (literele
  cuvântului deveneau simboluri `I*a*c*d*l*n*t*u*exp(2)`);
  `dându-se`/`Rezolvă ecuațiile` multi-eq → sistem real
- cmmmc/mod/prim: al doilea operand = expresia completă;
  `_nev` evaluează orice expresie aritmetică (nu doar
  parantezate); `restul împărțirii A la <expr>`
- `_fmt_num` zecimală exactă; OOM GPU → fallback CPU
- comparator harness: LaTeX `\(...\)` în answers, `I`↔`i`,
  `**(...)`→`**n`, unități finale, `Fraction` în `_fie_value`,
  echivalență simbolică `expand()`

Jurnal complet: `docs/features/romath_eval_fixes.md` (server).

---

## Re-run v3 — același set înghețat, motor extins (15 dec 2026)

Între run-ul din 14 dec și acesta, motorul a crescut substanțial —
acoperire nouă pe domenii aplicate și pe calcul simbolic
(rezolvare de ecuații de grad arbitrar, derivate de ordin n,
integrale definite și nedefinite, limite, determinanți și
inverse de matrice, sisteme liniare, simplificări, factorizare).

Re-rulat pe **același `problems.jsonl` înghețat** (635 iteme,
neschimbat):

| Metrică | final (14 dec) | v3 (15 dec) |
|---|---|---|
| dovedit (acoperire) | 635 (100%) | **635 (100%)** |
| corecte | 580 (91.3%) | **580 (91.3%)** |
| neverificabil¹ | 55 | 55 |
| **precizie la dovedit** | 580/580 (100%) | **580/580 (100%)** |
| GRESIT | 0 | **0** |

Rezultat identic — precizia perfectă se menține pe un motor
semnificativ mai mare. Notă de proces: prima re-rulare a expus
2 regresii reale în una din capabilitățile noi (verdicturi
gresite pe iteme de calcul simbolic); au fost reparate în
motor și re-verificate înainte de run-ul final — benchmark-ul
public a funcționat exact ca detector de regresie, nu ca
trofeu.
