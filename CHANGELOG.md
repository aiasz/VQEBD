# Változásnapló

A projekt minden lényeges változása ebben a fájlban szerepel.

A formátum a [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) ajánlást
követi, a verziózás a [Semantic Versioning 2.0.0](https://semver.org/) szerint történik.
A `MINOR` verzió minden lezárt projektfázisnál lép
(lásd [`docs/plan/00_master_plan.md`](docs/plan/00_master_plan.md), 8.1).

---

## [Unreleased] — Nem kiadott

### Hozzáadva
- **Fázis 12 — a pilot (P0) mérése** (2026-12-09, `ibm_kingston`, a szerző külön jóváhagyásával; 67 QPU-s, a keret 208 → 275 s): egy Sampler-job 17 áramkörrel és a híd-mérés két Estimator-jobja. Az előrejelzés-fájl commitja megelőzte a jobot; az önellenőrzés átment. Eredmények a terv 5.7 fejezetében: a saját kiolvasási mátrix irányonként jelentősen eltér a közölt adattól; a Sampler költsége 0,285 ms/lövés; a szolgáltató **nem a beküldés sorrendjében** futtat (a kalibráció a H₂-méréssel összefésülve készül); a késleltetést és a tükör-áramkört elfogadja; a Sampler és az Estimator a zajon belül ugyanazt méri. A pilot egyetlen blokk: a gép − modell eltéréséből következtetés nem vonható le, és a próbába nem számít bele. Adatok: [`docs/figures/data/f12/`](docs/figures/data/f12/README.md).
- **Fázis 12.A-teljes — elemző kód és adatcsomag** (2026-12-09; kvóta nélkül; terv: [`docs/plan/phase_12.md`](docs/plan/phase_12.md) 10. fejezet, K6–K9; a K9-ből a szakirodalmi kiegészítés még hátravan):
  - `vqebd.heron_jit_analysis` + `scripts/analyze_heron_jit.py` — a H12 (a Fázis 11 `tost_equivalence` függvényével), a megállási szabály és az F1–F8 leíró eredmények, **a sorozat előtt megírva**, mesterséges sorozaton tesztelve; az elemzés megáll, ha egy előrejelzés-fájl a beküldés óta megváltozott; a pilot soha nem kerül a próbába.
  - `scripts/heron_jit_running_model.py` — a modell újraszámolása a job indulásakor érvényes (történeti) kalibrációval (F8; csak olvasás).
  - `vqebd.heron_jit_power` + `scripts/heron_jit_power.py` — a terv 3. fejezetének számításai tesztelt formában; az újraszámolt értékek egyeznek a tervvel ([`design_checks.json`](docs/figures/data/f12/design_checks.json)).
  - **Adatcsomag:** JSON Schema a blokk- és előrejelzés-fájlokhoz, angol mezőleírás és `README` ([`f12/`](docs/figures/data/f12/README.md)); lapos CSV-export (`scripts/export_f12_tidy.py`), amelyből az energia a projekt kódja nélkül visszaszámolható; az áramkörök QPY-másolata; **a Fázis 11 adata is** leírva és exportálva ([`f11/SCHEMA.md`](docs/figures/data/f11/SCHEMA.md)), a kiadott fájlok bájtra változatlanok (`SHA256SUMS`).
  - [`TP-F12`](docs/testing/TP-F12_heron_jit.md) — a Fázis 12 tesztterve.
  - **A befagyasztás előtti végső ellenőrzés** (2026-12-09, a szerző kérésére; terv 2.1.1, 5.7 fejezet vége): a pilot mentett kiértékelése a nyers gyakoriságokból a mostani kóddal pontosan újraszámolható; a futáskori kalibrációt lekérdező szkript a valódi felületen a P0-ra lefutott (csak olvasás; az áramkörök kivonata egyezik). Két hiány javítva az elemző kódban, teszttel: (1) ha a 10. blokk utáni szabály megállít, a H12 ítélete a további blokkoktól függetlenül „nem igazolható” (`not_demonstrable`, terv 7/3) — eddig az ítélet a megállástól függetlenül számolódott; (2) az elemzés minden blokk mentett kiértékelését újraszámolja a nyers gyakoriságokból, és eltérésnél megáll. A mérő kód, a kiértékelő függvény és a protokoll nem változott.
- **Fázis 12.A-javítás — a befagyasztás előtti részletes átnézés és a megállapítások lezárása** (2026-12-09; kvóta nélkül; terv 2.2.0: [`docs/plan/phase_12.md`](docs/plan/phase_12.md) 5.8 fejezet, K11–K14). A szerző az első, „minden rendben” eredményű ellenőrzés után részről részre menő átnézést kért, a publikálhatóságot kiemelve, majd a három javításcsoport mindegyikének elkészítése mellett döntött. Három független MI-ellenőrző a mérő kódot, a statisztikát és a tervet nézte át; számítási vagy mérési hibát nem találtak, de a futtatóban egy adatvesztési utat, a szabályszövegben több kiskaput igen. **A kérdés, a ±3,0 mHa mérce, a modell, a 24 blokk, a megállási szabály, az áramkörök, a kiértékelő függvény és a protokoll ujjlenyomata nem változott.**
  - **Futtató** (`scripts/run_heron_jit_blocks.py`): helyreállító mód (`--recover`) — a szolgáltatónál lefutott jobot az azonosítójával kéri le, vagy a mentett gyakoriságokból fejezi be a blokkot, beküldés nélkül (lefutott jobot nem mérünk újra); külön kilépési kódok (3: bukott önellenőrzés, 4: kiértékelési hiba, 5: nem érkezett eredmény); bukott önellenőrzés után a következő blokk megtagadva; a blokkfájl rögzíti a tényleges végrehajtási beállításokat, a szoftververziókat és a korábbi kísérleteket; az áramkörök kivonatjegyzéke ([`circuits/MANIFEST.json`](docs/figures/data/f12/circuits/MANIFEST.json), a pilot áramköreiből) — eltérő áramkörrel sorozatblokk szárazfutásban sem fut; a naiv jóslat csak minden korábbi blokk kimenetéből készülhet.
  - **Elemző** (`scripts/analyze_heron_jit.py`, `vqebd.heron_jit_analysis`): befejezetlen sorozatra nincs ítélet („folyamatban”); a korai lezárás csak írásos nyilatkozattal (`SERIES_ENDED.json`), a négy felsorolt külső ok egyikével, a határnapra (2027-04-30) hivatkozva csak a határnap után; a próbába csak szabályos nevű, egyedi jobú, időrendben álló, átment önellenőrzésű blokk kerül; a mentett kiértékelés minden száma újraszámolva; nyolc előre megnevezett, **leíró** érzékenységi vizsgálat (É1–É8: a másik kalibrációs készlet, szakaszátlagos intervallum, autokorreláció és trend, Hodges–Lehmann-becslő, egy blokk elhagyása, kapuzaj nélküli összehasonlító modell, a két kalibrációs készlet homogenitása, páratlan–páros különbség).
  - **Terv 2.2.0:** kimondja, hogy a H12 a modell kapu- és koherenciarészét teszteli; hogy a pilot két saját kalibrációs készlete nem egyezik (p ≈ 0,02), és ez hogyan hat a modellre; az érvényes adat, a megismételhető blokk, a beküldés időzítése és a korai lezárás szabályát; az É2 várható viselkedését (hibátlan modell és független blokkok mellett is az esetek ~23%-ában figyelmeztet); új korlátok: R19–R21.
  - **Ellenőrzés:** az új őrök teszt-először készültek, rontásos próbával (a futtatóé 28/28, az elemzőé 50/51 — az egy kimaradt rontás hatástalan volt, két valódival pótolva —, a lezárási nyilatkozat két utólagos őréé 5/5); **közös főpróba virtuális eszközön**: a futtató és az elemző együtt, két teljes, 24 blokkos menetben (elveszett eredmény, bukott önellenőrzés, hibára futott job, kiértékelési hiba; a megállási szabály mindkét kimenetele; hat ellenpróba); a helyreállítás útja a valódi felületen, a pilot kész jobján, csak olvasással (0 QPU-s). Részletek: [`TP-F12`](docs/testing/TP-F12_heron_jit.md) 1.1.0, TC-1221–1229. A virtuális eszköz nem az `ibm_kingston`; hogy a szolgáltató meddig őrzi egy lefutott job eredményét, előre nem ellenőrizhető.
- **Fázis 12.A-min — a pilot kódja** (2026-12-09; kvóta nélkül, hardveres futtatás nem történt; terv: [`docs/plan/phase_12.md`](docs/plan/phase_12.md) 10. fejezet, K1–K5):
  - `vqebd.heron_jit` — a Fázis 12 protokollja; a blokk 17 áramköre (saját kiolvasási kalibráció a mérés előtt és után, H₂-mérés Z- és X-bázisban, tükör-áramkör, koherencia-próba); a pár 4 × 4-es kiolvasási mátrixa a gyakoriságokból; energia a bitstring-gyakoriságokból; egzakt (mintavétel nélküli) modellszámítás; az előrejelzés-fájl és a blokk kiértékelése mint ennek és a mért gyakoriságoknak a rögzített függvénye.
  - `vqebd.git_state` — a commitolt előrejelzés-fájl ellenőrzése `git` program nélkül (a futtató konténerben nincs `git`).
  - `scripts/run_heron_jit_blocks.py` — blokkfuttató egyetlen Sampler-jobbal: `--dry-run`, 80%-os kvótakapu, beküldés csak commitolt, feltöltött és friss előrejelzés-fájllal, azonnali mentés (gyakoriságok és lövésenkénti bitek), önellenőrzés, a pilot híd-mérése.
  - Tesztek: konvenció-teszt az Aer saját, qubitenként eltérő és aszimmetrikus kiolvasási hibájával (a felcserélt qubitekkel vagy megfordított iránnyal számoló változat elbukik); zárt hurok „virtuális eszközzel”; az egzakt modell egyezése a Fázis 11 mintavételes modelljével; a futtató védelmei. A tesztek rontásos próbája két gyenge tesztet mutatott ki (az optimális paramétereknél egy hibás inverz is jó eredményt adott) — általános paraméterű esetekkel megerősítve.
- **Zenodo verzió-DOI a `v1.1.0` kiadáshoz** (2026-11-26): [`10.5281/zenodo.24560414`](https://doi.org/10.5281/zenodo.24560414) a koncepció-DOI [`10.5281/zenodo.23886002`](https://doi.org/10.5281/zenodo.23886002) alatt; beírva a README-be (HU/EN) és a `CITATION.cff`-be. A rekord szerzője csak Kormos Attila, a licenc MIT, a leírás a `CITATION.cff` összefoglalója (az `AI_DISCLOSURE.md`-re hivatkozik).
- **README: kapcsolati sor** (a szerző kérésére, HU/EN): a fejlécben és a hivatkozási szakaszokban a szerző e-mail-címe.

### Javítva
- **`AI_DISCLOSURE.md` 1.2.1** (a szerző kifogása nyomán): a kiegészítő C9 mérési napot az 1.2.0 tévesen az MI javaslataként írta le — a szerző javasolta. A „Ki mit végzett” táblázat két új sora konkrétan megnevezi a szerző Fázis 11-es munkáját (a menet közbeni problémák megoldása és döntések; a blokkonkénti jóváhagyás, a kiadás előtti átnézés elrendelése, a végleges jegyzőkönyv saját átnézése és az abból született nyolc kérdés); a README MI-szakasza (HU/EN) ehhez igazítva. A már archivált `v1.1.0` Zenodo-csomag nem változik.

### Tervezett
- **K8** — a qsim platformtűrés méret-függő pontosítása (több mérési pont után).
- **D3** — szimulátoros GitHub Actions ütemezés.
- Külön, kisebb dashboard-image; a körméret (és CX-szám) tárolása (séma v4); platformonkénti bontás a dashboardon;
  böngészős képernyőképek; telepítés másik gépen vagy VM-en; valódi, független külső telepítési próba.
- **Fázis 10** — közösségi visszacsatolás (bejelentések, Metriq-beküldés, új ciklusok).
- **Fázis 12** — a szerző által 2026-12-09-én jóváhagyott terv: [`docs/plan/phase_12.md`](docs/plan/phase_12.md) (2.2.0; a 2.2.0 változtatásai és a protokoll befagyasztása a szerző jóváhagyására várnak).
  Fő kérdés: az ugyanabban a jobban, a méréssel egy időben mért saját kiolvasási kalibrációval a zajmodell megfelel-e a
  Fázis 11 mércéjének (±3,0 mHa mindhárom geometrián). A pilot lefutott; hátra: a protokoll befagyasztása (a szerző
  jóváhagyásával), majd egy 24 blokkos sorozat 2027 januárjától. Emellett:
  aszimmetrikus kiolvasás a modellben, lövésenkénti bitstringek mentése, koherencia-próba (javaslatok: TR-F11 20–21.).

---

## [1.1.0] — 2026-11-26

**Fázis 11 — a kalibrációból épített Heron-zajmodell validálása valódi hardveren: negatív eredmény.** MI-vel készített kísérlet: a szerző kezdeményezte, irányította és blokkonként engedélyezte; a kódot, a tervet, az elemzést és a dokumentációt az MI (Claude, Anthropic) írta — lásd [`AI_DISCLOSURE.md`](AI_DISCLOSURE.md). *AI-assisted work; see `AI_DISCLOSURE.md`. Phase 11 pre-specified a test of whether a noise model built from IBM's published calibration predicts the raw hardware error of the two-qubit H₂ VQE on `ibm_kingston` within ±3.0 mHa; the primary hypothesis was rejected (equivalence only at 2.0 Å).*

Az előre rögzített protokoll (`protocol-f11-frozen`, 2026-11-02) szerint 1 pilot + 8 megerősítő + 1 kiegészítő blokk futott (2026. nov. 2–26., `ibm_kingston`, fix qubitpár [1, 2], 408 QPU-s, a keret végig ≤ 80%). **H1 elutasítva**: a ±3,0 mHa-en belüli átlagos egyezést csak a 2,0 Å-nél sikerült kimutatni (0,735 Å +7,48 mHa, 90% CI [−0,09; +15,05]; 1,5 Å +2,76 [−1,93; +7,45], határozatlan; 2,0 Å −0,16 [−2,56; +2,23]); **H2 teljesült** (a kiolvasási hiba modellezése lényeges); a 11.E az előre kimondott szabály szerint elmarad. Jegyzőkönyv: [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 1.0.0; terv: [`phase_11.md`](docs/plan/phase_11.md).

**Ismert korlátok:** egy eszköz, egy qubitpár, H₂, 8 (+1) blokk; a terv, a kód és az elemzés MI-vel készült, nem lektorált, külső előregisztráció nincs (a rögzítés a git-címke); a modell a kiolvasási hibát szimmetrikusnak vette; a blokk utáni kalibrációs pillanatkép a gyorsítótárból származott, ezért nem informatív (TR-F11 18., 22.).

### Javítva (a kiadás előtti átnézés, 2026-11-26)
- **A „blokk utáni” kalibrációs pillanatkép a gyorsítótárból származott** (`properties()` paraméter nélkül): mind a 10 blokkban a blokk előttinek a másolata, ezért a „kalibráció előtte és utána azonos” megállapítások nem informatívak. A mért adatot és az elemzést nem érinti (a modell a blokk előtti pillanatképből épült; a történeti rekonstrukció mind a 9 blokknál egyezik). Javítva: `calibration_snapshot(…, refresh=True)` ([`TR-F11`](docs/testing/TR-F11_heron_modell.md) 22.1).
- **A futtató** valódi futtatásnál a protokoll gépétől, lövésszámától, seedjétől és ismétlésszámától eltérő kapcsolót elutasítja, a seedet és az ismétlésszámot rögzíti; mindkét szint qubitpárját és ISA-áramkörét ellenőrzi; megszakadt kísérlet részleges mentése mellett nem indul. **Az elemző szkript** ellenőrzi a bemenetet (egyedi nevek, név–kind, gép / lövésszám / qubitpár, véges értékek, geometriák); az `analyze` nem változott. A meglévő adat ezeknek mind megfelel.
- **A TR-F11 helyesbítései** (1.0.1, 22. szakasz): a TOST-eredmény megfogalmazása (nem sikerült kimutatni ≠ a modell bizonyítottan téved; az 1,5 Å határozatlan), a „rendszeresen alulbecsüli” túlzás, egy téves fizikai értelmezés („koherencia”), kiegészített korrelációk és korlátok (függetlenség, sodródás), valamint 14 kisebb számszerű és időponti hiba.
- `debug.log` a `.gitignore`-ban (helyi, gépfüggő napló).

### Mért
- Teljes tesztkészlet a repóval: 891 teszt, 1 kihagyott (a GPL-es mitiq nincs az image-ben); a CI-ben 890 zöld.

### Hozzáadva — időrendi napló

*A bejegyzések a munka közben, a legújabbtól a legrégebbiig készültek; a bennük szereplő „még nem”, „következik” és „ütemterv” megjegyzések az adott napi állapotot írják le. A végleges eredmény a fenti összefoglaló és a [`TR-F11`](docs/testing/TR-F11_heron_modell.md).*

- **Zenodo DOI** a `v1.0.0` kiadáshoz: koncepció-DOI [`10.5281/zenodo.23886002`](https://doi.org/10.5281/zenodo.23886002) (a projekt minden verziójára), verzió-DOI [`10.5281/zenodo.23886003`](https://doi.org/10.5281/zenodo.23886003) (a `v1.0.0` pillanatképe). A `CITATION.cff` (`doi`, `identifiers`) és a README (jelvény, hivatkozási blokk, HU és EN) tartalmazza. A Zenodo-rekord szerzője: Kormos, Attila; licenc: MIT.

- **MI-felhasználási nyilatkozat** ([`AI_DISCLOSURE.md`](AI_DISCLOSURE.md), HU/EN): pontosan rögzíti, hogy a projekt MI-vel készített kísérlet, ki mit végzett, mely modellek (a commitok `Co-Authored-By` sorai alapján), mi **nem** ellenőrzött (nincs független lektorálás és replikáció), a dokumentált MI-hibákat, és cikkbe szánt szövegjavaslatot. Jelölve: README (HU/EN banner és szakasz), `CITATION.cff` (`message`, `abstract`), `docs/09_publishing.md` (kötelező ellenőrzőpont).
- **Szakirodalmi pozicionálás** ([`docs/10_literature_positioning.md`](docs/10_literature_positioning.md)): a hasonló VQE- és hibaenyhítési benchmarkok áttekintése, nyíltan **nem szisztematikus** (S1–S6 korlátok), kivonat- és metaadat-szinten. Megállapítás: a VQEBD módszerei ismertek; a kiválasztási torzítás, a lövésszám-függő optimalizáló-sorrend és a kiolvasási hibaenyhítés haszna független forrásokkal egyező; nyitott kérdésnek *látszik* a kalibrációból épített Heron-zajmodell validálása VQE-energián.
- **`docs/references.md` 1.2.0**: +20 gépileg DOI-validált tétel (összesen 59, ebből 57 DOI-validált); a `scripts/gen_references.py` bővítve.

- **Fázis 11 terve (jóváhagyva 2026-11-02; δ = 3,0 mHa, {0,735; 1,5; 2,0} Å, 8 blokk/2 naponként; a θ-scan és a külső regiszter elhagyva)** ([`docs/plan/phase_11.md`](docs/plan/phase_11.md)): a kalibrációból épített Heron-zajmodell validálása; előzetes (felderítő) mérés kvóta nélkül (a kiolvasást modellező becslő mind az 5 meglévő hardveres nyers ponttal \|z\| < 2 egyezést ad); előre kimondott hipotézisek és döntési szabályok; a hardveres mérések blokkokra darabolva a 600 s / 28 napos keretbe (az 1. ablakban ~388 s ≤ 480 s). **Hardveres futtatás nem történt.**

- **Fázis 11 / 11.A — kód (kvóta nélkül)**: `vqebd.heron_model` (kalibrációból épített Heron-modell kiolvasási hibával és anélkül, kalibrációs pillanatkép, befagyasztott protokoll ujjlenyomata), `vqebd.heron_analysis` (TOST, H1–H4 döntési szabály, szintetikus adaton tesztelve), `vqebd.hardware.assert_block_within_budget` (a használat blokk után sem lépheti át a keret 80%-át), `scripts/run_heron_blocks.py` (egy hardveres blokk; `--dry-run`; csak `VQEBD_ALLOW_HARDWARE=true` + `FROZEN` mellett küld be), `scripts/analyze_heron.py`; az `IBMQpuEnergyEvaluator` fix `initial_layout`-ot kap. **Hardveres futtatás nem történt**, a szárazfutás 0 QPU-s.
- **Szárazfutás-tanulságok** (`phase_11.md` M9–M13): a transzpiler a mai kalibrációval a rosszabb kiolvasású [11, 12] párt választaná → a qubitpár **előre, [1, 2]-re rögzítve** (a szerző jóváhagyta, eltérés a tervtől); a modell-előrejelzés 20 perc alatt 1–4 mHa-t mozdult (kalibrációs drift); az `AerSimulator.from_backend(readout_error=False)` a kulcsszót elnyeli → javítva.
- **Fázis 11 / 11.F — a TR-F11 végleges (1.0.0, 2026-11-26)**: a szerző átnézte; az átnézés nyolc kérdésére felderítő válaszok (TR-F11 21.; `scripts/explore_heron_review.py` → `docs/figures/data/f11/explore_review.json`; QPU-idő nélkül, az elsődleges eredményt nem érinti). A protokoll-modell a történeti kalibrációból 0,00 mHa eltéréssel újraépíthető. Fő megfigyelések: a 0,735 Å-nél a modellhiba ~90%-a a Z-tagokból, a 2,0 Å-nél ~93%-a az XX-tagból jön; **a modell a kiolvasást szimmetrikusnak vette** (az IBM backend-objektuma csak az átlagos hibát adja át), az aszimmetrikus kiolvasás a 0,735 Å-es eltérést +7,72 → +6,46 mHa-re csökkentené; a C7–C8 modellugrás egésze a q1 T2-ből jön; a „tökéletes kiolvasás” felső becslése a 0,735 Å-nél +0,57 mHa [−2,00; +3,15]. A korlátok a 18.11 ponttal bővültek.
- **Fázis 11 / 11.F — a végleges TR-F11 tervezete (2026-11-26)** *(aznap a szerző átnézte → 1.0.0, majd a kiadás előtti átnézés után 1.0.1)*: 0. szakasz — összefoglaló (H1 elutasítva, H2 igaz, H3 felderítő, H4 leíró; az érzékenységi vizsgálatok a képet nem változtatják; közérthető összefoglaló); 17. — leíró, utólagos reziduum-áttekintés (a modell ingadozását főleg a q1 közölt kiolvasási hibája hajtja, a gépét nem; okot nem állít); 18. — a korlátok (AC-11.7); 19. — az elfogadási kritériumok; 20. — lehetséges következő lépések. A `phase_11.md` 6.2 és a README fázistáblája frissítve; a 11.E az előre kimondott szabály szerint elmarad.
- **Fázis 11 / 11.C — a kiegészítő C9 lefutott (2026-11-26), a hardveres mérések lezárva**: a szerző külön jóváhagyásával, a kalibrációs-frissességi szabály teljesülése (életkor ~7,2 h), friss szárazfutás és az élő kvótakapu után, a 14.3 javításai utáni kóddal; 2 job (`dc3uilds2omc738e9rfg` TREX 24 QPU-s, `dc3uiuts2omc738e9s0g` nyers 15 QPU-s), **összesen 39 QPU-s**, kvóta 426 → **465 / 600 s (77,5%)**. A C9 nyers eltérése +9,6 / +2,0 / 0,0 mHa. Az elsődleges elemzés bitre azonos (H1 elutasítva). **Végleges érzékenységi vizsgálatok** (leíró): (a) C1–C9: 0,735 Å +7,72 [+1,15; +14,29], 1,5 Å +2,67 [−1,39; +6,73], 2,0 Å −0,15 [−2,22; +1,93]; (b) ≤ 48 h (a C6 nélkül): +7,89 [+0,31; +15,47], +2,13 [−2,42; +6,68], −0,36 [−2,71; +2,00] — mindkettő az elsődleges eredmény képét adja. A Fázis 11 QPU-felhasználása 408 s. Adat: `c9.json`, `c9.log`, `analysis.json`, `calibration_age.json`; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 16. szakasz.
- **Fázis 11 / 11.C — független kódellenőrzés és javítások a C9 előtt (2026-11-26)**, hardver nélkül: a 14.1 változásait egy független MI-ellenőrző két körben átnézte. Javítva: a végleges QPU-használat csak pozitív `quantum_seconds` (a `complete` + 0 s nem); a két job között ismét egyetlen, hibatűrő metrika-olvasás (a C1–C8 ütemével azonos), a blokkfájl azonnal, atomian mentődik, a végleges használat lekérdezése utána, kivétel nélkül; részleges mentés az első job után (`cN.partial.json`); meglévő blokkfájl felülírása megtagadva; az életkor kerekítés nélkül, a cz-hiba irány szerint, hiányzó `running` időbélyeg → ismeretlen életkor; az életkor-szkript és az elemző hibatűrő (az elsődleges rész előbb). Az `analyze` nem változott; a javított kód a feltöltött `analysis.json`-t bitre azonosan adja vissza; a `calibration_age.json` az új formátumban újragenerálva (azonos életkorok, kerekítés nélkül). TP-F11 TC-1127–TC-1128, [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 14.3.
- **Fázis 11 / 11.C — az előre rögzített elsődleges elemzés (2026-11-24): H1 elutasítva, H2 igaz.** `scripts/analyze_heron.py` a C1–C8-on (8 megerősítő blokk, a protokoll-ujjlenyomat egyezik), kimenet: `docs/figures/data/f11/analysis.json`. **H1** (δ = 3,0 mHa, 90%-os TOST): 0,735 Å +7,48 mHa, 90% CI [−0,09; +15,05] — nem; 1,5 Å +2,76, [−1,93; +7,45] — nem; 2,0 Å −0,16, [−2,56; +2,23] — igen → 1/3, **elutasítva**; az előre kimondott következmény szerint negatív eredmény, közlendő, a 11.E elmarad. **H2** igaz (a kiolvasás nélküli − kiolvasásos négyzetes hiba +252,0 mHa², 95% CI [+131,4; +372,6]; mind a 8 blokkban). **H3** (felderítő) csak a 2,0 Å-nél egyenértékű. **H4** (leíró): a blokkonkénti kalibráció nem bizonyult pontosabbnak a rögzítettnél (−17,0 mHa², 95% CI [−47,1; +13,1]). Ideiglenes érzékenységi vizsgálat (≤ 48 h, a C6 nélkül, n = 7) a képet nem változtatja. [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 15. szakasz. Hátravan: a kiegészítő C9, a végleges TR-F11, a v1.1.0 (a szerző jóváhagyásával).
- **Fázis 11 / 11.C — a C9 előtti, hardver nélküli bővítés és a C1–C8 kalibráció-életkora (2026-11-24)**, az elsődleges elemzés futtatása előtt; QPU-idő nélkül, a `PROTOCOL` / ujjlenyomat / `FROZEN` változatlan. `run_heron_blocks.py`: a kiegészítő C9 (`supplementary`, csak a teljes C1–C8 után, TREX először) és a `final_metrics` (a végleges használati adat megvárása; a C8 rögzítési hibája ellen). `vqebd.heron_analysis`: új, csak leíró `describe_differences` és `sensitivity_analyses` (a 2026-11-18-án rögzített (a) C1–C9 és (b) ≤ 48 órás vizsgálat); az `analyze` nem változott. `analyze_heron.py`: `primary` / `confirmatory_complete` / `sensitivity` kimenet. Új: `vqebd.heron_calibration_age` és `scripts/heron_calibration_age.py` (a 2026-11-19-i definíció; történeti rekonstrukció, csak olvasás) → `docs/figures/data/f11/calibration_age.json`: C1–C8 = 9,2 / 47,8 / 30,4 / 11,1 / 14,9 / 85,8 / 37,3 / 10,7 h, a lekérdezett értékek mind a nyolc blokknál egyeznek a mentett pillanatképpel. Tesztek: TP-F11 TC-1123–TC-1126; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 14. szakasz.
- **Fázis 11 / 11.C — a C8 blokk lefutott (2026-11-24), a megerősítő mérés teljes**: a nyolcadik, utolsó megerősítő blokk, a szerző külön jóváhagyásával, a kalibrációs-frissességi szabály teljesülése (a pár adatait a C7 után mérték újra; életkor ~10,7 óra), friss szárazfutás és az élő kvótakapu után; 2 job (`dc2lkvuq4uuc73a5hbbg` nyers 15 QPU-s, `dc2ll6inj2vs73dgu8h0` TREX 24 QPU-s), **összesen 39 QPU-s**, kvóta 387 → **426 / 600 s**; ~1 perc. Adat: `docs/figures/data/f11/c8.json`, `c8.log`; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 13. szakasz. **Rögzítési eltérés**: a TREX job `quantum_seconds` mezője a mentéskor 0 lett (a metrikák a végleges használati adat előtt kerültek kiolvasásra); a valós 24 s-ot utólagos lekérdezés és a kvóta-különbség igazolja; a nyers fájl nem módosult, a futtató javítása a C9 előtt. **Megfigyelés (n = 8, nem döntés)**: nyers eltérés +7,8 / +3,4 / −0,3 mHa; a TREX-oldalon a modell most alulbecsül (+1,6 / +5,0 / +1,7 mHa); a q1 T2 301 µs-ra állt vissza. Leíró összesítés (C1–C8, döntés nélkül): átlag +7,5 / +2,8 / −0,2 mHa, blokkok közti szórás 11,3 / 7,0 / 3,6 mHa. Az IBM támogatás válaszának hivatkozása (a futás előtti saját karakterizálásról szóló oktatóanyag) korlátként rögzítve. Következik: a C9 előtti, hardver nélküli bővítés, az elsődleges elemzés, majd a C9.
- **Fázis 11 / 11.C — a C7 blokk lefutott (2026-11-22)**: a hetedik megerősítő blokk, a szerző külön jóváhagyásával, friss szárazfutás és az élő kvótakapu után; 2 job (`dc1fl5anj2vs73df9ja0` TREX 24 QPU-s, `dc1flheq4uuc73a3s8c0` nyers 15 QPU-s), **összesen 39 QPU-s**, kvóta 348 → **387 / 600 s**; ~1 perc. Adat: `docs/figures/data/f11/c7.json`, `c7.log`; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 12. szakasz. **Várakozás**: az `ibm_kingston` qubitjeit 2026-11-12 és 11-22 között nem mérték újra (mind a 156 qubit adata 11-12-i volt, a fez/marrakesh naponta frissült); a 2026-11-18-án és 11-19-én rögzített szabályok szerint (frissességi szabály, kalibráció-életkor definíció, a C9 kiegészítő blokk) a C7 csak a pár újramérése után futott; életkor ~37 óra. A C6 életkora a definíció szerint ~85,8 óra (a TR-F11 11.3 javítva). **Megfigyelés (n = 7, nem döntés)**: a nyers eltérés kicsi (+3,0 / −0,3 / −0,8 mHa), de ellentétes irányú eltérésekből adódik (a TREX-oldalon a modell túlbecsül: −3,9 / −3,8 / −5,2 mHa; a kiolvasási hozzájárulás aránya 1,36–1,41); a q1 T2 22 µs-ra esett. Leíró összesítés (C1–C7, döntés nélkül): átlag +7,4 / +2,7 / −0,1 mHa, blokkok közti szórás 12,2 / 7,6 / 3,9 mHa. Ütemterv: C8 2026-11-24, utána C9.
- **Fázis 11 / 11.C — a C6 blokk lefutott (2026-11-16)**: a hatodik megerősítő blokk, a szerző külön jóváhagyásával, friss szárazfutás és az élő kvótakapu után; 2 job (`dbssobvq0h0s73bk2vng` nyers 15 QPU-s, `dbtcp27q0h0s73bkk020` TREX 24 QPU-s), **összesen 39 QPU-s**, kvóta 309 → **348 / 600 s**; a nyers job ~18 órát várt a sorban. Adat: `docs/figures/data/f11/c6.json`, `c6.log`; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 11. szakasz. **Az első kísérlet (2026-11-14) megszakadt**: a helyi Docker-környezet leállt, a nyers job a sorban maradt, a futtató kilőve; adat nem keletkezett, kvóta nem fogyott; a szerző döntése alapján (a séma és a kísérlet egysége az ütemtervnél fontosabb) a jobot lemondtuk, és a blokkot a teljes protokoll szerint újraindítottuk (napló: `c6_megszakadt_1.log`). **Megfigyelés (n = 6, nem döntés)**: az eltérés előjele újra pozitív (+6,4 / +7,0 / +1,5 mHa); az előjel blokkonként változik (C1–C4 +, C5 −, C6 +); a kalibráció a mérés idején ~66 órás volt (a `last_update_date`-hez mérve; a pár saját adatai szerint ~85,8 óra) (kiolvasás q1 0,44%); a kiolvasási hozzájárulás aránya 1,11–1,53. Leíró összesítés (C1–C6, döntés nélkül): átlag +8,2 / +3,2 / −0,0 mHa, blokkok közti szórás 13,2 / 8,2 / 4,2 mHa. Ütemterv (akkor): C7 2026-11-18, C8 2026-11-20 (tényleges: 11-22, 11-24); a C8 után ~426 s (71%). C7 és C8 még nem futott.
- **Fázis 11 / 11.C — a C5 blokk lefutott (2026-11-12)**: az ötödik megerősítő blokk, a szerző külön jóváhagyásával, friss szárazfutás és az élő kvótakapu után; 2 job (`dbqndvmjjaos73ahjrsg` TREX 24 QPU-s, `dbqneanv5hds73dgchlg` nyers 15 QPU-s), **összesen 39 QPU-s** (a C1–C4-gyel azonos), kvóta 270 → **309 / 600 s**; az egész blokk ~4 perc alatt lefutott. Adat: `docs/figures/data/f11/c5.json`, `c5.log`; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 10. szakasz. **Megfigyelés (n = 5, nem döntés)**: az eltérés előjele **megfordult** — a modell a nyers hardverhibát a C5-ön mindhárom geometrián túlbecsülte (−8,2 / −10,1 / −6,5 mHa), a C1–C4-en többnyire alulbecsülte; a C4 kedvező egyezése nem volt tartós. A C5 kalibrációja a C1–C5 közül a legrosszabb kiolvasású volt (q1 1,66%), a hardver nyers hibája mégis a legkisebbek közé tartozott: a modell-előrejelzés és a hardver napi változása a blokkok közt negatívan korrelál (utólagos, leíró). A kiolvasási hozzájárulás aránya 0,27–0,74 (korábban 0,85–2,66), így a „hardveren mindig nagyobb” hipotézis általános állításként nem tartható; a TREX-es hardver a kiolvasás nélküli modellel jól egyezik. Leíró összesítés (C1–C5, döntés nélkül): átlag +8,5 / +2,4 / −0,3 mHa, blokkok közti szórás 14,7 / 8,9 / 4,6 mHa. Ütemterv: a hátralévő 3 blokk ~39 s-sal ~426 s (71%). C6…C8 még nem futott.
- **Fázis 11 / 11.C — a C4 blokk lefutott (2026-11-10), köztes leíró összesítéssel**: a negyedik megerősítő blokk, a szerző külön jóváhagyásával, friss szárazfutás és az élő kvótakapu után; 2 job (`dbpdqb0qtr0c738e8uh0` nyers 15 QPU-s, `dbpdqmc4148s739uf7h0` TREX 24 QPU-s), **összesen 39 QPU-s** (a C1–C3-mal azonos), kvóta 231 → **270 / 600 s**; az egész blokk ~1,5 perc alatt lefutott. Adat: `docs/figures/data/f11/c4.json`, `c4.log`; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 9. szakasz. **Megfigyelés (n = 4, nem döntés)**: a nyers hardver és a kiolvasást modellező modell eltérése a C4-en eddig a legkisebb (+2,7 / +2,6 / −2,1 mHa a 0,735 / 1,5 / 2,0 Å-nél, mind a ±3,0 mHa sávban); a kiolvasási hozzájárulás aránya 0,85–1,48, ami a korábbi „a hardveren mindig nagyobb” észlelést gyengíti; a C4 kalibrációja a legkedvezőbb az eddigiek közül. **Köztes leíró összesítés** (C1–C4; TOST és döntés nélkül, a küszöb és a végpont változatlan): a nyers hardver − modell átlag +12,7 / +5,5 / +1,2 mHa, a blokkok közti szórás 13,1 / 6,3 / 3,6 mHa (a C1 kiugró értéke hajtja), a C1–C4 sorozat csökkenő tendenciát mutat, ami négy ponton nem bizonyítás. Ütemterv: a hátralévő 4 blokk ~39 s-sal ~426 s (71%). C5…C8 még nem futott.
- **Fázis 11 / 11.C — a C3 blokk lefutott (2026-11-08)**: a harmadik megerősítő blokk, a szerző külön jóváhagyásával, friss szárazfutás és az élő kvótakapu után; 2 job (`dbo3bhgou4as73b5eo50` TREX 24 QPU-s, `dbo3e5s4148s7391t61g` nyers 15 QPU-s), **összesen 39 QPU-s** (a C1-gyel és a C2-vel azonos), kvóta 192 → **231 / 600 s**; az egész blokk ~12 perc alatt lefutott. Adat: `docs/figures/data/f11/c3.json`, `c3.log`; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 8. szakasz. **Megfigyelés (n = 3, nem döntés)**: a nyers hardver és a kiolvasást modellező Heron-modell eltérése a C3-on a korábbiaknál kisebb (+6,2 / +1,2 / −0,9 mHa a 0,735 / 1,5 / 2,0 Å-nél); a C2 és a C3 nyers hardvereredménye közel azonos, a C1 kiugró (54,8 mHa a 0,735 Å-nél), amit a modell nem jelzett előre. A korábbi „a modell rendszeresen alulbecsül" általánosítás gyengül. Ütemterv: a hátralévő 5 blokk ~39 s-sal ~426 s (71%). C4…C8 még nem futott.
- **Fázis 11 / 11.C — a C2 blokk lefutott (2026-11-06/07)**: a második megerősítő blokk, a szerző külön jóváhagyásával, friss szárazfutás és az élő kvótakapu után; 2 job (`dbmp1hd8ft8s738vagog` nyers 15 QPU-s, `dbn68ptt7fqc73aj0mm0` TREX 24 QPU-s), **összesen 39 QPU-s** (a C1-gyel azonos), kvóta 153 → **192 / 600 s**. A nyers job 15 órát várt sorban (QPU-időt nem fogyaszt). Adat: `docs/figures/data/f11/c2.json`, `c2.log`; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 7. szakasz. **Megfigyelés (n = 2, nem döntés)**: a Heron-modell a nyers hardverhibát továbbra is alulbecsülte, de kevésbé, mint a C1-nél (+10,2 / +3,4 / +1,6 mHa a 0,735 / 1,5 / 2,0 Å-nél); a hardver nyers hibája blokkról blokkra nagyon változik (0,735 Å: 40,0 / 54,8 / 34,5 mHa), a modellé alig. Ütemterv: a hátralévő 6 blokk ~39 s-sal ~426 s (71%). C3…C8 még nem futott.
- **Fázis 11 / 11.C — a C1 blokk lefutott (2026-11-04)**: az első megerősítő blokk, a szerző külön jóváhagyásával, friss szárazfutás és az élő kvótakapu után; 2 job (`dbleevm74qds73dqbib0` TREX 24 QPU-s, `dblepul8mdtc73d61nng` nyers 15 QPU-s), **összesen 39 QPU-s a becsült 34,2 s helyett (+14%)**, kvóta 114 → **153 / 600 s**. Adat: `docs/figures/data/f11/c1.json`, `c1.log`; [`TR-F11`](docs/testing/TR-F11_heron_modell.md) 6. szakasz. **Megfigyelés (n = 1, nem döntés)**: a kiolvasást modellező Heron-modell a nyers hardverhibát mindhárom geometrián alulbecsülte (+31,8 / +14,9 / +6,1 mHa a 0,735 / 1,5 / 2,0 Å-nél); a hardver kiolvasási hozzájárulása 1,3–2,7-szerese a modelléhez (B0-val együtt); a TREX-es egyezés nem teljes (két pont ~2σ). Ütemterv: a hátralévő 7 blokk ~39 s-sal ~426 s (71%) → a 80% alatt marad. C2…C8 még nem futott.
- **Fázis 11 / 11.B — a B0 pilot lefutott (2026-11-02)**: a szerző külön jóváhagyásával, friss szárazfutás és az élő kvótakapu után; 2 job (`dbkc5m0nceqs73aljbt0` nyers 24 QPU-s, `dbkclel6p51s73cmcas0` TREX 33 QPU-s), **összesen 57 QPU-s = a becslés**, kvóta 57 → **114 / 600 s** (a 80%-os határ 480 s). Adat: `docs/figures/data/f11/b0.json`, `b0.log`; előzetes jegyzőkönyv: [`TR-F11`](docs/testing/TR-F11_heron_modell.md). **Feltáró (nem megerősítő) megfigyelés**: a kiolvasást modellező Heron-modell a nyers hardverhibát alulbecsülte (0,5 / 0,735 Å-nél 4–5σ-val, 1,5 / 2,0 Å-nél ~1,4σ); a TREX-es hardver a kiolvasás nélküli modellel egyezett (|z| ≤ 0,9); a nyers hiba 8 órával korábbi, azonos eszközön és qubitpáron mért értékéhez képest 4–25 mHa-val nőtt. Okot nem állítunk; H1–H4 nem eldöntött. A megerősítő blokkok még nem futottak.
- **README-fejléc: hivatkozás**: a jelvények alatt „Hivatkozás / Cite as” sor a Zenodo-DOI-val (a DOI-jelvény már a fejlécben volt, a hivatkozás csak a fájl alján); a BibTeX-blokkok (HU/EN) `doi` mezőt kaptak.
- **README tesztjelvény**: 791 → 838 → 890 zöld teszt (a Fázis 11 tesztjeivel; a v1.0.0-kiadás 791 tesztje a `TR-F09`-ben marad).
- **MI-jelölés pontosítása (`AI_DISCLOSURE.md` 1.1.0)**: a szerző kifogása nyomán a szöveg a kezdeményezést, a döntéseket, az erőforrásokat (IBM-hozzáférés, az MI-használat költsége) és a felelősséget a szerzőnek tulajdonítja, a kódírást és a szövegezést pedig nyíltan az MI-nek, *a szerző kérésére*; a táblázat a szerzőt nevezi előre, az MI-t nem tekintjük szerzőnek (COPE/ICMJE gyakorlat). A korlátok (nincs lektorálás, nincs replikáció, a 80% önbevallás) változatlanok. Érintett: README (HU/EN), `CITATION.cff`. A GitHub Release v1.0.0 jegyzete frissítve (2026-11-02); a Zenodo-rekord leírását a szerző átírta (2026-11-02), a nyilvános API-n ellenőrizve: 3 bekezdés, az új magyar és angol jelöléssel, a régi szöveg eltűnt, a szerzőlista (Kormos, Attila), a licenc (MIT) és a DOI változatlan. Az egységes szerzői sor (`Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic)`) a láblécekben és fejlécekben mindenhol (174 fájl, a LICENSE és a történeti CHANGELOG-sorok kivételével); a Docker-image `authors` címkéje is.
- **Fázis 11 / 11.A — a protokoll befagyasztva (2026-11-02)**: `docs/figures/data/f11/FROZEN` (a `PROTOCOL` SHA-256 ujjlenyomata, kód: `57a421b`) és annotált git-címke `protocol-f11-frozen`; a hardveres futtató csak ezzel egyező protokollal küld be. A küszöb, a geometriák, a qubitpár, a blokkszám és a kvótahatár módosítása ezután új protokoll. **Hardveres futtatás még nem történt**; a B0 pilothoz külön szárazfutás és a szerző külön jóváhagyása kell.

### Módosítva
- **Egységes szerzői jelölés (2026-11-07)**: a szerző mindenhol Kormos Attila; a megvalósítást végző MI-eszköz külön, „Megvalósítás MI-eszközzel: Claude (Anthropic)" jelöléssel szerepel. A `LICENSE` copyright-sora és a `pyproject.toml` szerzői listája már csak Kormos Attilát nevezi meg; a `vqebd.AUTHORS` csak a szerzőt tartalmazza, az új `vqebd.IMPLEMENTED_WITH` jelöli az MI-eszközt; a README lábléce, az `AI_DISCLOSURE.md` és a kapcsolódó dokumentumok ennek megfelelően frissültek. A kiadott `v1.0.0` tartalma és a Zenodo-rekord nem változott. A `.github/workflows/ci.yml` fejléce még a régi sort tartalmazza (a `workflow` jogosultság hiányzik).
- A **GitHub Release `v1.0.0` jegyzete** (2026-11-02) az MI-jelölést a legelső bekezdésben tartalmazza (HU/EN, az `AI_DISCLOSURE.md`-re hivatkozva). A **Zenodo-rekord (`10.5281/zenodo.23886003`) leírását** a szerző ugyanezzel a jelöléssel egészítette ki (2026-11-02; a leírás elején HU/EN, a régi szöveg változatlan; a rekord szerzőlistája változatlanul csak Kormos Attila). Új verzió-DOI nem készült. *(Később felülírva: a szerző a leírást még aznap átírta, lásd az `AI_DISCLOSURE.md` 1.1.0 bejegyzést.)*

---

## [1.0.0] — 2026-11-02

**Fázis 9 — dokumentáció, validálás, publikálás: az első publikált kiadás.**

A Fázis 0–9 lezárult. A rendszer háromplatformos VQE-mag, öt referenciaszinttel (egzakt, véges lövésszám, zajmodell,
valódi IBM QPU, ISA-szintű ZNE), sémaverziózott tárolással, batch-motorral és statisztikával, hibatárolással és
ütemezővel, böngészős dashboarddal és konténeres rendszerrel. Terv: [`phase_09.md`](docs/plan/phase_09.md);
útmutató a kiadáshoz: [`docs/09_publishing.md`](docs/09_publishing.md); jegyzőkönyv:
[`TR-F09`](docs/testing/TR-F09_publikalas.md).

**Mit jelent az 1.0?** A rendszer reprodukálható és dokumentált; nem azt, hogy minden fizikai kérdés lezárult. Az ismert
korlátok nyíltan szerepelnek a jegyzőkönyvekben: zajos szimulációban egyik konfiguráció sem éri el a kémiai pontosságot
(`TR-F05`); a hardveres görbén csak egy pont egyeztethető vele (`TR-F05` 7.); a dashboardhoz nincs böngészős vizuális
ellenőrzés (`TR-F07`).

### Hozzáadva
- **Szabványos MIT `LICENSE`** és külön **`NOTICE`** a harmadik felekről és a Mitiq (GPL-3.0) megjegyzésről.
- **`CONTRIBUTING.md`**, **`SECURITY.md`**, GitHub issue-sablonok (hiba, javaslat).
- **README:** „Röviden" / „In short" bejárat (probléma, háromparancsos gyors indítás, példa kimenet), CI-jelvény,
  a kulcsverziók táblázata (a lockkal teszttel egyeztetve), hivatkozási blokk BibTeX-szel, a licenc/biztonság/
  közreműködés szakaszok frissítve.
- **`CITATION.cff`:** kétnyelvű (angol és magyar) leírás; egyetlen szerző (Kormos Attila), ez lesz a Zenodo-rekord szerzői
  listája (felhasználói döntés). A BibTeX-bejegyzés ezzel egyezik.
- **`docs/09_publishing.md`:** kiadási ellenőrzőlista, a Zenodo-integráció és a DOI beírásának lépései.
- **`tests/repo/test_publication.py`** (védőtesztek): a licenc a szabványos MIT, a `NOTICE` tartalma, a közösségi fájlok,
  a README bejárata és a verziótáblázat↔lock egyezése, minden relatív Markdown-hivatkozás létezik, a `CITATION.cff`
  és a BibTeX a `VERSION`-nel és a `CHANGELOG` dátumával konzisztens.

### Javítva
- **A GitHub CI a v0.9.0 óta piros volt.** Az ok a Fázis 6-ban írt `test_compose_defines_a_simulator_only_scheduler_service`,
  amely a `docker-compose.yml`-t a fájl helyéből számolt útvonalon olvasta; a szállított image-ben (mount nélkül) nincs
  `docker/` mappa. Helyben mindig bind-mountolt repóval futottam, ezért nem tűnt fel. A teszt a `repo_root` fixture-t
  használja (a szállított image-ben kihagyódik); mindkét CI-tesztlépés helyben reprodukálva és zöld.
- **A GitHub nem ismerte fel a licencet** (`other`), mert a `LICENSE` a szabványos MIT-szöveg után harmadik-fél-függeléket
  is tartalmazott. A függelék a `NOTICE`-ba költözött; a `LICENSE` szabványos MIT.

### Mért
- A `CITATION.cff` érvényes (`cffconvert --validate`, CFF 1.2.0).
- A tiszta klónból, a README parancsait szó szerint követve a build, a példafuttatás és a dashboard működik (`TR-F09` 3.).

### Ismert korlátok
- A README-alapú telepítést az asszisztens próbálta egy tiszta klónon, **ugyanazon a gépen**; független külső személy
  próbája nem volt.
- A Zenodo-integrációt a felhasználónak kell bekapcsolnia a release előtt; a DOI a release után kerül a `CITATION.cff`-be
  és a README-ba (`docs/09_publishing.md` 5.).

---

## [0.11.0] — 2026-11-02

**Fázis 8 — konténeres rendszer, a dashboard egyparancsos indítása a saját gépen.**

A fázis lezárult: mind a 10 elfogadási kritérium teljesült ([`TR-F08`](docs/testing/TR-F08_konteneres_rendszer.md));
772 teszt, ebből 771 sikeres és 1 kihagyott (TC-302, `mitiq` nélkül). Terv: [`phase_08.md`](docs/plan/phase_08.md).

### Hozzáadva
- **`dashboard` Compose-szolgáltatás:** `docker compose -f docker/docker-compose.yml up -d --build dashboard`
  (vagy `make dashboard`), utána <http://localhost:8501>. A port **csak a gazdagép hurokcímére** (`127.0.0.1`) kötött,
  mert a dashboardnak nincs hitelesítése (`VQEBD_DASHBOARD_PORT`-tal módosítható); healthcheck; csak olvasható kód- és
  export-mount; token, `env_file` és hardverengedély nélkül.
- `make dashboard`, `make dashboard-stop`, `make dashboard-logs`.
- `tests/repo/test_compose.py` (9 teszt): a Compose-fájl épsége, loopback-port, titok- és hardvermentesség, csak olvasó mountok.
- Dokumentumok: `phase_08.md`, `TP-F08`, `TR-F08`, `docs/08_deployment.md` (indítás, adatbetöltés, biztonság, eltávolítás,
  hibaelhárítás, a távoli hoszt követelményei).

### Változott
- **Minden README és dokumentum átvilágítva** (TR-F08 3.): Fázis 8 állapot, `Gyors indítás`, dokumentumtáblák, verziók,
  tesztszámok; a `00_setup.md` és a `phase_05_allapot.md` történetiként/archívként jelölve; a `07_dashboard.md` indítása
  Compose-szal; a `06_automation.md` kiegészítve a közös volume-mal.
- Mindhárom Compose-szolgáltatás image-címkéje `vqebd:0.11.0`.

### Mért
- **Tiszta klónból, gyorsítótár nélkül** épített image `pip freeze`-e a lockkal **0 eltérés** (101 / 101).
- A futó dashboard-konténer **~66 MiB RAM**, 0.6% CPU üresjáratban; az image 2.19 GB.
- A konténerben a dashboard 4 adatforrást talál (az ütemező adatbázisa és a verziózott exportok: 5 / 50 / 180 / 8 sor), mind a
  négy nézet kivétel nélkül fut; a kód- és export-mountok csak olvashatók.
- **Pontosítás:** a dashboard az adatot nem módosítja, de egy WAL módú adatbázis olvasásakor az SQLite `-shm` / `-wal`
  segédfájlt hozhat létre; ezért a `vqebd-data` volume nem `:ro`. A korábbi „nem ír" ezzel a megkötéssel értendő.

### Ismert korlátok
- A „tiszta gép" ugyanaz a gép volt (másik gépen vagy VM-en nem próbáltuk); külön Linux/macOS-teszt nincs.
- Hosszú távú futást és a `restart: unless-stopped` Docker-újraindítás utáni viselkedését nem mértük.
- Egy image mindhárom szolgáltatáshoz (2.19 GB); nincs hitelesítés, a védelem a hurokcím-kötés.

---

## [0.10.0] — 2026-11-02

**Fázis 7 — dashboard, és a `requirements.lock` betartatása a buildben.**

A fázis lezárult: mind a 12 elfogadási kritérium teljesült ([`TR-F07`](docs/testing/TR-F07_dashboard.md));
763 teszt, ebből 762 sikeres és 1 kihagyott (TC-302, `mitiq` nélkül). Terv: [`phase_07.md`](docs/plan/phase_07.md),
döntés: ADR-0009.

### Hozzáadva
- **`vqebd.dashboard`:** `data` (három forrás — SQLite, batch-export, teljes rekordlista — egy normalizált
  táblába; levezetett `error_mha`, `method`, `chemically_accurate`, `active_space`, `n_qubits`;
  `method_comparison_table`, `size_success_table`), `figures` (`dissociation_figure`,
  `method_comparison_figure`, `heatmap_figure`), `app` (Streamlit, vékony) és a `dashboard/app.py` belépő.
- **Négy nézet:** táblázat és hibák (7.1), disszociációs görbe molekulaválasztóval (7.2), módszer-
  összehasonlító sávdiagram (7.3), körméret × módszer hőtérkép (7.4); mindegyik külön commit.
- `requirements-dashboard.txt`: `streamlit` 1.59.1, `plotly` 7.1.0, `pyarrow` 24.0.0.
- 121 új teszt (köztük a TR-F05 közölt értékeivel való keresztvalidáció és a `pyarrow`-őr).
- Dokumentumok: `phase_07.md`, `ADR-0009`, `TP-F07`, `TR-F07`, `docs/07_dashboard.md`.

### Változott
- **A Docker-build a `requirements.lock`-ot kényszerként használja** (`pip install … -c requirements.lock`,
  a `pip`/`setuptools`/`wheel` is a lockból). Mért: a korábbi build a 71 lockolt csomagból 21-ben eltért;
  mostantól 101 / 101, 0 eltérés. A 71 régi csomag bitre változatlan, +30 dashboard-csomag.
- `docker/Dockerfile`: a `dashboard/` mappa is bekerül az image-be.
- `mypy`: a `pandas` és a `plotly` hiányzó típusstubját a konfiguráció kezeli.

### Mért
- **Rejtett függőségi ütközés:** a Streamlit `pyarrow 26.0.0`-t húz, amely NumPy ≥ 2-t követel; az
  `st.dataframe` a `numpy 1.26.4` mellett futásidőben elbukik, a pip feloldója nem jelzi.
- **A `pyarrow 25.0.0` szegmentációs hibával omlik össze** (exit 139), ha egy script-futásban `st.dataframe`
  fut, és a következő futás `pyarrow.compute`-ot hív (a Streamlit minden futást új szálban végez). A 16.1.0 …
  24.0.0 rendben van; a pin 24.0.0. Valószínű ok (nem bizonyított): a `mimalloc` memóriakezelő.
- A (2e,3o) terek **4 qubitesek** (H₂ 2, LiH (2e,5o) 8, BeH₂ (4e,6o) 10; parity, kétqubites redukció).
- Az adatbázis **nem tárolja a körméretet** (`metadata_json` üres); a dashboard levezeti.

### Javítva
- **A `pyarrow==25.0.0` pin (d237885) hibás volt:** az első próba csak táblát hozott létre, a szálváltást nem
  tesztelte. A 7.2 lépés `AppTest`-je tárta fel; javítva 24.0.0-ra (`55b6f87`), negatív kontrollal igazolt
  védőtesztel (`test_dashboard_pyarrow_guard.py`: 25.0.0 mellett elbukik, 24.0.0 mellett átmegy).
- `docs/05_batch.md`: a minimális (2e,3o) terek qubitszáma **4**, nem 6 (a pályaszám kétszerese szerepelt).

### Ismert korlátok
- **Nincs vizuális ellenőrzés:** az `AppTest` a JS-ben renderelt Plotly-t nem futtatja; képernyőkép nincs.
- A három egzakt platform (Qiskit, Cirq, qsim) a dashboardon egy `egzakt` címke alatt átlagolódik.
- A batch-exportokon a körméret mindig feltételezett (nincs `mapper`/`basis`), ezt a felület jelzi.
- A `dashboard` Compose-szolgáltatás a Fázis 8 feladata.

---

## [0.9.0] — 2026-11-02

**Fázis 6 — automatizálás, strukturált hibatárolás, újrapróbálkozás, ütemezés.**

A fázis lezárult: mind a 11 elfogadási kritérium teljesült
([`TR-F06`](docs/testing/TR-F06_automatizalas.md)); 642 teszt, ebből 641 sikeres és 1 kihagyott
(TC-302, `mitiq` nélkül). Terv: [`phase_06.md`](docs/plan/phase_06.md), döntés: ADR-0008.

### Hozzáadva
- **Séma v3:** `run_failures` tábla (append-only), v1 → v2 → v3 automatikus migráció; a `results` tábla
  nem változik.
- **`vqebd.pipeline`:** `classify` (kvóta / átmeneti / tartós, ismeretlen = tartós), `scrub_secrets`
  (token, CRN, API-kulcs alakú sorozatok), `RetryPolicy` és `run_with_retry` (korlátos, exponenciális,
  jitter nélküli visszalépés; a próbálkozásszám az adatbázisban tartósított), `run_pipeline`
  (előellenőrzés → batch → export → összegzés, JSON-soros napló, kilépési kódok 0/1/2).
- **`vqebd.scheduler`:** intervallum-hurok és átfedés elleni zárfájl (időalapú elavulással; PID-ellenőrzés
  nélkül, mert Windowson az `os.kill(pid, 0)` megszüntetné a folyamatot).
- **`scheduler` compose-szolgáltatás:** csak szimulátor, token nélkül.
- **`scripts/run_pipeline.py`** (`--retry-abandoned`, `--max-attempts`, `--allow-hardware`);
  **`vqebd.batch.export`** (a `run_batch.py` és a pipeline közös exportja, a formátum változatlan).
- **Hardveres védelem:** `hardware_evaluation_budget`; batch szintű kvótakapu (+20% tartalék) a
  pipeline előellenőrzésében.
- Dokumentumok: `phase_06.md`, `ADR-0008`, `TP-F06`, `TR-F06`, `docs/06_automation.md`, séma v3 a
  `docs/04_data_schema.md`-ben.

### Változott
- `run_batch`: új `retry`, `hardware_max_attempts`, `sleep` paraméter; a hibák a `run_failures`-be
  kerülnek; a `BatchReport` új `abandoned` mezője. `retry` nélkül a viselkedés a Fázis 5-tel azonos.
- `scripts/run_batch.py`: az exportot a közös `vqebd.batch.export` írja.

### Mért
- **A Fázis 5 batch hibái nem maradtak meg** (előmérés): a hiba csak a memóriában és a naplóban élt.
- **A rossz backendnév már a `BatchCell` konstruktorában elbukik** (`KeyError`), a batch futása előtt.
- **Konténeres futás** (`docker compose run scheduler`): `f5-smoke` 5 új futás, kilépési kód 0; a volume
  jogosultsága rendben.

### Ismert korlátok
- Az `transient` szabályok **feltevések**: valódi IBM-hibával nem erősítettük meg (TR-F06, L1).
- Az ütemezési hurkot valós alvással, hosszan nem futtattuk; az `--every` logikát injektált órával
  teszteltük (TR-F06, L3).
- Nincs értesítés hibáról.

---

## [0.8.1] — 2026-11-02

**Kvótavédelem a hardveres VQE-útvonalon (K7) és a hardveres H₂ görbe (5.H).**
Nincs séma- vagy API-törés; a szimulátoros útvonal számítása nem változott. Tesztkészlet: 537 teszt, 536 sikeres, 1 kihagyott (TC-302, `mitiq` nélkül).

### Hozzáadva
- **Fázis 5.H — H₂ disszociációs görbe valódi QPU-n** (`ibm_kingston`, 5 geometria,
  8192 lövés, θ* a zajmentes optimumból; 2 job, **57 QPU-s** a 600 s-ból).
  Nyers hiba +12 … +28 mHa; TREX-szel +5 … +18 mHa, az R = 1.5 Å pontban
  −0.68 ± 2.52 mHa. A hardver a görbén nem éri el a kémiai pontosságot.
  Pontonként egyetlen futás; a hibasáv drift nélküli. Adat:
  `docs/figures/data/hardware_h2_pes.json`; ábra: `fig10_hardver_pes.png`;
  jegyzőkönyv: TR-F05 7. pont, TR-F02 2. kiegészítés.

### Mért
- **K8 — a qsim-eltérés oka (LiH (2e,5o), 1.595 Å):** a Powell `complex128`
  Qiskit-en 4309 kiértékelés után 9·10⁻¹² Ha-ra konvergál, a qsim (`complex64`)
  7178 kiértékelés után 2.8·10⁻⁵ Ha-nál áll meg. Az ok tehát a `complex64`
  aritmetika, nem az optimalizáló. Egyetlen mérési pont: a 10⁻⁵ Ha tűrést nem
  módosítottuk (TR-F05 3.2).

### Javítva
- **K7 — kvótavédelem a hardveres VQE-útvonalon.** A `run_vqe` (és a
  `python -m vqebd --backend ibm_qpu`) korábban engedély és kvótaellenőrzés nélkül,
  korlátlan számú jobot küldhetett be; ez fogyasztotta el a 2026-09-23-i keretet
  (42 job × 15 QPU-s). Mostantól: (1) `VQEBD_ALLOW_HARDWARE=true` kell, hálózati
  hívás előtt; (2) a kvóta lekérdezése, és megtagadás, ha a legrosszabb eset
  (`maxiter` + végső becslések, ZNE-nél a zajszorzókkal szorozva, × 15 s) nem fér
  bele; (3) kemény kiértékelési keret (`EnergyEvaluator.max_calls`): az
  optimalizáló a fedezett számnál több jobot nem indíthat
  (`EvaluationBudgetExceededError`). Új: `vqebd.hardware.guard_hardware_vqe`.
  A CLI a `PermissionError`-t is `HIBA:` üzenetként, 2-es kilépési kóddal adja.
  **Következmény:** az alapértelmezett `--maxiter 300` hardveren elutasításra kerül
  (300 × 15 s > 600 s); a hardveres futáshoz kis `--maxiter` kell.
  Tesztek: `tests/unit/test_hardware_guard.py` (7 új).

---

## [0.8.0] — 2026-11-02

**Fázis 5 — batch-futtatás, aktív tér, ismétlésen alapuló statisztika.**

A fázis lezárult: mind a 10 elfogadási kritérium teljesült
([`TR-F05`](docs/testing/TR-F05_batch.md)); 529 teszt, ebből 528 sikeres és 1
kihagyott (TC-302, a `mitiq` nélkül). A hardveres H₂ PES (5.H) **nem** része a
kiadásnak; a v0.8.1-ben pótolva.

### Hozzáadva
- **Aktív tér:** `ActiveSpaceSpec`, `energy_offset` (magtaszítás + inaktív energia),
  L0′ CASCI-referencia (PySCF). L1 ↔ CASCI ≤ 4·10⁻¹⁴ Ha. A mért választás a
  frozen core: LiH (2e,5o) 0.23 mHa, BeH₂ (4e,6o) 0.34 mHa csonkolással
  (`phase_05.md` 2.).
- **`vqebd.stats`:** Student-t alapú CI, négyállapotú kémiai pontossági
  besorolás (`confirmed` / `consistent` / `excluded` / `undetermined`),
  blokkátlag-alapú SEM(N), hibaköltségvetés (ADR-0007).
- **`vqebd.batch`:** konfigurációs mátrix (preset-ek), determinisztikus `run_id`,
  folytatható és hibaizolált végrehajtás, csoportos aggregálás. CLI:
  `scripts/run_batch.py`.
- **Újramintavételezés** (`VQEConfig.reestimate`): K friss kiértékelés θ_opt-ban;
  a rekord tárolja az optimalizáló végértékét és az előzmény-minimumot is.
- **Adatséma v2** 11 új oszloppal, automatikus v1 → v2 migrációval.
- **Hardveres védőkorlátok** (`vqebd.hardware`): explicit engedély és
  **kvóta-előellenőrzés beküldés előtt**. `IBMQpuEnergyEvaluator.evaluate_observables`:
  több PUB egy jobban. `scripts/run_hardware_pes.py` (H₂ PES, `--dry-run`).
- **Ábrák:** `fig07_aktiv_ter`, `fig08_ismetles`, `fig09_hibakoltsegvetes`. A
  generátor új kapcsolója: `--replot`.
- `ADR-0007`, `phase_05.md`, `TP-F05`, **`TR-F05`**, **`docs/05_batch.md`**,
  `phase_05_allapot.md`; hivatkozásjegyzék 1.1.0 (+[student1908], +[wecker2015]).

### Mért
- **Statisztikai batch** (180 futás, `f5_statistical.json`): egyik zajos
  konfiguráció sem kémiailag pontos (mind `excluded`). A lövészajos H₂ hibája
  +11.6 ± 1.9 mHa, ez **optimalizálási** eredetű. A ZNE +38.2 → +11.5 mHa-re
  javít. A LiH (2e,3o) zajosan +466 mHa: az UCCSD mélységi fala.
- **Ismétlés (fig08):** SEM ∝ N^−½ (mért meredekség −0.48 … −0.55); a torzítás
  N-től független.
- **Valódi kiválasztási torzítás** (előzmény-minimum − friss átlag):
  −25.5 mHa (H₂), −30.8 mHa (LiH).
- **Determinisztikus batch** (50 futás, `f5_deterministic.json`): minden futás
  konvergált; a Qiskit és a Cirq frozen-core térben is 10⁻¹⁰–10⁻¹¹ Ha-ra egyezik.
  BeH₂ (4e,6o): L2 − CASCI = +0.371 mHa (UCCSD ansatz-hiba), a Full CI-hez
  +0.71 mHa, kémiai pontosságon belül.
- **K5 lezárva:** az optimalizáló végértéke az utolsó kiértékelés, torzítatlan
  minta θ_opt-ban. Független seeden a végérték − friss átlag −0.79 ± 0.62 mHa
  (lövészaj, 300 seed) és −1.05 ± 1.02 mHa (zajos, 100 seed). A batch +2.51 ±
  0.99 mHa-ja nem optimalizálói sajátosság; a cellák azonos seedkészletet
  használnak, így a 100 futás nem független.

### Változott
- `within_backend_tolerance` és `satisfies_variational_principle`: az L1-hez mér
  (`method_error`). Teljes térben ez numerikusan azonos a korábbival; aktív térben
  a csonkolás nem torzítja.
- `tests/repo/test_project_structure.py`: a `data/` teszt a git-követést és a
  `.gitignore`-szabályokat ellenőrzi, nem a futásidejű fájlok puszta létezését.

### Javítva
- **A v0.7.1 „kiválasztási torzítás” magyarázata téves volt** (TR-F01B 6.3,
  TR-F04, mesterterv R14, README). A SciPy COBYLA a végponti utolsó értéket adja
  vissza, nem az előzmény-minimumot. A −4.82 mHa-es L3a-érték ezért egyetlen
  zajos húzás (statisztikus), nem kiválasztás. A dokumentumok javítva, a mező
  neve `optimizer_final_ha` lett.
- `scripts/gen_references.py`: álnévnél (Student) nincs „Student, .” alak; a
  változásnapló és az online források ellenőrzési dátuma nem íródik felül.

### Ismert korlátok (nyitott)
- **K8 — qsim platformtűrés:** a LiH (2e,5o) 1.595 Å-nél a qsim (`complex64` +
  Powell) 2.8·10⁻⁵ Ha-val tér el a CASCI-tól, a névleges 10⁻⁵ Ha tűrés fölött
  (a kémiai pontosság 1.8%-a). Egyik teszt sem fedi; a TC-503 csak a (2e,3o)
  teret. Az ok (precízió vagy Powell-leállás) nincs szétmérve.
- **K7 — kvótavédelem hiánya** a `run_vqe` hardveres útvonalán (ez fogyasztotta el
  a 2026-09-23-i keretet).

### Elhalasztva
- **5.H — hardveres H₂ PES:** az IBM-kvóta kimerült (630/600 s), a kvóta-előellenőrzés
  megtagadta a beküldést, **job nem keletkezett**. A mérés a v0.8.1-ben futott le.

---

## [0.7.1] — 2026-09-25

**Javítókör a Fázis 5 előtt: a Fázis 1b–4 mérési láncának átvizsgálása.**

A v0.3.0 → v0.7.0 haladás átvizsgálása több olyan hibát tárt fel, amely a
korábban közölt számokat érinti. A **mérések (job, adatfájlok) nem változtak**, csak a
kiértékelésük és azok a kódrészek, amelyek hibásan mértek. A korábbi
CHANGELOG-bejegyzések történeti rögzítések, ezeket nem írtuk át. A javított
számok a TR-F01B 6., a TR-F02 v1.1.0, a TR-F03 v1.1.0 és a TR-F04 v1.1.0
dokumentumokban vannak.

### Javítva — mérési hibák

- **Aer-mintavétel (L3a/L3b):** az Aer `EstimatorV2` minden `run()`-nál
  `default_rng(seed_simulator)`-ból húzott, így rögzített seed mellett **minden
  kiértékelés ugyanazt a z·σ eltolást** kapta (+15.9 mHa). A „lövészaj” állandó
  torzítás volt, a VQE zajmentes felületet optimalizált. Most egzakt várható
  érték + saját, hívásonként továbblépő RNG (`_AerIsaEnergyEvaluator`); a futás
  továbbra is determinisztikus. Regressziós tesztek: TC-1B10 (×6).
- **ZNE hajtogatás (`zne_local`):** a logikai áramkör hajtogatását az
  `optimization_level=3` részben kiejtette (4/10/16 CX a 4/12/20 helyett). Most
  ISA-szintű hajtogatás, `level=0` fordítás, új `IsaEnergyEvaluator` alaposztály;
  `effective_scale_factors` metaadat. Regressziós teszt: TC-301b.
- **`zne_mitiq`:** sosem futott le (kötetlen paraméterek, `level=3` executor,
  annotációs típusfelismerés `from __future__ import annotations` mellett), és a
  `scaled_energies` mezőbe a nyers értéket ismételte. Mindhárom javítva; a
  keresztvalidáció (TC-302) most **CI-ben is fut**.
- **Hardveres kiértékelő (L5):** a `stds` eldobódott, a `resilience_level` implicit
  volt. Most a `last_std`, `last_ensemble_standard_error` és `last_metadata`
  rögzített, a `resilience_level` explicit (alapértelmezés 1 = a mért szerver-viselkedés).
- **Exponenciális extrapoláció:** hiba esetén csendben másodfokúra váltott
  „exponential” címkével. Most `RuntimeWarning` jelzi.
- **Export (L5-rekord):** `mitigation_strategy` `none` helyett `ibm_resilience_1`;
  a `satisfies_variational_principle` és a `correlation_recovered` számított (a
  v0.7.0 kézzel 1-et és 1.20-at írt).

### Javítva — dokumentáció

- **TR-F03 v1.1.0:** az 1.0.0 számai (+15.75 → +0.35 mHa ✅) a TR-000 spike-ból
  származtak. Újramérve: ZNE **torzítás** +0.23 mHa ✅ (Mitiq: +0.37 mHa), de egy
  8192 lövéses futás **szórása** 26 mHa. AC-3.4 indokoltan újrafogalmazva.
- **TR-F02 v1.1.0:** az L5 nem „nyers” (TREX); bizonytalanság ±12.5 mHa (ensemble
  SE) / ±53.3 mHa (`stds`); a −3.96 mHa 0.3σ-s ingadozás, nem a hardver
  hibaszintje. Adatútvonal javítva; kvóta: 15 QPU-s. A kalibráció a mérés
  időpontjára visszakérve.
- **TR-F01B, TR-F04, ADR-0003 (1. kiegészítés), `docs/01b`, `docs/02`, `docs/03`,
  mesterterv, `phase_03`:** javító jegyzetek.
- **README (HU/EN):** a két nyelvi rész újra szinkronban (az angol még a v0.6.0
  állapotot mutatta).

### Hozzáadva

- `requirements-mitiq.txt` (mitiq 0.47.0 + tabulate 0.10.0; mért hatás: `pip check` tiszta).
- `scripts/fetch_ibm_job.py` — tárolt IBM job visszaolvasása **QPU-kvóta nélkül**;
  konzisztencia-ellenőrzéssel pótolta a Fázis 2 hiányzó bizonytalansági adatait.
- `scripts/gen_report_figures.py --only <név>`; új `fig06_mitigacio` (torzítás +
  50 seedes szórás + L5 hibasávval).
- A `precision` paraméter az Aer-kiértékelőkön (`0.0` = egzakt zajos várható érték).
- A rekordok `versions_json` mezője a `vqebd` saját verzióját is tartalmazza.
- `pytest` `filterwarnings`: ~600 000 ismert külső elavulási figyelmeztetés
  célzott szűrése (üzenet + kibocsátó modul szerint).

### Mért, új modellezési korlátok (dokumentálva, nyitott tétel)

- Az Aer `EstimatorV2` a zajmodell **readout-hibáját nem alkalmazza**: csak
  readout-hibát tartalmazó modellel ⟨Z⟩ = 1.000, a Sampler-kontroll 20.3%.
- A zajos VQE végső energiája a zajos minimum **kiválasztási torzítását**
  hordozza: független újramintavételezés kell (Fázis 5).

### Tesztek

- **455 passed** (mitiq-kel) / **454 passed + 1 skipped** (nélküle), 3 figyelmeztetés;
  ruff, ruff format, mypy (strict) tiszta.

---

## [0.7.0] — 2026-09-23

**Fázis 4 lezárva — Adatséma és perzisztens tárolás (SQLite & FAIR export).**

A korábbi szöveges jegyzőkönyvek és adatszigetek helyett strukturált, FAIR-megfelelő
adattárolási réteg jött létre (ADR-0004):

### Hozzáadva

#### Adattárolási réteg (`vqebd.storage`)
- `Database` — SQLite adatbáziskezelő WAL móddal, típusos `CHECK` megszorításokkal, indexeléssel és sémaverziózással (`schema_version = 1`).
- `export_to_csv`, `export_to_json` — determinisztikusan rendezett CSV és JSON exportáló modul.
- `scripts/export_results.py` — történeti adatok automatikus migrációja és betöltése (8 reprezentatív futtatás: L0, L1, L2 Qiskit/Cirq/qsim, L3a, L3b, L4 ZNE Richardson/Exp, L5 IBM Heron QPU).
- `tests/unit/test_storage.py` — 8 új egység- és integrációs teszt (séma, WAL, beszúrás, szűrés, CSV determinizmus, megszorítások).

#### Dokumentáció
- `docs/04_data_schema.md`, `docs/plan/phase_04.md`, `TP-F04` és `TR-F04`.
- Exportált referenciaállományok: `docs/figures/data/results_v1.csv` és `results_v1.json`.

---

## [0.6.0] — 2026-09-23

**Fázis 3 lezárva — Hibaenyhítési stratégiák (ZNE & Mitiq) (L4).**

A VQEBD pluginalapú hibaenyhítési réteggel bővült (ADR-0003), amely Zero-Noise
Extrapolation (ZNE) segítségével sikeresen csökkenti a zajt és helyreállítja a
kémiai pontosságot:

### Hozzáadva

#### Hibaenyhítési réteg (`vqebd.mitigation`)
- `MitigationStrategy` protokoll és `MitigationResult` rekord.
- `ZneLocalMitigation` — saját, **ISA- és layout-biztos** globális unitáris áramkör-hajtogatás (`fold_global_unitary`, $\lambda \in \{1, 3, 5\}$).
- Extrapolációs modellek (`extrapolation.py`): Richardson (Lagrange $\lambda \to 0$), lineáris, másodfokú/polinomiális és exponenciális.
- `MitiqZneMitigation` — opcionális Mitiq ZNE referencia (GPL-3.0 izolált).
- `NoMitigation` — nyers referencia.
- CLI és konfiguráció: `--mitigation none | zne_local | zne_mitiq`, `--extrapolator richardson | linear | quadratic | exponential`.
- L4 szintű jelentés és szerializáció a `VQEResult` rekordokban.

#### Dokumentáció és tesztek
- `docs/03_mitigation_test.md`, `docs/plan/phase_03.md`, `TP-F03` és `TR-F03`.
- Új egység- és validációs tesztek: `test_folding.py`, `test_extrapolation.py`, `test_mitigation_strategies.py`, `test_mitigation_validation.py`.

### Mért eredmények (H2, STO-3G, FakeManilaV2)

| Módszer | Extrapolátor | Energia (Ha) | Hiba az L1-hez (mHa) | Kémiai pontosság |
|---|---|---|---|---|
| Referencia (L0/L1/L2) | — | −1.137306 | 0.00 | ✅ |
| **Nyers (L3b)** | — | −1.121556 | +15.75 | ❌ |
| **`zne_local` (L4)** | **Richardson** | **−1.136959** | **+0.35** | **✅ IGEN** |
| **`zne_local` (L4)** | **Exponenciális** | **−1.136965** | **+0.34** | **✅ IGEN** |
| **`zne_mitiq` (L4)** | **Richardson** | **−1.137885** | **−0.58** | **✅ IGEN** |

---

## [0.5.0] — 2026-09-23

**Fázis 2 lezárva — Valódi hardveres futtatás IBM Heron QPU-n (L5).**

Megtörtént az első éles fizikai kvantumprocesszoros mérés az IBM Quantum felhőben
üzemelő, 156-qubites `ibm_kingston` Heron QPU-n:

### Hozzáadva

#### Hardveres backend
- `vqebd.backends.estimators.IBMQpuEnergyEvaluator` — valódi IBM Quantum Heron QPU kiértékelő (L5 szint), 156-qubites ISA transzpilációval és `observable.apply_layout()` illesztéssel.
- Új backend azonosító: `ibm_qpu` a `vqebd.config.BackendKind` és `vqebd.platforms.PLATFORMS` nyilvántartásban (`requires_quota=True`).
- `scripts/run_hardware_vqe.py` — automatizált hardveres mérési szkript az L2-n megtalált optimális $\theta^*$ pont kiértékelésére és a nyers adatok mentésére.
- `tests/unit/test_hardware_evaluator.py` — kvótavédett egység- és mocktesztek (`@pytest.mark.hardware`).

#### Dokumentáció és tesztek
- `docs/02_hardware_run.md`, `docs/plan/phase_02.md`, `TP-F02` és `TR-F02`.
- Nyers hardveres mérési adatok: `data/raw/hardware_h2_kingston.json` (Job ID: `dapq25kak42c73cj1hu0`).

### Mért eredmények (H2, 0.735 Å, STO-3G, ibm_kingston Heron QPU)

| Szint | Backend | Mód | Energia (Ha) | Hiba az L0-hoz (Ha) |
|---|---|---|---|---|
| **L0** | PySCF Full CI | — | −1.1373060358 | 0.0 |
| **L1** | Egzakt diag. | — | −1.1373060358 | $+1.33 \times 10^{-15}$ |
| **L2** | `qiskit_statevector` | SLSQP | −1.1373060358 | $+1.49 \times 10^{-15}$ |
| **L3a** | `qiskit_aer_shot` | COBYLA (8192 shot) | −1.1213780162 | $+1.59 \times 10^{-2}$ |
| **L3b** | `qiskit_aer_noisy` | COBYLA (FakeManila) | −1.0938632143 | $+4.34 \times 10^{-2}$ |
| **L5** | **`ibm_kingston` (Heron QPU)** | **8192 shot (Job: dapq25...)** | **−1.1412691258** | **−3.963 × 10⁻³ (−3.96 mHa)** |

---

## [0.4.0] — 2026-09-23

**Fázis 1b lezárva — Véges lövésszámú és zajos szimuláció (L3a / L3b).**

A VQE referencialánc két új szimulációs szinttel bővült, amelyek elkülönítik a
véges mintavételi (shot) zajt és a valódi eszköz kalibrációs zaját
kvótamentes szimulációban:

### Hozzáadva

#### Zajos és véges mintavételi szimuláció
- `vqebd.backends.estimators.AerShotEnergyEvaluator` — L3a szint (Qiskit Aer, 8192 shot).
- `vqebd.backends.estimators.AerNoisyEnergyEvaluator` — L3b szint (`FakeManilaV2` 5-qubites kalibrációs zajmodell, T1/T2 relaxáció, kapu- és kiolvasási hibák).
- Automatikus ISA transzpiláció és `observable.apply_layout()` illesztés az 5-qubites eszköztopológiára.
- CLI: `--backend qiskit_aer_shot | qiskit_aer_noisy`.
- L3a / L3b címkék és ansatz+zaj hibabontás a `VQEResult.report()` kimenetben.

#### Platform- és optimalizáló-biztonság
- Új bejegyzések a `vqebd.platforms.PLATFORMS` nyilvántartásban `qiskit_aer_shot` és `qiskit_aer_noisy` backendekre.
- Gradiens-alapú optimalizálókra (pl. `SLSQP`) futásidejű `RuntimeWarning` figyelmeztetés lép életbe zajos célfüggvény esetén.

#### Dokumentáció és tesztek
- `docs/01b_noisy_simulation.md`, `docs/plan/phase_01b.md`, `TP-F01B` és `TR-F01B`.
- `tests/validation/test_noisy_simulation.py` — 19 új automatikus teszteset (TC-1B01–TC-1B09).

### Mért eredmények (H2, 0.735 Å, STO-3G)

| Szint | Backend | Optimalizáló | Energia (Ha) | Hiba az L1-hez (Ha) |
|---|---|---|---|---|
| **L0** | PySCF Full CI | — | −1.1373060358 | 0.0 |
| **L1** | Egzakt diag. | — | −1.1373060358 | $1.33 \times 10^{-15}$ |
| **L2** | `qiskit_statevector` | SLSQP | −1.1373060358 | $1.49 \times 10^{-15}$ |
| **L3a** | `qiskit_aer_shot` | COBYLA (8192 shot) | −1.1213780162 | $+1.59 \times 10^{-2}$ |
| **L3b** | `qiskit_aer_noisy` | COBYLA (FakeManila) | −1.0938632143 | $+4.34 \times 10^{-2}$ |

---

## [0.3.0] — 2026-09-22

**Fázis 1M lezárva — Többplatformos validáció (Qiskit ↔ Cirq ↔ qsim).**

Az alaptervhez képest **új fázis**. Indoka: egy benchmark, amelynek eredménye
egyetlen könyvtár sajátossága lehet, nem benchmark. A platform önálló
benchmark-dimenzióvá vált (ADR-0006).

### Hozzáadva

#### Második platform
- `cirq-core 1.4.1` és `qsimcirq 0.22.1` a stackben. Az újabb Cirq-ágak
  `numpy>=1.25`, illetve `numpy~=2.1` korlátja miatt kizárva; az 1.4.1 egyúttal
  a Mitiq `cirq-core<1.5.0` pinjével is kompatibilis (Fázis 3).
- `vqebd.platforms` — platform-metaadatok: számábrázolás, **mért zajszint**,
  tolerancia, gradiens-biztonság, ajánlott optimalizáló.
- `vqebd.backends.conversion` — Qiskit → Cirq konverzió (Hamilton-operátor és
  áramkör), **mátrixszinten validálva**.
- `vqebd.backends.cirq_estimators` — `CirqEnergyEvaluator`, `QsimEnergyEvaluator`.
- CLI: `--backend qiskit_statevector | cirq_simulator | qsim`.

#### IBM-hitelesítés (a Fázis 2 előkészítése)
- `vqebd.credentials` — token betöltése három forrásból (környezeti változó →
  `.env` → `IBM.token` JSON), **maszkolt `repr()`-rel**; a titok csak explicit
  `reveal()` hívással érhető el.
- `scripts/check_ibm_access.py` — **kvótamentes** hozzáférés-ellenőrzés
  (csak olvasás), fiókdiagnosztikával.

#### Vizualizáció
- `scripts/gen_report_figures.py` — 5 ábra a **tényleges mérési adatokból**,
  CVD-validált palettával. A nyers adatok `docs/figures/data/*.json`.

#### Dokumentáció
- `docs/01m_multiplatform.md` — **„Hozzájárul-e a több platform a pontossághoz?"**
  — a mért, őszinte válasz, azzal együtt, hogy mit **nem** ad.
- `docs/plan/phase_01m.md`, `docs/adr/ADR-0006`, `TP-F01M` + `TR-F01M`.

### Mért eredmények (H2, 0.735 Å, STO-3G)

| Platform | Optimalizáló | E (Ha) | Eltérés a Qiskittől |
|---|---|---|---|
| `qiskit_statevector` | SLSQP | −1.137306035753 | referencia |
| `cirq_simulator` | SLSQP | −1.137306035753 | **4.4 × 10⁻¹⁶** |
| `qsim` | Powell | −1.137306006762 | **2.9 × 10⁻⁸** |

Qubit-sorrend (endianness) mátrixszintű igazolása:
fordított sorrenddel `max|ΔM| = 0.00`, egyenessel **1.59**.

### A fázis legfontosabb felfedezése

**A gradiens-alapú optimalizálók csendben téves minimumot találnak egyszeres
pontosságú platformon.** A SciPy véges-differencia lépésköze
`√ε₆₄ ≈ 1.49 × 10⁻⁸`, a qsim célfüggvény-zaja viszont `1.13 × 10⁻⁷` — nagyobb a
lépésköznél, ezért a becsült gradiens zajból származik (**8 nagyságrend** hiba).

| Optimalizáló | Qiskit | Cirq | qsim |
|---|---|---|---|
| SLSQP (gradiens) | 9 × 10⁻¹⁵ | 9 × 10⁻¹⁵ | **1.5 × 10⁻² ✗** |
| TNC (gradiens) | 1 × 10⁻¹³ | 4 × 10⁻¹⁵ | **2.0 × 10⁻² ✗** |
| Powell (deriváltmentes) | 1 × 10⁻¹⁵ | 0 | **2.9 × 10⁻⁸ ✅** |

**Ez egyetlen platformon nem derülhetett volna ki**: Qiskiten és Cirqen mind a
nyolc optimalizáló hibátlan. A hibamód a Fázis 1b-ben vagy 2-ben bukkant volna
elő — ott viszont már IBM-kvótát égetve, „sikeresen konvergált" futásnak álcázva.

Beépítve: a `run_vqe()` futásidejű `RuntimeWarning`-ot ad a veszélyes
kombinációkra, és minden platformnak van **mért** ajánlott optimalizálója.

### Változott (törő)
- **`BackendKind` átnevezés:** `"statevector"` → `"qiskit_statevector"`.
  Indok: a platform nélküli név három egzakt szimulátor mellett félreérthető.
- A `VQEResult` új mezői: `platform`, `precision`, `backend_tolerance_ha`,
  és a `within_backend_tolerance` tulajdonság.

### Javítva
- **Commitolt merge-konfliktusok** a `.gitignore` és a `LICENSE` fájlokban (a
  távoli repó csatolása után). A titokvédelem sértetlen maradt — ellenőrizve:
  a token egyetlen commitban sem szerepel.
- **Nem reprodukálható teljesítmény-állítás:** egy korábbi, egyszeri mérés 24
  qubiten 22-szeres qsim-gyorsulást közölt. Ismételt méréssel (min-of-3) a valós
  tartomány **3.6–9.1×**. Minden dokumentum javítva.
- `mypy`: a Cirq implicit re-exportjaihoz célzott override — a saját kód
  ellenőrzése változatlanul szigorú.

### Megjegyzés
A `matplotlib` explicit pint kapott: tranzitívan amúgy is települne, de az
ábrák közvetlen függősége, és egy csendes verzióváltás megváltoztathatná a
generált ábrákat.

---

## [0.2.0] — 2026-09-22

**Fázis 1 lezárva — H2-VQE szimulátoron.**

Az első valódi kvantumszámítás. A modul kiszámolja a H2 alapállapoti energiáját,
és — ami módszertanilag legalább ennyire fontos — **igazolja, hogy a kapott szám
helyes**, három egymástól független referenciához mérve.

### Hozzáadva

#### A VQE-mag
- `vqebd.config` — fagyasztott, hash-elhető konfiguráció stabil SHA-256
  ujjlenyomattal (`config_hash` a Fázis 4 adatsémájához).
- `vqebd.seeds` — determinisztikus, BLAKE2b-alapú seed-származtatás egyetlen
  mester-seedből, öt komponensre (ADR-0005).
- `vqebd.versions` — környezet-ujjlenyomat: csomagverziók + platform.
- `vqebd.chemistry` — molekula-definíciók (H2, LiH, BeH2), PySCF-meghajtó típusos
  burkolata, három fermion→qubit leképezés, L0/L1 referenciaenergiák.
- `vqebd.vqe` — UCCSD ansatz Hartree–Fock kezdőállapottal, saját SciPy-alapú
  optimalizáló-hurok konvergencia-naplóval, strukturált `VQEResult`.
- `vqebd.backends` — backend-független energiakiértékelő interfész
  (Fázis 1: `statevector`; a Fázis 1b/2 változatlan interfésszel bővíti).
- `vqebd.cli` + `python -m vqebd` — önállóan futtatható parancssori felület.

#### Függőségek
- A teljes kvantum-stack bekerült a `requirements.txt`-be, `==` pinnekkel:
  numpy 1.26.4 · scipy 1.13.1 · qiskit 1.4.6 · qiskit-aer 0.17.2 ·
  qiskit-nature 0.7.2 · qiskit-ibm-runtime 0.41.1 · pyscf 2.14.0 · ply 3.11.
- **Új:** `requirements.lock` — a teljes tranzitív fa (53 csomag) a megépült
  image-ből, `pip freeze --all`-lal.
- Dockerfile: `libgomp1` (a PySCF OpenMP-futásideje) és `*_NUM_THREADS=1`
  a lebegőpontos determinizmushoz.

#### Tesztelés
- **+108 automatikus teszt** (összesen 216): validációs, integrációs és egységszint.
- `tests/validation/test_h2_vqe.py` — a fizikai helyesség 23 tesztje.
- `tests/integration/test_cli.py` — a teljes lánc a parancssoron keresztül.
- `tests/unit/` — konfiguráció, seedek, verziók, optimalizáló (analitikus
  célfüggvényen, kvantumszimuláció nélkül).
- `tests/repo/test_requirements.py` — a pin ↔ lock konzisztencia és a GPL-licenc
  elkülönítés ellenőrzése.
- A negatív harness **8 → 11** esetre bővült (TC-N9…N11).

#### Dokumentáció
- `docs/plan/phase_01.md` — a Fázis 1 bővített terve.
- `docs/01_vqe_core.md` — a VQE-mag használata, architektúrája és korlátai.
- `docs/testing/TP-F01` + `TR-F01` — tesztterv és mérési jegyzőkönyv.

### Mért eredmények (H2, 0.735 Å, STO-3G)

| Szint | Energia (Ha) | Eltérés |
|---|---|---|
| Hartree–Fock | −1.1169989968 | — |
| **L0 — PySCF Full CI** | **−1.1373060358** | referencia |
| **L1 — egzakt diagonalizáció** | **−1.1373060358** | +1.33 × 10⁻¹⁵ Ha |
| **L2 — VQE** | **−1.1373060358** | +9.33 × 10⁻¹⁵ Ha |

Visszanyert korrelációs energia: **100.0000 %**. A hiba a kémiai pontosság
(1.59 × 10⁻³ Ha) körülbelül 10⁻¹²-szerese.

Mindhárom leképezés (Jordan–Wigner, paritás, Bravyi–Kitaev) ugyanazt az energiát
adja; a paritás-leképezés kétqubites redukcióval 4 helyett **2 qubitet** és 15
helyett **5 Pauli-tagot** igényel.

### Szigorítva az alaptervhez képest
- Az elfogadási tolerancia ±0.01 Ha helyett **±1.6 mHa** (kémiai pontosság),
  és **két független referenciához** mérve, nem egy irodalmi számhoz.
- A „többször lefuttatva ugyanaz" elvárásból **automatikus, bitre azonosságot
  követelő teszt** lett (AC-1.6).
- A `run_vqe()` `float` helyett strukturált `VQEResult`-ot ad vissza; az
  alapterv által kért szám ennek az `energy` mezője.

### Javítva
- A `scipy.optimize` `TNC` metódusa `maxfun`-t vár `maxiter` helyett; a rossz
  opciókulcsot a SciPy **csendben eldobta**, így az iterációs korlát nem
  érvényesült. Az ismeretlen opciókulcs mostantól hibát ad, nem figyelmeztetést.
- A `qiskit-nature` több mezője (`num_particles`, `num_spatial_orbitals`,
  `nuclear_repulsion_energy`) lehet `None`; ezt explicit ellenőrzés kezeli
  beszédes hibaüzenettel.
- A CLI külön modulba (`vqebd.cli`) került, hogy a `runner` ne fusson egyszerre
  csomagimportként és `__main__`-ként (`runpy` figyelmeztetés).

### Ismert korlát
- A `qiskit-nature 0.7.2` UCCSD-je a Qiskit 1.4 `NLocal` osztályát használja,
  ami `PendingDeprecationWarning`-ot ad. Külső csomag, a helyességet nem érinti.

---

## [0.1.0] — 2026-09-22

**Fázis 0 lezárva — Alapinfrastruktúra és repó-szerkezet.**

### Hozzáadva

#### Infrastruktúra
- Git-repó, MIT licenc (Kormos Attila, Claude AI), `.gitignore`, `.gitattributes`,
  `.dockerignore`.
- Mappaszerkezet: `src/vqebd/` (5 alcsomag), `tests/` (unit, integration, validation,
  repo), `docker/`, `docs/` (plan, adr, testing, figures), `dashboard/`, `data/`,
  `scripts/`.
- `docker/Dockerfile` — `python:3.11-slim`, **digest-tel rögzítve**
  (`sha256:da047cb8…95ba9`, Python 3.11.16), nem-root felhasználó (uid 1000),
  `PYTHONHASHSEED=0`, OCI-címkék, `HEALTHCHECK`.
- `docker/docker-compose.yml` — egyetlen `app` szolgáltatás, nevesített `data` volume,
  opcionális `.env` betöltés.
- `Makefile` — `build`, `test`, `verify`, `lint`, `format`, `typecheck`, `check`, `shell`.
- `.github/workflows/ci.yml` — lint, típusellenőrzés és teszt konténerben.
- `.env.example` — titokkezelési minta, valódi token nélkül.

#### Csomagváz
- `vqebd` csomag `__version__`, `AUTHORS`, `LICENSE` attribútumokkal; a verzió
  igazságforrása a `VERSION` fájl.
- `py.typed` jelölő (PEP 561).
- Öt dokumentált alcsomag-váz: `backends`, `chemistry`, `mitigation`, `storage`, `vqe`.

#### Tesztelés
- 9 tesztmodulnyi automatikus ellenőrzés a Fázis 0 tíz elfogadási kritériumára.
- `tests/repo/` — repó-hatókörű tesztek (szerkezet, verzióegyezés, titokhigiénia),
  amelyek a szállított image-ben automatikusan kihagyásra kerülnek.
- `tests/unit/` — kódtesztek, amelyek mindenhol futnak.
- ADR-0002 betartatása automatikus teszttel: a `qiskit_algorithms` importja tilos
  a `src/vqebd/` alatt.

#### Dokumentáció
- [`docs/plan/00_master_plan.md`](docs/plan/00_master_plan.md) — bővített mesterterv:
  öt referenciaszint (L0–L3b), technológiai stack, verziózási és tesztelési politika,
  kockázatnyilvántartás.
- [`docs/plan/phase_00.md`](docs/plan/phase_00.md) — a Fázis 0 bővített terve.
- [`docs/00_setup.md`](docs/00_setup.md) — telepítési és futtatási útmutató.
- [`docs/references.md`](docs/references.md) — **37 hivatkozás, ebből 35 gépileg
  DOI-validált** a Crossref/DataCite API-val (`scripts/gen_references.py`).
- Öt architektúra-döntés (ADR-0001…0005).
- [`docs/testing/TR-000_spike.md`](docs/testing/TR-000_spike.md) — négykörös előzetes
  műszaki felderítés mérési jegyzőkönyve, 9 megállapítással.
- [`docs/testing/TP-F00_alapinfrastruktura.md`](docs/testing/TP-F00_alapinfrastruktura.md)
  és [`TR-F00`](docs/testing/TR-F00_alapinfrastruktura.md) — a Fázis 0 tesztterve és
  jegyzőkönyve.

### Fontos megállapítások (TR-000)

Ezek a mérések a projekt műszaki irányát határozták meg:

- **M1** — A Mitiq 0.47.0 (`numpy<2.0`) és a Qiskit 2.x (`numpy>=2.0`) **nem
  telepíthető egy környezetbe**. A stack ezért Qiskit **1.4.6**-ra rögzítve (ADR-0001).
- **M2** — A `ply==3.11` a Mitiq qiskit-interfészének **rejtett függősége**;
  közvetlen függőségként kezeljük.
- **M3** — A Mitiq `qiskit↔cirq` konverziója **eldobja az inaktív qubiteket**
  (5 qubites ISA-áramkörből 2 qubites lesz), így ISA-szinten nem használható (ADR-0003).
- **M4** — A saját unitáris hajtogatás és a Mitiq `fold_global` **bitre azonos**
  kapuszámot ad (23 / 69 / 115 λ=1/3/5-nél).
- **M5** — A ZNE **nem javítja a readout-hibát**; a mérési hibaenyhítés önálló
  sémadimenzió.
- **M6** — A `FakeBackend`-ek realisztikus zajmodellt adnak **IBM-kvóta nélkül** →
  új **Fázis 1b** iktatódik be a tervbe.

### Megjegyzés a függőségekről
A `requirements.txt` ebben a fázisban **szándékosan üres** — az alapterv előírása
szerint a Fázis 0 image nem tartalmazhat kvantumkönyvtárat. A teljes, már feloldott
stack a Fázis 1-ben kerül be.

[Unreleased]: https://github.com/aiasz/VQEBD/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/aiasz/VQEBD/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/aiasz/VQEBD/compare/v0.11.0...v1.0.0
[0.11.0]: https://github.com/aiasz/VQEBD/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/aiasz/VQEBD/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/aiasz/VQEBD/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/aiasz/VQEBD/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/aiasz/VQEBD/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/aiasz/VQEBD/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/aiasz/VQEBD/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/aiasz/VQEBD/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/aiasz/VQEBD/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/aiasz/VQEBD/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/aiasz/VQEBD/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/aiasz/VQEBD/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/aiasz/VQEBD/releases/tag/v0.1.0
