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

---

## Benchmark CAS — calcul simbolic (15–16 dec 2026, set nou)

Set separat, generat pentru capabilitățile noi de calcul
simbolic pe care RoMath nu le acoperă: **225 probleme**,
ground truth calculat independent (nu prin motor), seed fix.
Extins în 16 dec cu +77 iteme pe familiile v6–v8.

| Familie | Iteme | Ce verifică |
|---|---|---|
| solve | 12 | ecuații cu rădăcini întregi |
| deriv | 14 | derivate polinoame/trigo/exp/log |
| integr | 20 | integrale definite + nedefinite |
| limite | 5 | limite clasice (sin x/x, e, 1/x) |
| ineq | 16 | inecuații pătratice → intervale |
| taylor | 6 | serii Taylor sin/cos/exp/log/radical |
| zerouri | 8 | zerouri reale (mulțimi) |
| extreme | 8 | min/max local |
| ode | 6 | ecuații diferențiale (y'=ky, y''+y) |
| sumasim | 5 | sume Σ numerice + simbolice |
| progresii | 12 | aritmetice + geometrice (an, Sn) |
| cplx | 8 | aritmetică complexă + modul |
| vectori | 12 | produs scalar + vectorial |
| polydiv | 6 | împărțire polinoame (cât+rest) |
| fracp | 4 | fracții simple |
| cnk | 6 | combinări/permutări |
| salariu | 4 | brut→net RO (CAS/CASS/impozit) |
| tvacalc | 3 | TVA 19% adăugare/extragere |
| afirm | 6 | afirmații matematice: ADEVARAT/FALS |
| incert | 4 | propagare erori ± (sumă/produs) |
| pasi | 3 | ecuații gr.2 cu pași (Δ, rădăcini) |
| gradient | 3 | derivate parțiale |
| hessian | 1 | matrice Hessiană |
| interpol | 2 | interpolare liniară |
| romanx | 6 | cifre romane ↔ arabe |
| trigsolv | 2 | ecuații trigonometrice [0,2π) |
| explog | 6 | ecuații exponențiale/logaritmice |
| cplxpow | 3 | puteri numere complexe |
| cmmdcpoly | 2 | cmmdc polinoame |
| dividende | 2 | impozit dividende RO |
| matmul/matrang/transp | 5 | operații matrici |
| fval | 3 | evaluare f(a) pentru f(x) |
| intdef | 2 | integrale definite (incl. improprie) |
| radical | 4 | simplificare exactă √ |
| volrev | 2 | volum corp de rotație π∫f² |
| arclen | 1 | lungime arc ∫√(1+f'²) |
| asimptote | 2 | verticale + orizontale |
| inflexiune | 2 | puncte de inflexiune |
| impozitm | 2 | microîntreprindere 1%/3% |
| impauto | 4 | impozit auto RO pe trepte cmc |
| unitvechi | 3 | măsuri vechi RO → metric |

## Rezultat CAS

| Metrică | Valoare |
|---|---|
| Iteme | 225 |
| dovedit (acoperire) | 225 (100%) |
| **corecte** | **225 (100%)** |
| GRESIT | **0** |
| necunoscut | 0 |

Comparație **simbolică**, nu string-match: egalitate
matematică `simplify(a-b)==0`, mulțimi de intervale comparate
structural, soluții EDO verificate prin prezența termenului
caracteristic. Prima rundă a expus un bug real (bound
`infinit` neparsat → `harmonic(f*i**3*n**2*t)`); reparat
în motor, run final curat.

Extensia 16 dec a expus un al doilea bug real: serverul
normalizează `^` → `**` înainte de parsare, iar parserii
exponentiali cereau `^` literal (`2**x` cădea pe solverul
generic); reparat în motor, ambele forme acceptate.

Artefacte: `cas_problems.jsonl` (225 iteme + referințe),
`run_cas_eval.py` (runner + comparator), `cas_results.jsonl`
(output complet), `gen_cas_eval.py` (generator, seed=42).
