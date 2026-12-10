# TP-F12 — Fázis 12 tesztterv (saját kiolvasási kalibráció ugyanabban a jobban)

| | |
|---|---|
| **Azonosító** | TP-F12 |
| **Dokumentum-verzió** | 1.1.0 |
| **Dátum** | 2026-12-09 |
| **Fázis** | 12 — Saját kiolvasási kalibráció: megjósolja-e így a zajmodell a gépet? |
| **Terv** | [`phase_12.md`](../plan/phase_12.md) (2.2.0) |
| **Szerző** | Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — a terv és a tesztterv szövegét az MI írta a szerző kérésére, lásd [`AI_DISCLOSURE.md`](../../AI_DISCLOSURE.md). A hardveres pilotot a szerző engedélyezte (2026-12-09) |
| **Státusz** | **A 12.A-min, a 12.A-teljes és a 12.A-javítás (kód, kvóta nélkül) tesztjei kész; a pilot (P0) lefutott 2026-12-09-én (67 QPU-s), kiértékelése a `phase_12.md` 5.7 fejezetében. A részletes átnézés (5.8) változtatásai és a protokoll befagyasztása a szerző jóváhagyására várnak; a sorozat (J1–J24) nem indult el.** |

---

## 1. Mit kell igazolni

1. **A mérés azt méri, amit gondolunk:** a bitstringekből számolt energia egyezik az Estimator-útéval; a qubitek sorrendje
   és a kiolvasási mátrix iránya nem cserélődhet fel észrevétlenül (konvenció-teszt, amelyben a hibás változat **elbukik**).
2. **Az előrejelzés a job előtt rögzül:** az előrejelzés-fájl nélkül, módosítva, feltöltetlenül vagy elavultan nincs
   beküldés; az elemzés megáll, ha a fájl a beküldés óta megváltozott.
3. **A kvótát a kód védi:** a 80%-os határ, az engedély, a befagyasztott protokoll és a felülírás tilalma tesztelt.
4. **Az elemzés a mérés előtt kész:** a H12 és a megállási szabály ismert tulajdonságú, mesterséges sorozaton azt adja,
   amit a terv 7–8. fejezete előír; a pilot soha nem kerül a próbába.
5. **Az adat a projekt kódja nélkül is használható:** séma, lapos CSV, az áramkörök kivonata; a Fázis 11 kiadott fájljai
   bájtra változatlanok.
6. **Lefutott mérés nem vész el, és nem mérhető újra** (terv 6. fejezet, 2.2.0): ha az eredmény nem ér vissza, vagy a
   kiértékelés hibára fut, a blokk a job azonosítójából, beküldés nélkül befejezhető; bukott önellenőrzés után a sorozat
   megáll.
7. **A próbába csak érvényes, egyszer számolt blokk kerül, és befejezetlen sorozatra nincs ítélet** (terv 6–7. fejezet):
   szabályos fájlnév, egyedi job, időrend, átment önellenőrzés, a mentett kiértékelés teljes újraszámolása; a korai
   lezárás csak írásos nyilatkozattal, a felsorolt külső okok egyikével.
8. **A két munkarész együtt is működik:** a futtató által írt fájlokat az elemző a teljes, 24 blokkos menetben elfogadja
   (közös főpróba virtuális eszközön).

## 2. Tesztesetek

| Eset | AC | Ellenőrzés | Fájl / mód |
|---|---|---|---|
| **TC-1201** | AC-12.1 | a bitstringekből számolt energia = az állapotvektor várható értéke (θ\* és általános paraméterek mellett is); az egzakt MK mintavételi hibán belül egyezik a Fázis 11 mintavételes modelljével | `tests/integration/test_heron_jit_circuits.py` |
| **TC-1202** | AC-12.2 | **konvenció-teszt:** eltérő, aszimmetrikus kiolvasási hibájú szimulátoron a saját mátrix visszaadja az eszköz hibáit; a felcserélt qubitekkel vagy megfordított mátrixszal számoló változat elbukik | ugyanott |
| **TC-1203** | AC-12.2 | **zárt hurok „virtuális eszközzel”:** ismert kiolvasási mátrix és kapuzaj mellett a saját mátrixos modell eltérése statisztikailag nulla; az elrontott „közölt” mátrix és a többlet-kapuzaj torzítását az elemzés kimutatja | `tests/integration/test_heron_jit_runner.py` |
| **TC-1204** | AC-12.1 | a blokk terve: 17 áramkör a terv sorrendjében és lövésszámaival; a geometriák sorrendje blokkonként váltakozik; a tükör-áramkör valódi inverz (általános paraméterekkel is), és a transzpiler nem egyszerűsíti ki; a koherencia-próba követi a közölt T1/T2-t | `tests/unit/test_heron_jit.py`, `tests/integration/test_heron_jit_circuits.py` |
| **TC-1205** | AC-12.2 | a mátrixok: a gyakoriságokból becsült, az összevont (a darabszámok, nem a gyakoriságok összege), a szorzat alakú és a közölt adatból épített mátrix; az enyhítés a mátrix inverze; az önellenőrzés | `tests/unit/test_heron_jit.py` |
| **TC-1206** | AC-12.4 | a kvótakapu a szárazfutást is megtagadja 80% fölött; engedély, `FROZEN`, az előző blokk kimenete nélkül nincs beküldés; a lefutott blokk nem írható felül | `tests/integration/test_heron_jit_runner.py` |
| **TC-1207** | AC-12.5 | beküldés csak akkor, ha az előrejelzés-fájl commitolva van, a commit óta nem módosult, fel van töltve, legfeljebb 6 órás, és ugyanahhoz a blokkhoz, protokollhoz és áramkörökhöz készült | ugyanott; `tests/unit/test_git_state.py` |
| **TC-1208** | AC-12.6 | a mentett blokk teljes: gyakoriságok, lövésenkénti adat, a két saját kalibráció, a közölt kalibráció, a végrehajtási szakaszok, az áramkörök kivonata, az előrejelzés commitja; a bukott önellenőrzés megállítja a sorozatot, de az adat megmarad | `tests/integration/test_heron_jit_runner.py` |
| **TC-1209** | AC-12.3 | **H12:** mindhárom intervallum a sávban → egyenértékű; kettő → részben; kevesebb → elutasítva; széles intervallum nulla átlaggal sem egyenértékű; 16 blokk alatt nem értékelhető; a tervezettnél több blokk nem számít bele; **megállás után az ítélet „nem igazolható”**, akkor is, ha a blokkok önmagukban egyenértékűséget mutatnának | `tests/unit/test_heron_jit_analysis.py` |
| **TC-1210** | AC-12.3 | **megállási szabály:** a dokumentált számok (1,29; 6,6 mHa 24 blokkra; 6,0 mHa 20-ra); pontosan a küszöb fölött áll meg, bármelyik geometrián; az átlag és a 10. utáni blokkok nem számítanak; 10 blokk előtt nincs pillantás | ugyanott; `tests/integration/test_heron_jit_analysis_script.py` |
| **TC-1211** | AC-12.7 | az F1–F8 számításai mesterséges blokkokon: modell-létra és naiv jóslatok (csak korábbi blokkokból), régebbi mátrix (MS-k), rögzített kapurész (MS-fix), hibaköltségvetés (a két rés összege a gép − modell eltérés), tükör és koherencia, szórás-felbontás (a lövészaj képlete független szimulációval egyezik), híd-mérés, friss kalibrációjú blokkok, a job belső sorrendje | `tests/unit/test_heron_jit_analysis.py` |
| **TC-1212** | AC-12.3, AC-12.7 | **az elemző szkript fájlokon:** ismert egyenértékű sorozat → egyenértékű; ismert modellhiba → elutasítva; a pilot nincs a próbában, de rögzített viszonyítás (MS-fix); megváltozott előrejelzés-fájl, hézagos sorozat vagy idegen protokollú blokk megállítja; **a nyers gyakoriságokból nem reprodukálható mentett kiértékelés (átírt eredmény vagy átírt gyakoriság) megállítja**; a megállított sorozat későbbi blokkjai nem adnak ítéletet; a job után commitolt előrejelzést kimutatja | `tests/integration/test_heron_jit_analysis_script.py` |
| **TC-1213** | AC-12.7 | a modell a job indulásakor érvényes (történeti) kalibrációval: változatlan kalibrációnál az előrejelzést adja vissza, romló kapuhibánál nő (hamis backenddel, hálózat nélkül) | `tests/integration/test_heron_jit_runner.py`; kézi végrehajtás a valódi felületen a P0-ra 2026-12-09-én (csak olvasás, 0 QPU-s): az újraépített áramkörök kivonata egyezik, az eltérés az előrejelzéstől 0,00 mHa — ✅ |
| **TC-1214** | — | a terv 3. fejezetének számai tesztelt kóddal (E3, E4, E7, E12, E13, E16, E17); az E16 gyors számítása független, lassú szimulációval egyezik | `tests/unit/test_heron_jit_power.py`; `scripts/heron_jit_power.py` → `design_checks.json` — ✅ egyezik a tervvel (`phase_12.md` 3. fejezet) |
| **TC-1215** | AC-12.10 | minden Fázis 12 blokk- és előrejelzés-fájl megfelel a sémának, a sérült blokkot a séma elutasítja; a lapos CSV-k pontosan azok, amiket az exportáló ír; **az energia a CSV-kből, a projekt kódja nélkül visszaszámolható**; minden futtatott áramkör a saját kivonata alatt tárolva | `tests/repo/test_data_package.py` |
| **TC-1216** | AC-12.9, AC-12.10 | a Fázis 11 blokkfájljai megfelelnek az utólag leírt sémának; a CSV-export egyezik a blokkfájlokkal; a `FROZEN`, az `analysis.json` és a blokkfájlok bájtra azonosak a `v1.1.0` kiadáséval (`SHA256SUMS`); a Fázis 11 protokolljának ujjlenyomata változatlan | ugyanott; `tests/unit/test_heron_jit.py` |
| **TC-1217** | AC-12.4 | `--dry-run` P0: 0 QPU-s, beküldés nélkül lefut, megírja az előrejelzés-fájlt | kézi végrehajtás 2026-12-09-én, `p0.log` — ✅ |
| **TC-1218** | AC-12.4, AC-12.5, AC-12.6 | a P0 valódi futtatása: a kapuk átengedik; az előrejelzés commitja (13:26:18 UTC) megelőzi a jobot (13:26:48 UTC); a tényleges QPU-idő 67 s (becslés 69 s), a kvóta 208 → 275 s; a kimenet teljes; az önellenőrzés átment | `p0.json`, `p0_shots.npz`, `p0.log`; `phase_12.md` 5.7 — ✅ |
| **TC-1219** | AC-12.5 | a `protocol-f12-frozen` címke megelőzi a J1-et | a befagyasztáskor (a szerző jóváhagyásával) |
| **TC-1220** | AC-12.7, AC-12.8 | a sorozat kiértékelése: H12 betű szerint, a megállási szabály a J10 után, az F1–F8 mind közölve | `scripts/analyze_heron_jit.py` a mérések után (`TR-F12`) |
| **TC-1221** | AC-12.6 | **helyreállítás (K11):** ha az eredmény nem ér vissza vagy üres, a futtató 5-ös kóddal áll meg, és a részleges fájl a jobot az előrejelzés-fájl kivonatához és commitjához köti; a `--recover` csak a szolgáltató szerint kész (`DONE`) job eredményét veszi át, **soha nem küld be jobot**, engedély és kvótakapu nélkül fut, és megtagadja, ha az előrejelzés-fájl nem az, amelyhez a job kötve van; a helyreállított blokk kiértékelése ugyanaz a rögzített függvény | `tests/integration/test_heron_jit_runner.py` (`test_a_lost_result_…`, `test_a_missing_result_…`, `test_recover_…` ×5) |
| **TC-1222** | AC-12.6 | **a mért adat megmarad (K12):** ha a kiértékelés a job után hibára fut (4-es kód), a gyakoriságok a részleges fájlban vannak, és a blokk beküldés nélkül befejezhető; a tervezett lövésszámmal nem egyező gyakoriság megmarad, de blokkfájl nem lesz belőle; bukott önellenőrzés után a következő blokk megtagadva; a megőrzött korábbi kísérletek (fájl és jobazonosító) a végleges blokkfájlba kerülnek; a korábbi kísérlet lövésenkénti adata nem íródhat felül | ugyanott (`test_an_evaluation_error_…`, `test_counts_that_do_not_add_up_…`, `test_the_next_block_is_refused_…`, `test_earlier_attempts_…`, `test_a_rerun_does_not_overwrite_…`) |
| **TC-1223** | AC-12.6, AC-12.10 | **mi futott valójában (K13):** a blokkfájl rögzíti a Sampler tényleges beállításait (a szolgáltatóra hagyott értékek megjelölve), az eszköz alapértelmezett ismétlési várakozását, a szoftververziókat és a kód commitját; a közölt kalibráció pillanatképéből a qubitpár zajmodellje önmagában újraépíthető | ugyanott (`test_the_block_file_records_what_actually_ran`, `test_the_settings_dump_…`, `test_the_noise_model_can_be_rebuilt_…`) |
| **TC-1224** | AC-12.10 | **áramkör-jegyzék (K14):** sorozatblokk — szárazfutásban sem — fut, ha egy most felépített áramkör kivonata eltér a `circuits/MANIFEST.json`-tól; a jegyzék a pilot áramkörei; a naiv jóslat csak akkor érvényes, ha minden korábbi blokk kimenetéből készült (a korábbi blokk lefutása előtt írt előrejelzés nem küldhető be) | ugyanott (`test_a_series_block_is_refused_when_a_circuit_differs_…`, `test_a_forecast_written_before_an_earlier_block_finished_…`, `test_dry_run_says_which_earlier_blocks_are_missing_…`); `tests/repo/test_data_package.py` (`test_the_circuit_manifest_is_the_pilot_…`) |
| **TC-1225** | AC-12.3, AC-12.7 | **mely blokkok számítanak (K6 kiegészítése):** csak a `j1.json` … `j24.json` nevű fájl; álnév (`j01.json`), 24 fölötti sorszám, ugyanaz a job két blokkban, a pilot jobja a sorozatban, megsérült időrend, más blokkhoz készült előrejelzés, bukott önellenőrzésű blokk, hiányzó geometria, hibás szerkezetű fájl → az elemzés megáll (2-es kód, nem hibakövetés); a befejezetlen blokk részleges fájlja megállítja, és megmondja a teendőt; a megőrzött kísérletek nem számítanak bele, de fel vannak sorolva; a mentett kiértékelés **minden** száma újraszámolva | `tests/integration/test_heron_jit_analysis_script.py` (`test_only_canonically_named_…`, `test_the_same_job_…`, `test_the_job_of_the_pilot_…`, `test_blocks_must_follow_…`, `test_a_forecast_written_for_another_block_…`, `test_a_block_with_a_failed_self_check_…`, `test_a_series_without_all_three_geometries_…`, `test_every_stored_number_…`, `test_a_malformed_block_file_…`) |
| **TC-1226** | AC-12.3 | **befejezetlen sorozat és lezárás (terv 7/6):** 24 blokk alatt, nyilatkozat nélkül nincs ítélet („folyamatban”), akkor sem, ha az intervallumok éppen beleférnek; a `SERIES_ENDED.json` csak a négy felsorolt külső okkal, az utolsó mentett blokkra, az utolsó blokk jobja utáni kelettel érvényes; a határnapra hivatkozó lezárás a határnap (2027-04-30) előtt nem mondható ki; 16 blokk alatt lezárva sincs ítélet | ugyanott (`test_a_running_series_gets_no_verdict_…`, `test_the_end_of_the_series_must_be_declared_…`, `test_the_end_date_cannot_be_invoked_…`, `test_the_end_cannot_be_declared_before_…`, `test_a_declared_end_before_the_sixteenth_block_…`); `tests/unit/test_heron_jit_analysis.py` |
| **TC-1227** | AC-12.7 | **az előre megnevezett érzékenységi vizsgálatok (É1–É8, terv 6. fejezet):** a másik kalibrációs készlet ugyanazzal a szabállyal, és az eltérő ítélet megjelölése; szakaszátlagos intervallum (közvetlen számítással egyezik); autokorreláció és trend; Hodges–Lehmann-becslő az egzakt előjeles rangintervallummal; egy blokk elhagyása; kapuzaj nélküli összehasonlító modell és páros összevetés; a két készlet homogenitás-próbája és a végrehajtási szakaszok szerinti bontás; páratlan–páros különbség; a tökéletes modell aránya a sávon belül. **Egyik sem mond saját ítéletet.** A valódi piloton: a két kalibrációs készlet eltér (p ≈ 0,02) | `tests/unit/test_heron_jit_analysis.py`; `tests/integration/test_heron_jit_analysis_script.py` (`test_the_full_series_carries_…`, `test_a_verdict_that_depends_on_the_calibration_set_…`, `test_the_real_pilot_shows_…`, `test_the_real_forecast_points_…`, `test_noise_free_simulation_…`) |
| **TC-1228** | AC-12.3, AC-12.6, AC-12.7 | **közös főpróba virtuális eszközön** (hálózat és kvóta nélkül; a futtató és az elemző valódi kódja, szimulált naptárral: blokk kétnaponként 2027-01-04-től): 24 blokk, közben elveszett eredmény → `--recover` (J3, 60 órával később), bukott önellenőrzés → megőrzés → ismétlés (J7), a szolgáltatónál hibára futott job → megőrzés → új futás (J12), kiértékelési hiba → `--recover` a mentett gyakoriságokból (J15); az elemző 1, 9, 10, 15, 16, 23 és 24 blokk után; lezárási nyilatkozat 15 és 16 blokknál; hat ellenpróba a kész könyvtár másolatán (átírt gyakoriság, átírt kiértékelés, átírt előrejelzés, álnevű fájl, hézag, másolt blokk); séma, jegyzék, exportáló. Két menet: valósághű és a valódinál ~10× nagyobb kiolvasási hibájú eszközön | kézi végrehajtás 2026-12-09-én — ✅ (1) a valódi gép nagyságrendjének megfelelő kiolvasási hibával (0,6–1,5%) mind a 62 lépés a várt módon: a pillantás nem állít meg, 24 blokknál „egyenértékű” (itt a „gép” zaja maga a modell); ✅ (2) a valódinál ~10× nagyobb kiolvasási hibával a pillantás megállít (0,735 Å: 8,0 mHa a 6,63-as küszöb fölött), az ítélet a 24. blokkig „nem igazolható”. Megfigyelés a (2) menetben: egy szárazfutás egyszer átmeneti fájlzárolási hibával megtagadta a futást (három konténer futott egyszerre) — a beküldés előtt történik, megismétlendő |
| **TC-1229** | AC-12.6 | **a helyreállítás útja a valódi felületen** (csak olvasás, 0 QPU-s): a pilot lefutott jobja új folyamatból, az azonosítójával lekérve `DONE` állapotú; a 17 gyakoriságtábla és a három végrehajtási szakasz egyezik a `p0.json`-nal; a lekért eredményből számolt eltérés a mentettel azonos; a végrehajtási beállítások és a qubitpár utasításai a valódi eszközről kiolvashatók; a valódi eszközre most felépített áramkörök megfelelnek a jegyzéknek | kézi végrehajtás 2026-12-09-én — ✅ |

## 3. A mérések kapui (nem teszt, hanem eljárás)

Minden hardveres blokk (J1 … J24) előtt, sorrendben: (1) friss `--dry-run`, amely megírja az előrejelzés-fájlt; (2) az
előrejelzés-fájl commitja és feltöltése; (3) a szerző külön igenje; (4) a futtató élő `usage()` ellenőrzése és a commit
ellenőrzése. A blokk után: a kimeneti fájl, az önellenőrzés és a kvóta-állás ellenőrzése; a következő blokk csak ezek
után, legkorábban két nap múlva. Automatikus ütemezés nincs.

**Ha a futtató nem 0-val áll meg** (2.2.0): **5** — az eredmény nem érkezett meg: a blokkot nem mérjük újra, hanem
`--block JN --recover` (beküldés nélkül; ha a job még fut, később újra); csak ha a szolgáltató szerint a job hibára
futott vagy törölték, őrizzük meg a részleges fájlt `jN_megszakadt_K.partial.json` néven, és a blokk friss
szárazfutással újra indítható. **4** — a kiértékelés hibára futott: a mért adat megvan, az ok elhárítása után
`--recover`. **3** — az önellenőrzés elbukott: a sorozat áll, amíg az ok ki nem derül és rögzítve nincs; a fájlok
`jN_onellenorzes_K.json` és `jN_onellenorzes_K_shots.npz` néven megőrzendők, a blokk ugyanazzal a sorszámmal
megismétlendő. **2** — a kvótakapu megtagadta. A blokkok **csak a projekt rögzített konténerképében** futnak: az
áramkörök kivonata a `PYTHONHASHSEED=0` beállítás mellett reprodukálható, más környezetben a jegyzék-ellenőrzés
megtagadja a futást.

## 4. Ismert korlátok a tesztekben

- A hamis backend (`FakeFez`) nem az `ibm_kingston`: a tesztek a kód helyességét igazolják, nem a gép viselkedését.
- A helyreállító mód a valódi felületen csak olvasással, a pilot kész jobján van kipróbálva; valódi megszakadt futás
  nem volt. Nem ellenőrizhető előre, meddig őrzi a szolgáltató egy lefutott job eredményét — ezért a helyreállítást a
  megszakadás után haladéktalanul el kell végezni.
- A lezárási nyilatkozat négy oka közül a kód csak a határnapot és az időrendet tudja ellenőrizni; a másik három ok
  valódiságát a nyilatkozat szövege és a szárazfutások naplója igazolja.
- A futáskori (történeti) kalibrációval számoló szkript valódi lekérdezéssel egyetlen blokkra (P0) futott; a kimenetét
  (`running_calibration.json`) a sorozat blokkjai után kell előállítani és commitolni.
- A teljes tesztkészletből egy teszt a repó egy nem követett, helyi fájlja (`SECRETS.md`) miatt bukik (CRLF sorvég); ez a
  Fázis 12-től független, a követett fájlokat nem érinti.

*Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc*
