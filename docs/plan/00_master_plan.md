# VQEBD — Bővített mesterterv

| | |
|---|---|
| **Projekt** | VQEBD — Variational Quantum Eigensolver Benchmark & Dashboard |
| **Dokumentum** | `docs/plan/00_master_plan.md` |
| **Dokumentum-verzió** | 1.10.0 |
| **Dátum** | 2026-09-22 · 2026-09-25 (1.2.0) |
| **Szerző** | Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) |
| **Státusz** | Elfogadott — Fázis 0–4 lezárva (v0.7.1 javítókörrel), Fázis 5 végrehajtás alatt |
| **Alapdokumentum** | `quantum-benchmark-projektterv.md` (v0, 2026-09-22) |
| **Licenc** | MIT |

---

## 1. Dokumentum célja és viszonya az alaptervhez

Az alapterv (`quantum-benchmark-projektterv.md`) 10 fázisban írja le a projektet, fázisonként
célokkal, feladatokkal és elfogadási kritériumokkal. **Ez a dokumentum nem helyettesíti, hanem
bővíti azt**: rögzíti azokat a konkrét, mért adatokon nyugvó műszaki döntéseket, amelyeket az
alapterv szándékosan nyitva hagyott (pontos verziók, API-k, algoritmus-variánsok, adatséma,
hibahatárok).

A bővítés alapelve: **az alapterv minden elfogadási kritériuma érvényben marad, és
szigorodhat, de nem lazulhat.**

### 1.1 A bővítés forrása: előzetes műszaki felderítés (spike)

A terv részleteit nem feltételezésekre, hanem **négy körös, konténerben végrehajtott,
reprodukálható mérésre** alapoztuk. A teljes mérési jegyzőkönyv:
[`docs/testing/TR-000_spike.md`](../testing/TR-000_spike.md).

A spike öt olyan tényt tárt fel, amely az alapterv naiv értelmezése esetén a projekt
2–3. fázisában bukott volna meg. Ezeket az 5. és 6. fejezet részletezi.

---

## 2. Rendszercél és nem-cél

### 2.1 Cél (scope)

Konténerizált, reprodukálható Python-rendszer, amely:

1. kis molekulák (H2, LiH, BeH2) elektronszerkezeti alapállapoti energiáját számolja
   VQE-vel (Variational Quantum Eigensolver);
2. ugyanazt a számítást **három referenciaszinten** futtatja — egzakt (klasszikus),
   zajmentes szimulátor, zajos szimulátor/valódi QPU;
3. **hibaenyhítési stratégiákat** (error mitigation) alkalmaz és **egymással is
   összeveti** őket;
4. minden eredményt **strukturáltan, verziózottan, a szoftverkörnyezet rögzítésével**
   tárol;
5. az eredményeket interaktív dashboardon vizualizálja;
6. publikálható, DOI-val hivatkozható közösségi benchmark.

### 2.2 Nem-cél (out of scope)

| Nem célunk | Indoklás |
|---|---|
| Új hibaenyhítési módszer kutatása | A projekt *benchmark*, nem módszertani kutatás. |
| Nagy molekulák (>14 qubit) | Sem a szimulátor, sem a mai QPU nem ad értelmes eredményt. |
| Hibatűrő (fault-tolerant) algoritmusok | NISQ-korszakra szabott projekt. |
| Gerjesztett állapotok, dinamika | Későbbi ciklus (Fázis 10) lehet. |
| Saját optimalizáló-kutatás | SciPy-implementációkat használunk, referenciával. |

### 2.3 Tudományos pontossági cél

A kvantumkémiában a **kémiai pontosság** (chemical accuracy) a bevett hibahatár:

> **1 kcal/mol = 1.5936 × 10⁻³ Hartree ≈ 1.6 mHa**

Ez a projekt minden energiakülönbségre vonatkozó elfogadási kritériumának
viszonyítási alapja. (Forrás: Helgaker–Jørgensen–Olsen, *Molecular Electronic-Structure
Theory*; lásd [`docs/references.md`](../references.md).)

---

## 3. Architektúra

### 3.1 Rétegmodell (az alapterv háromrétegű modelljének finomítása)

```
┌───────────────────────────────────────────────────────────────────────┐
│  BEMUTATÁSI RÉTEG                                                     │
│  dashboard/  —  Streamlit                                             │
│  Csak olvas. Nem futtat kvantumszámítást. Nem ír adatbázist.          │
└────────────────────────────────┬──────────────────────────────────────┘
                                 │ load_results()  (read-only)
┌────────────────────────────────┴──────────────────────────────────────┐
│  ADATTÁROLÁSI RÉTEG                                                   │
│  src/vqebd/storage/  —  SQLite (kanonikus) + CSV/Parquet (export)     │
│  Sémaverziózott. Append-only. Minden rekord rögzíti a környezetét.    │
└────────────────────────────────┬──────────────────────────────────────┘
                                 │ save_result(record)
┌────────────────────────────────┴──────────────────────────────────────┐
│  VÉGREHAJTÁSI RÉTEG                                                   │
│                                                                       │
│  src/vqebd/chemistry/  molekula → fermionos H → qubit-Hamiltoni       │
│                        (PySCF + Qiskit Nature)                        │
│  src/vqebd/vqe/        ansatz + saját optimalizáló-hurok              │
│                        (Qiskit V2 primitívek + SciPy)                 │
│  src/vqebd/mitigation/ hibaenyhítési stratégiák (pluginok)            │
│  src/vqebd/backends/   backend-absztrakció (egzakt / Aer / QPU)       │
│  src/vqebd/experiment/ kombinációs mátrix bejárása, batch futtatás    │
└───────────────────────────────────────────────────────────────────────┘
```

### 3.2 Alapelv: a négy referenciaszint

A benchmark értelmezhetősége azon áll, hogy **minden mérésnek van egy nála
megbízhatóbb referenciája**. Négy szintet definiálunk:

| Szint | Jelölés | Mit ad | Zajforrás | Szerepe |
|---|---|---|---|---|
| **L0** | `fci` | Klasszikus egzakt megoldás (Full CI, PySCF) | nincs | A "fizikai igazság" az adott bázison. |
| **L1** | `exact_diag` | A **qubit**-Hamiltoni egzakt legkisebb sajátértéke | nincs | Igazolja, hogy a leképezés (mapping) helyes: L1 ≡ L0. |
| **L2** | `statevector` | VQE zajmentes állapotvektoron | csak ansatz-korlát | Megadja, mennyit veszítünk az ansatz miatt. |
| **L3a** | `shot` | VQE véges lövésszámmal, zaj nélkül | statisztikus | Elkülöníti a shot-zajt a hardverzajtól. |
| **L3b** | `noisy` / `qpu` | VQE zajos szimulátoron vagy QPU-n | statisztikus + hardver | A tényleges mérés. |

**Ez az alapterv legfontosabb bővítése.** Az alapterv három értéket említ (szimulált /
nyers hardver / mitigált hardver). A gyakorlatban ez nem elég a hibák szétválasztásához:
ha L3b eltér L0-tól, e három érték alapján nem tudjuk megmondani, hogy a leképezés, az
ansatz, a shot-zaj vagy a hardverzaj a felelős. Az L0–L3b lánc **mindegyik hibaforrást
külön számszerűsíti**:

```
E_L0 ──(mapping hiba)── E_L1 ──(ansatz hiba)── E_L2 ──(shot zaj)── E_L3a ──(hardver zaj)── E_L3b
                                                                                    │
                                                                        (hibaenyhítés)│
                                                                                    ▼
                                                                                E_mitigated
```

**Mért igazolás (spike, TR-000):** H2 / 0.735 Å / STO-3G esetén
`E_L0 = −1.13730604 Ha`, `E_L1 = −1.13730604 Ha` (eltérés 4.4 × 10⁻¹⁶),
`E_L2 = −1.13730604 Ha` (eltérés 7.6 × 10⁻¹⁵). Azaz a mapping és az UCCSD-ansatz
H2-re **gépi pontossággal egzakt** — minden ennél nagyobb eltérés zajból származik.

### 3.3 A platform mint önálló dimenzió

A referenciaszintek (L0–L3b) függőlegesen bontják a hibaforrásokat. A **platform**
vízszintesen: ugyanazt a szintet **több, egymástól független implementációval**
méri. Részletek: [ADR-0006](../adr/ADR-0006-tobbplatformos-architektura.md).

```
                    │  Qiskit          │  Cirq            │  Cirq / qsim
────────────────────┼──────────────────┼──────────────────┼──────────────────
 L2  egzakt         │ qiskit_statevector│ cirq_simulator  │ qsim
 L3a véges lövés    │ qiskit_aer_shot  │       —          │       —
 L3b zajos szim.    │ qiskit_aer_noisy │       —          │ qsim_noisy
 L3b valódi QPU     │ ibm_qpu          │       —          │       —
```

| Platform | Erőssége | Korlátja | Kvóta |
|---|---|---|---|
| **IBM Quantum (Qiskit)** | Valódi 100+ qubites QPU **és** lokális Aer szimulátor; a legnagyobb tananyag- és közösségi bázis | a QPU-hozzáférés kvótás | Open Plan: **10 perc / 28 nap**, 20 perc felhasználás után egyszeri **+180 perc / 12 hónap** |
| **Google Cirq** | Független implementáció, kétszeres pontosság (`complex128`) | nincs valódi hardver ebben a projektben; ~20 qubitig kényelmes | **nincs kvóta** |
| **qsim** | C++-ban optimalizált; **4–9× gyorsabb** a Cirqnél (mért, 12–24 qubit) | **egyszeres pontosság** (`complex64`, ~10⁻⁷ Ha) | **nincs kvóta** |

**Miért éri meg?** Három okból:

1. **Implementációfüggetlenség.** Egy benchmark, amelynek eredménye egyetlen
   könyvtár sajátossága lehet, nem benchmark. A `qiskit_statevector` és a
   `cirq_simulator` **2.2 × 10⁻¹⁵ Ha**-ra egyezik — ez a szimulátor-réteg
   független igazolása.
2. **Kvótavédelem.** A Fázis 2 hardveres kódja két kvótamentes platformon
   próbálható ki, mielőtt QPU-időt fogyasztana.
3. **Skálázás.** A Fázis 5 nagyobb rendszerei (LiH 10–12 qubit, BeH2 12–14 qubit)
   a qsimen nagyságrendekkel gyorsabban futnak.

**A pontosság mint benchmark-eredmény.** A qsim `complex64` aritmetikája
~10⁻⁷ Ha hibát ad — ez **négy nagyságrenddel** a kémiai pontosság alatt van,
tehát kémiailag jelentéktelen, de numerikusan mérhető. Ez nem a qsim hibája,
hanem tudatos pontosság–sebesség kompromisszum, és a benchmark egyik
**önálló eredménye**: megmutatja, hol érdemes a gyorsabb szimulátort választani.

#### 3.3.1 Hozzájárul-e a több platform a pontossághoz? — a mért válasz

A kérdés jogos, és a válasz árnyalt. Teljes kifejtés mérésekkel és ábrákkal:
[`docs/01m_multiplatform.md`](../01m_multiplatform.md). Röviden:

| Szempont | Hozzájárul? | Miért |
|---|---|---|
| Numerikus pontosság **javítása** | ❌ **Nem** | A platformok hibája korrelált (Qiskit ↔ Cirq: 2.2 × 10⁻¹⁵), a qsimé pedig szisztematikus kerekítés. Átlagolni félrevezető lenne. |
| **Bizalom** a szám helyességében | ✅ Igen | Két független kódbázis (IBM, Google) gépi pontossággal egyezik. |
| **Rejtett hibamódok** felderítése | ✅ **Igen, bizonyítottan** | Lásd az M13 megállapítást. |
| **Fizikai** helyesség igazolása | ❌ Nem | Ezt az L0 (PySCF Full CI) adja — független elmélet, független implementáció, nem egy negyedik szimulátor. |
| Kvótavédelem, skálázás | ✅ Igen | Két kvótamentes platform; a qsim 4–9× gyorsulás (mért, min-of-3 ismétlés, 12–24 qubit). |

**M13 — a konkrét hozadék.** A Fázis 1M felderítette, hogy a **gradiens-alapú
optimalizálók csendben téves minimumot találnak** egyszeres pontosságú
platformon. A SciPy véges-differencia lépésköze `√ε₆₄ ≈ 1.49 × 10⁻⁸`, a qsim
célfüggvény-zaja viszont `1.13 × 10⁻⁷` — **nagyobb a lépésköznél**, ezért a
becsült gradiens zajból származik (mért hiba: **8 nagyságrend**).

Mért következmény H2-re: az `SLSQP` a qsimen `1.5 × 10⁻²` Ha hibát ad (kémiai
pontosság fölött, „sikeresen konvergált" állapotban), a `Powell` viszont
`2.9 × 10⁻⁸`-at.

**Ez egyetlen platformon nem derülhetett volna ki:** Qiskiten és Cirqen mind a
nyolc vizsgált optimalizáló hibátlan. A hibamód a Fázis 1b (lövészaj) vagy a
Fázis 2 (hardverzaj) során bukkant volna elő — ott viszont már **IBM-kvótát
égetve**, és sikeres futásnak álcázva.

A felfedezés beépült a rendszerbe: a `vqebd.platforms` minden platformhoz mért
zajszintet és abból **számított** gradiens-biztonsági besorolást tárol, a
`run_vqe()` pedig futásidejű figyelmeztetést ad a veszélyes kombinációkra.

> **A lényeg:** a többplatformos futtatás nem *pontosabb számot* ad, hanem
> **megbízhatóbb tudást arról, hogy a szám helyes-e**.

---

## 4. Technológiai stack — a döntés és a kényszer

### 4.1 A kritikus felfedezés

> **A Mitiq 0.47.0 (a legfrissebb kiadás, 2025-09-09) `numpy<2.0.0`-ra épül, a Qiskit 2.x
> viszont `numpy>=2.0`-t követel. A kettő egy környezetben nem telepíthető.**

Gépi bizonyíték (pip resolver, python:3.11-slim konténer):

```
ERROR: ResolutionImpossible
    qiskit 2.5.2 depends on numpy<3 and >=2.0
    mitiq 0.47.0 depends on numpy<2.0.0 and >=1.22.0
```

A Mitiq `qiskit` extrája ezt meg is erősíti: `qiskit~=1.4.2`, `qiskit-aer~=0.17.0`.

### 4.2 A választott stack (a Mitiq-kompatibilis metszet)

| Csomag | Verzió | Miért pont ez |
|---|---|---|
| Python | **3.11** | Mitiq: `>=3.10,<3.13`. A 3.11 minden függőségnél bizonyított. |
| numpy | **1.26.4** | A Mitiq `<2.0` korlátja miatt; az utolsó 1.x kiadás. |
| scipy | **1.13.1** | numpy 1.26-tal bizonyítottan működő párosítás. |
| qiskit | **1.4.6** | Az utolsó, numpy 1.x-et engedő ág (2026-06-12, aktívan karbantartott). |
| qiskit-aer | **0.17.2** | `qiskit>=1.1.0`; zajos szimuláció + `from_backend`. |
| qiskit-nature | **0.7.2** | A 0.8.0 `numpy>=2`-t követel → kizárva. |
| qiskit-algorithms | *(nem pinnelt)* | A qiskit-nature tranzitív függősége; **nem hívjuk** (ADR-0002), ezért nem pinneljük. A Fázis 1 image-ében 0.4.0-ra oldódik fel; a tényleges verziót a `requirements.lock` rögzíti. |
| qiskit-ibm-runtime | **0.41.1** | Az utolsó, `qiskit>=1.4.1`-et engedő; **támogatja az `ibm_quantum_platform` csatornát**. |
| mitiq | **0.47.0** | Referencia-implementáció a ZNE keresztvalidációhoz. |
| **ply** | **3.11** | **Rejtett függőség** — a Mitiq qiskit↔cirq konverziója nélküle `ModuleNotFoundError`. |
| pyscf | **2.14.0** | Elektronszerkezeti driver + FCI referencia (L0). |
| **cirq-core** | **1.4.1** | A második platform (ADR-0006). Az 1.5.0+ `numpy>=1.25`-öt, az 1.7.0 `numpy~=2.1`-et követel → kizárva. Egyúttal a Mitiq `cirq-core<1.5.0` pinjével is kompatibilis. |
| **qsimcirq** | **0.22.1** | C++-ban optimalizált szimulátor, `cirq-core~=1.0`. **Egyszeres pontosságú** (`complex64`) — mért, dokumentált kompromisszum. |
| cirq-core | 1.4.1 | A Mitiq belső áramkör-reprezentációja (tranzitív). |

Ez a metszet **empirikusan feloldva és 13+8+11 lépéses funkcionális próbán átment**
(TR-000).

### 4.3 A `ply` eset — miért nem elég a `pip install mitiq`

A `mitiq[qiskit]` extra tartalmazza a `ply==3.11`-et, **de egyúttal
`qiskit-ibm-runtime~=0.37.0`-t is lepinnelne**, ami már nem támogatja az aktuális
IBM Quantum Platformot. Ezért a `ply==3.11`-et **közvetlen függőségként** vesszük fel,
az extrát nem használjuk. Ez a `requirements.txt`-ben kommentben is szerepel, mert
egy jövőbeli "takarítás" könnyen kitörölné.

### 4.4 Verziórögzítési politika

- A `requirements.txt` **kizárólag `==` pinneket** tartalmaz (tranzitív függőségekkel
  együtt, `requirements.lock` formájában), mert a reprodukálhatóság a projekt terméke.
- A Docker image **digest-tel** hivatkozik az alap-image-re, nem csak tag-gel.
- Minden eredményrekord eltárolja a futáskori `qiskit`, `qiskit-nature`, `qiskit-aer`,
  `mitiq`, `pyscf`, `numpy` verziót (Fázis 4 sémája).

---

## 5. A spike öt kritikus megállapítása

Ezek nélkül a projekt a 2–3. fázisban elakadt volna. Mindegyik mért, nem feltételezett.

### M1 — Mitiq × Qiskit 2.x inkompatibilitás
Lásd 4.1. **Következmény:** a stack Qiskit 1.4.6-ra rögzítve. **Kockázat:** a Qiskit 1.4
ág egyszer elavul. **Ellenintézkedés:** ADR-0002 (saját VQE-hurok V2 primitívekkel) a
kódot előre-hordozhatóvá teszi.

### M2 — A `ply` rejtett függőség
Lásd 4.3. A hiba `ModuleNotFoundError: No module named 'ply'` formában, **csak a Mitiq
qiskit-interfészének első használatakor** jelentkezik — vagyis pont a Fázis 3-ban,
a legdrágább ponton.

### M3 — A Mitiq konverzió eldobja az inaktív qubiteket
Mért: egy 5 qubites ISA-áramkör (FakeManilaV2-re transzpilálva, 2 aktív qubittel)
`from_qiskit()` után **2 qubites** cirq-áramkör lesz. Visszakonvertálva szintén 2 qubites.
Az 5 qubites, layout-tal ellátott observable ezért nem illeszkedik:

```
ValueError: The number of qubits of the circuit (2) does not match
            the number of qubits of the ()-th observable (5).
```

**Következmény:** a Mitiq-alapú ZNE-t **logikai szinten** kell alkalmazni (transzpilálás
*előtt*), és a fizikai leképezést az executorba kell tenni. Lásd ADR-0003.

### M4 — A saját folding és a Mitiq folding bitre egyezik
Kereszt-validáció (UCCSD/H2, `rz,sx,x,cx` bázis):

| scale factor λ | Mitiq `fold_global` kapuszám | Saját `fold_global` kapuszám | Egyezés |
|---|---|---|---|
| 1 | 23 | 23 | ✅ |
| 3 | 69 | 69 | ✅ |
| 5 | 115 | 115 | ✅ |

**Következmény:** biztonsággal használhatunk saját, ISA-biztos folding-implementációt
(ADR-0003), és a Mitiq megmarad **független referencia-implementációnak** — ez erősíti,
nem gyengíti a benchmark hitelességét.

### M5 — A readout-hiba ZNE-vel nem javítható
Mért readout-hibák FakeManilaV2-n: `[0.0353, 0.0219, 0.0964, 0.0144, 0.0186]`.
A unitáris folding **nem skálázza** a mérési hibát (a mérés nem unitáris), így a ZNE
szisztematikus maradékhibát hagy. **Következmény:** a `measurement mitigation` nem
opcionális extra, hanem a mitigációs mátrix önálló dimenziója (Fázis 3 bővítés).

### M6 (bónusz) — A FakeBackend-ek realisztikus zajmodellt adnak, kvóta nélkül
`AerSimulator.from_backend(FakeManilaV2())` valódi kalibrációs adatokból épít zajmodellt.
Mért ZNE-eredmény ezen (H2, UCCSD, Richardson λ∈{1,3,5}):

| | Energia (Ha) | Eltérés a referenciától |
|---|---|---|
| Referencia (L2) | −1.137306 | — |
| Nyers, zajos (L3b) | −1.121556 | **+15.75 mHa** |
| ZNE / Richardson | −1.136959 | **+0.35 mHa** ✅ kémiai pontosságon belül |
| ZNE / lineáris | −1.136357 | +0.95 mHa |
| ZNE / exponenciális | −1.136965 | +0.34 mHa |

> **Javítás (v0.7.1, TR-F03 v1.1.0):** a fenti táblázat a TR-000 spike *egyszeri,
> alacsony precizitású* mérése. A leszállított kóddal mérve a ZNE **torzítása**
> Richardsonnal +0.23 mHa ✅ (egzakt zajos várható érték). Egyetlen, 8192 lövéses
> futás **szórása** viszont 26 mHa, így egy futás önmagában nem ad kémiai
> pontosságot. Az Aer Estimator a readout-hibát nem modellezi (ADR-0003, 1. kieg.).

**Következmény:** a Fázis 2–3–5–6 teljes egészében kvótamentesen fejleszthető és
tesztelhető, a valódi QPU-t csak a végső validálásra tartjuk fenn. Ez az alapterv
"kvótavédelem" alapelvének a legerősebb megvalósítása.

---

## 6. Architektúra-döntések (ADR-ek)

A részletes indoklás külön fájlokban:

| ADR | Cím | Állapot |
|---|---|---|
| [ADR-0001](../adr/ADR-0001-technologiai-stack.md) | Technológiai stack rögzítése Qiskit 1.4.6-ra | Elfogadott |
| [ADR-0002](../adr/ADR-0002-sajat-vqe-hurok.md) | Saját VQE-hurok a `qiskit-algorithms` helyett | Elfogadott |
| [ADR-0003](../adr/ADR-0003-mitigacios-architektura.md) | Pluginalapú hibaenyhítés, saját ISA-biztos ZNE | Elfogadott |
| [ADR-0004](../adr/ADR-0004-adattarolas.md) | SQLite mint kanonikus tároló, sémaverziózással | Elfogadott |
| [ADR-0005](../adr/ADR-0005-determinizmus.md) | Determinizmus- és seed-politika | Elfogadott |
| [ADR-0006](../adr/ADR-0006-tobbplatformos-architektura.md) | Többplatformos architektúra: Qiskit ↔ Cirq ↔ qsim | Elfogadott |

---

## 7. Felülvizsgált fázisterv

Az alapterv 10 fázisa megmarad. A változások:

| Fázis | Alapterv szerint | Bővítés / szigorítás |
|---|---|---|
| **0** | Repó + Docker | + verziópolitika, CI-váz, licenc, hivatkozásjegyzék, ADR-keret |
| **1** | H2-VQE szimulátoron | + **L0/L1/L2 hármas keresztvalidáció** (FCI ↔ egzakt diag ↔ VQE), nem csak a ±0.01 Ha ablak. Szigorítás: **±1.6 mHa** (kémiai pontosság). |
| **1M** *(új)* | — | **Többplatformos validáció.** Ugyanaz a feladat Qiskiten, Cirqen és qsimen. Egy benchmark nem támaszkodhat egyetlen implementációra; részletek: ADR-0006. |
| **1b** *(új)* | — | **Zajos szimuláció FakeBackend-en.** Az alaptervben a Fázis 2 az első zajos futás; ez kvótát éget hibakereséssel. Beiktatunk egy kvótamentes zajos fázist. |
| **2** | Valódi hardver | Változatlan cél, de az 1b után már *validált* kóddal futunk rá. |
| **3** | Mitiq ZNE | + saját ISA-biztos ZNE, + measurement mitigation (M5), + extrapolátor-összehasonlítás, + Mitiq-keresztvalidáció (M4) |
| **4** | Adatséma | + sémaverzió, + környezet-ujjlenyomat, + provenance-mezők, + FAIR-elvek |
| **5** | Batch futtatás | + aktív tér (active space) redukció LiH/BeH2-re (mért indoklás: 4. fejezet táblázata), + **platform a kombinációs mátrix dimenziója**, + **ismétlésen alapuló statisztika** (N seed, t-CI, újramintavételezés, hibaköltségvetés — ADR-0007, [`phase_05.md`](phase_05.md)) |
| **6** | Automatizálás | + strukturált hibatárolás, + újrapróbálkozási politika, + hardver alapértelmezésben nincs ütemezve ([`phase_06.md`](phase_06.md), ADR-0008) |
| **7** | Dashboard | változatlan, 4 belső lépés; + reprodukálható build (a lock betartatása), + három adatforrás ([`phase_07.md`](phase_07.md), ADR-0009) |
| **8** | Konténerizáció | a dashboard egyparancsos, loopback-kötésű indítása; tiszta klónból igazolva ([`phase_08.md`](phase_08.md)) |
| **9** | Publikálás | + CITATION.cff, + Zenodo; + a GitHub CI zöldje, szabványos MIT-licenc (a `NOTICE` a harmadik felekről), közösségi fájlok, README-alapú telepítés igazolása ([`phase_09.md`](phase_09.md)) |
| **10** | Közösség | változatlan |
| **11** *(kísérleti ág, nem időrend)* | Heron-zajmodell validálása | a kalibrációból épített, kiolvasást is modellező zajmodell összevetése a hardverrel, a mérések a 600 s/28 nap keretbe darabolva; előre kimondott hipotézisek és döntési szabályok; **lezárva (`v1.1.0`, 2026-11-26): H1 elutasítva, H2 igaz** ([`phase_11.md`](phase_11.md), [`TR-F11`](../testing/TR-F11_heron_modell.md)) |
| **12** *(a kísérleti ág folytatása)* | Saját kiolvasási kalibráció | megjósolja-e a kalibrációból épített modell a gép nyers H₂-energiahibáját (±3,0 mHa, mindhárom geometria), ha a kiolvasási mátrixát ugyanabban a jobban magunk mérjük; pilot, majd egy 24 blokkos sorozat, előre commitolt előrejelzésekkel; adatcsomag (séma, CSV, áramkörök); **folyamatban: a terv jóváhagyva, a pilot lefutott (2026-12-09)** ([`phase_12.md`](phase_12.md)) |

Minden fázishoz **külön bővített tervdokumentum** készül (`docs/plan/phase_NN.md`)
**a megvalósítás megkezdése előtt**, és **külön tesztdokumentum-pár**
(`docs/testing/TP-FNN_*.md` tesztterv + `TR-FNN_*.md` mérési jegyzőkönyv) utána.
A `TR-000_spike.md` kivétel: az előzetes felderítés jegyzőkönyve, amelyhez nem
tartozik tesztterv.

---

## 8. Verziózási politika

### 8.1 Szoftververzió (Semantic Versioning 2.0.0)

`MAJOR.MINOR.PATCH`, ahol a fázislezárások a MINOR-t léptetik:

| Verzió | Mérföldkő |
|---|---|
| `0.1.0` | Fázis 0 lezárva |
| `0.2.0` | Fázis 1 lezárva |
| `0.3.0` | Fázis 1M lezárva |
| `0.4.0` | Fázis 1b lezárva |
| … | … |
| `1.0.0` | Fázis 9 lezárva (első publikált release, DOI) |

A `VERSION` fájl a forrás, a `CHANGELOG.md` a *Keep a Changelog* formátumot követi.

### 8.2 Adatséma-verzió

Független a szoftververziótól: `schema_version` mező minden rekordban
(`1`, `2`, …). Migrációk: `src/vqebd/storage/migrations/`.

### 8.3 Dokumentum-verzió

Minden `docs/` dokumentum fejlécében `Dokumentum-verzió` és `Dátum`.
A tervdokumentumok a végrehajtás közben nem íródnak át: ha a valóság eltér,
**új verzió készül, a régi megmarad**, és a változást a „Változásnapló" szakasz rögzíti.

### 8.4 Git-konvenciók

- Branch: `main` (védett), `phase/NN-rovid-nev` munkaágak.
- Commit: [Conventional Commits](https://www.conventionalcommits.org/) —
  `feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`.
- Tag: `v0.1.0` formátum, minden fázislezáráskor, annotált tag a fázis
  elfogadási kritériumának teljesülésével a tag-üzenetben.

---

## 9. Tesztelési politika

### 9.1 Teszt-piramis

| Réteg | Hol | Mit | Futásidő-cél |
|---|---|---|---|
| **Unit** | `tests/unit/` | Egy függvény, mockolt környezet. Nincs kvantumszimuláció. | < 5 s összesen |
| **Integration** | `tests/integration/` | Több modul együtt, szimulátorral. | < 120 s |
| **Validation** | `tests/validation/` | **Fizikai helyesség** ismert irodalmi értékekkel szemben. | < 300 s |
| **Manual / protocol** | `docs/testing/TR-*.md` | Valódi hardver — nem automatizálható. | — |

### 9.2 Dokumentumpár minden fázishoz

- **`TP-NNN_*.md` (Test Plan):** mit, miért, milyen kritériummal — *a megvalósítás előtt*.
- **`TR-NNN_*.md` (Test Report):** mi történt, milyen számok jöttek ki, mi tért el —
  *a megvalósítás után*, a tényleges kimenettel.

### 9.3 Többkörös hibakeresés (az 5. felhasználói követelmény)

Minden fázis lezárása előtt **három kör**:

1. **Kör 1 — funkcionális:** teljesül-e az elfogadási kritérium?
2. **Kör 2 — robusztussági:** határesetek, hibás bemenetek, determinizmus
   (ugyanaz a seed ⇒ ugyanaz az eredmény), ismételt futtatás.
3. **Kör 3 — keresztvalidáció:** független úton is kijön-e ugyanaz?
   (pl. PySCF FCI ↔ Qiskit egzakt diagonalizáció; saját ZNE ↔ Mitiq ZNE)

A három kör eredménye a `TR-NNN` jegyzőkönyvben külön szakaszként jelenik meg.

### 9.4 Statikus ellenőrzés

`ruff` (lint + format), `mypy` (típusellenőrzés a `src/vqebd/` felett).
CI-ben kötelező, `make check` néven helyben is futtatható.

---

## 10. Determinizmus és reprodukálhatóság

| Véletlenforrás | Kezelés |
|---|---|
| Szimulátor lövések | `seed_simulator` minden futtatásban, rekordba mentve |
| Transzpiláció | `seed_transpiler` rögzítve |
| Optimalizáló kezdőpont | Explicit `x0` (alapértelmezés: nullvektor = Hartree–Fock állapot) |
| Sztochasztikus optimalizálók (SPSA) | `seed` paraméter, rekordba mentve |
| Mitiq véletlen folding | `seed` paraméter |
| Python hash | `PYTHONHASHSEED=0` a konténerben |

**Elvárás:** azonos seed + azonos verziók ⇒ **bitre azonos** energia szimulátoron.
Ez a Fázis 1 egyik automatikus tesztje lesz.

---

## 11. Kockázatnyilvántartás

| # | Kockázat | Hatás | Val. | Ellenintézkedés | Állapot |
|---|---|---|---|---|---|
| R1 | Mitiq ↔ Qiskit 2.x inkompatibilitás | Magas | **Bekövetkezett** | Stack Qiskit 1.4.6-ra rögzítve (ADR-0001) | Kezelve |
| R2 | Mitiq konverzió qubit-vesztés | Magas | **Bekövetkezett** | Saját ISA-biztos ZNE (ADR-0003) | Kezelve |
| R3 | IBM kvóta kimerül hibakereséssel | Magas | Közepes | Fázis 1b: FakeBackend-es fejlesztés (M6) | Kezelve |
| R4 | A Qiskit 1.4 ág elavul | Közepes | Magas (hosszú táv) | Saját VQE V2 primitívekkel → előre-hordozható (ADR-0002) | Figyelt |
| R5 | IBM Runtime API-változás | Közepes | Közepes | Backend-absztrakció; runtime-hívás egy modulba zárva | Figyelt |
| R6 | ZNE nem javít (readout-hiba) | Alacsony | **Bekövetkezett** | Measurement mitigation külön dimenzióként (M5) | Kezelve |
| R7 | Barren plateau nagyobb molekulánál | Közepes | Közepes | Aktív tér redukció; UCCSD + HF kezdőállapot | Figyelt |
| R8 | pyscf nem fut Windows-on natívan | Alacsony | **Bekövetkezett** | Minden számítás konténerben (Linux) | Kezelve |
| R9 | Egyetlen implementációra támaszkodó benchmark | Magas | Közepes | Platform-dimenzió: Qiskit ↔ Cirq ↔ qsim (ADR-0006) | Kezelve |
| R10 | Qubit-sorrend (endianness) eltérése Qiskit és Cirq között | **Magas** | **Bekövetkezett** | Mátrixszintű konverziós teszt; `reversed(qubits)` rögzítve (ADR-0006) | Kezelve |
| R11 | A qsim egyszeres pontossága félrevezeti az összehasonlítást | Közepes | **Bekövetkezett** | Platformonkénti tolerancia; a rekord tárolja a pontosságot | Kezelve |
| R12 | Az IBM Open Plan kvótája (10 perc / 28 nap) kimerül | Magas | Közepes | Fázis 1M + 1b: két kvótamentes platform; `VQEBD_ALLOW_HARDWARE=false` alapértelmezés | Figyelt |
| R13 | A szimulált mintavételi zaj nem független (közös eltolás) | **Magas** | **Bekövetkezett** (v0.3.0–v0.7.0) | Saját, hívásonként továbblépő RNG (v0.7.1); TC-1B10 és TC-506 regressziós tesztek | Kezelve |
| R14 | Zajos VQE végső energiája: egyetlen húzás (nagy szórás), ill. az előzmény-minimum kiválasztási torzítása (−20…−37 mHa, H₂) | Közepes | Mérve (Fázis 5) | Független újramintavételezés θ_opt-ban (ADR-0007 D2); a minimumot nem közöljük | Kezelve |
| R15 | Az UCCSD mélysége H₂-n túl a zajos szinteket értelmetlenné teszi (172+ CX) | Magas | **Bekövetkezett** (phase_05.md 2.) | A zajos szintek ezt a falat *mérik*; hardverhatékony ansatz → Fázis 6+ | Figyelt |
| R16 | Az Aer Estimator nem modellezi a readout-hibát (az L3b optimistább a hardvernél) | Közepes | **Bekövetkezett** (ADR-0003, 1. kieg.) | Dokumentálva; Sampler-alapú becslő → Fázis 6 | Figyelt |

---

## 12. Fogalomtár

| Rövidítés | Jelentés |
|---|---|
| VQE | Variational Quantum Eigensolver |
| UCCSD | Unitary Coupled Cluster, Single & Double excitations |
| HF | Hartree–Fock |
| FCI | Full Configuration Interaction (egzakt az adott bázison) |
| STO-3G | Slater-Type Orbital, 3 Gaussian — minimális bázis |
| JW | Jordan–Wigner leképezés |
| ZNE | Zero-Noise Extrapolation |
| PEC | Probabilistic Error Cancellation |
| ISA | Instruction Set Architecture — a backend natív kapukészletére transzpilált áramkör |
| Ha | Hartree (atomi energiaegység), 1 Ha = 27.211386 eV |
| mHa | milli-Hartree = 10⁻³ Ha |
| QPU | Quantum Processing Unit |
| NISQ | Noisy Intermediate-Scale Quantum |
| qsim | A Google C++-ban írt, nagy teljesítményű állapotvektor-szimulátora |
| endianness | A qubitek helyiérték-sorrendje; Qiskit little-endian, Cirq a `qubit_order` elejét tekinti legnagyobb helyiértékűnek |

---

## 13. Változásnapló

| Verzió | Dátum | Változás |
|---|---|---|
| 1.0.0 | 2026-09-22 | Első kiadás. Alapterv bővítése a TR-000 spike mérései alapján. |
| 1.1.0 | 2026-09-22 | **Platform-dimenzió bevezetése** (3.3. fejezet, ADR-0006): Qiskit ↔ Cirq ↔ qsim. Új Fázis 1M. Stack bővítve `cirq-core 1.4.1` és `qsimcirq 0.22.1` csomagokkal. R9–R12 kockázatok felvéve. |
| 1.2.0 | 2026-09-25 | v0.7.1 javítókör (M6-jegyzet); Fázis 5: ismétlésen alapuló statisztika (ADR-0007), Q3 megválaszolva (frozen-core aktív tér, `phase_05.md` 2.). R13–R16 kockázatok felvéve. |
| 1.3.0 | 2026-11-02 | Fázis 5 lezárva (v0.8.0/v0.8.1). Fázis 6 terve ([`phase_06.md`](phase_06.md), ADR-0008): hibatárolás, osztályozott újrapróbálás, hardver alapértelmezésben nem ütemezett (K7 tanulsága). |
| 1.4.0 | 2026-11-02 | Fázis 6 lezárva (v0.9.0): hibatárolás (séma v3), osztályozott újrapróbálás, ütemező; ADR-0008 elfogadva. Terv-eltérés: a batch szintű kvótakapu a megvalósítás során pótolva ([`TR-F06`](../testing/TR-F06_automatizalas.md) 3.). |
| 1.5.0 | 2026-11-02 | Fázis 7 terve ([`phase_07.md`](phase_07.md), ADR-0009). Előmérés: a Streamlit rejtett `pyarrow`/NumPy-ütközése (`pyarrow==25.0.0`), a `requirements.lock` nincs betartatva a buildben (21/71 eltérés). |
| 1.6.0 | 2026-11-02 | Fázis 7 lezárva (v0.10.0): négy nézetes dashboard, három adatforrás, a lock betartatása a buildben; ADR-0009 elfogadva. Terv-eltérés: a `pyarrow==25.0.0` pin hibásnak bizonyult, a helyes 24.0.0 ([`TR-F07`](../testing/TR-F07_dashboard.md) 3.). |
| 1.7.0 | 2026-11-02 | Fázis 8 lezárva (v0.11.0): `dashboard` Compose-szolgáltatás (csak hurokcím), egyparancsos indítás, tiszta klónból és gyorsítótár nélkül igazolva; minden README és dokumentum átvilágítva ([`TR-F08`](../testing/TR-F08_konteneres_rendszer.md)). |
| 1.8.0 | 2026-11-02 | Fázis 9 terve és megvalósítása (v1.0.0, [`phase_09.md`](phase_09.md)): a CI hibájának javítása, licenc/NOTICE szétválasztása, közösségi fájlok, kiadási útmutató. A kiadás és a DOI jóváhagyásra vár. |
| 1.9.0 | 2026-11-02 | A v1.0.0 kiadás után: szakirodalmi pozicionálás ([`10_literature_positioning.md`](../10_literature_positioning.md)), MI-felhasználási nyilatkozat ([`AI_DISCLOSURE.md`](../../AI_DISCLOSURE.md)), és a Fázis 11 terve ([`phase_11.md`](phase_11.md)): a hardveres mérések a gördülő 28 napos ingyenes keretbe darabolva. Hardveres futtatás nem történt. |
| 1.10.0 | 2026-12-09 | A fázistáblázat frissítve: a Fázis 11 lezárva (`v1.1.0`), új sor a **Fázis 12**-nek (saját kiolvasási kalibráció; a terv jóváhagyva, a pilot lefutott — [`phase_12.md`](phase_12.md)). |

---

*Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc*
