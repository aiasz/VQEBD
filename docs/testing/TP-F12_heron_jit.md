# TP-F12 — Fázis 12 tesztterv (saját kiolvasási kalibráció ugyanabban a jobban)

| | |
|---|---|
| **Azonosító** | TP-F12 |
| **Dokumentum-verzió** | 1.0.0 |
| **Dátum** | 2026-12-09 |
| **Fázis** | 12 — Saját kiolvasási kalibráció: megjósolja-e így a zajmodell a gépet? |
| **Terv** | [`phase_12.md`](../plan/phase_12.md) (2.1.0) |
| **Szerző** | Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — a terv és a tesztterv szövegét az MI írta a szerző kérésére, lásd [`AI_DISCLOSURE.md`](../../AI_DISCLOSURE.md). A hardveres pilotot a szerző engedélyezte (2026-12-09) |
| **Státusz** | **A 12.A-min és a 12.A-teljes (kód, kvóta nélkül) tesztjei kész; a pilot (P0) lefutott 2026-12-09-én (67 QPU-s), kiértékelése a `phase_12.md` 5.7 fejezetében. A protokoll befagyasztása a szerző jóváhagyására vár; a sorozat (J1–J24) nem indult el.** |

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
| **TC-1209** | AC-12.3 | **H12:** mindhárom intervallum a sávban → egyenértékű; kettő → részben; kevesebb → elutasítva; széles intervallum nulla átlaggal sem egyenértékű; 16 blokk alatt nem értékelhető; a tervezettnél több blokk nem számít bele | `tests/unit/test_heron_jit_analysis.py` |
| **TC-1210** | AC-12.3 | **megállási szabály:** a dokumentált számok (1,29; 6,6 mHa 24 blokkra; 6,0 mHa 20-ra); pontosan a küszöb fölött áll meg, bármelyik geometrián; az átlag és a 10. utáni blokkok nem számítanak; 10 blokk előtt nincs pillantás | ugyanott; `tests/integration/test_heron_jit_analysis_script.py` |
| **TC-1211** | AC-12.7 | az F1–F8 számításai mesterséges blokkokon: modell-létra és naiv jóslatok (csak korábbi blokkokból), régebbi mátrix (MS-k), rögzített kapurész (MS-fix), hibaköltségvetés (a két rés összege a gép − modell eltérés), tükör és koherencia, szórás-felbontás (a lövészaj képlete független szimulációval egyezik), híd-mérés, friss kalibrációjú blokkok, a job belső sorrendje | `tests/unit/test_heron_jit_analysis.py` |
| **TC-1212** | AC-12.3, AC-12.7 | **az elemző szkript fájlokon:** ismert egyenértékű sorozat → egyenértékű; ismert modellhiba → elutasítva; a pilot nincs a próbában, de rögzített viszonyítás (MS-fix); megváltozott előrejelzés-fájl, hézagos sorozat vagy idegen protokollú blokk megállítja; a job után commitolt előrejelzést kimutatja | `tests/integration/test_heron_jit_analysis_script.py` |
| **TC-1213** | AC-12.7 | a modell a job indulásakor érvényes (történeti) kalibrációval: változatlan kalibrációnál az előrejelzést adja vissza, romló kapuhibánál nő (hamis backenddel, hálózat nélkül) | `tests/integration/test_heron_jit_runner.py` |
| **TC-1214** | — | a terv 3. fejezetének számai tesztelt kóddal (E3, E4, E7, E12, E13, E16, E17); az E16 gyors számítása független, lassú szimulációval egyezik | `tests/unit/test_heron_jit_power.py`; `scripts/heron_jit_power.py` → `design_checks.json` — ✅ egyezik a tervvel (`phase_12.md` 3. fejezet) |
| **TC-1215** | AC-12.10 | minden Fázis 12 blokk- és előrejelzés-fájl megfelel a sémának, a sérült blokkot a séma elutasítja; a lapos CSV-k pontosan azok, amiket az exportáló ír; **az energia a CSV-kből, a projekt kódja nélkül visszaszámolható**; minden futtatott áramkör a saját kivonata alatt tárolva | `tests/repo/test_data_package.py` |
| **TC-1216** | AC-12.9, AC-12.10 | a Fázis 11 blokkfájljai megfelelnek az utólag leírt sémának; a CSV-export egyezik a blokkfájlokkal; a `FROZEN`, az `analysis.json` és a blokkfájlok bájtra azonosak a `v1.1.0` kiadáséval (`SHA256SUMS`); a Fázis 11 protokolljának ujjlenyomata változatlan | ugyanott; `tests/unit/test_heron_jit.py` |
| **TC-1217** | AC-12.4 | `--dry-run` P0: 0 QPU-s, beküldés nélkül lefut, megírja az előrejelzés-fájlt | kézi végrehajtás 2026-12-09-én, `p0.log` — ✅ |
| **TC-1218** | AC-12.4, AC-12.5, AC-12.6 | a P0 valódi futtatása: a kapuk átengedik; az előrejelzés commitja (13:26:18 UTC) megelőzi a jobot (13:26:48 UTC); a tényleges QPU-idő 67 s (becslés 69 s), a kvóta 208 → 275 s; a kimenet teljes; az önellenőrzés átment | `p0.json`, `p0_shots.npz`, `p0.log`; `phase_12.md` 5.7 — ✅ |
| **TC-1219** | AC-12.5 | a `protocol-f12-frozen` címke megelőzi a J1-et | a befagyasztáskor (a szerző jóváhagyásával) |
| **TC-1220** | AC-12.7, AC-12.8 | a sorozat kiértékelése: H12 betű szerint, a megállási szabály a J10 után, az F1–F8 mind közölve | `scripts/analyze_heron_jit.py` a mérések után (`TR-F12`) |

## 3. A mérések kapui (nem teszt, hanem eljárás)

Minden hardveres blokk (J1 … J24) előtt, sorrendben: (1) friss `--dry-run`, amely megírja az előrejelzés-fájlt; (2) az
előrejelzés-fájl commitja és feltöltése; (3) a szerző külön igenje; (4) a futtató élő `usage()` ellenőrzése és a commit
ellenőrzése. A blokk után: a kimeneti fájl, az önellenőrzés és a kvóta-állás ellenőrzése; a következő blokk csak ezek
után, legkorábban két nap múlva. Automatikus ütemezés nincs.

## 4. Ismert korlátok a tesztekben

- A hamis backend (`FakeFez`) nem az `ibm_kingston`: a tesztek a kód helyességét igazolják, nem a gép viselkedését.
- A futáskori (történeti) kalibrációval számoló szkript valódi lekérdezéssel még nem futott; a pilotra a következő
  szárazfutáskor érdemes lefuttatni (csak olvasás, 0 QPU-s).
- A teljes tesztkészletből egy teszt a repó egy nem követett, helyi fájlja (`SECRETS.md`) miatt bukik (CRLF sorvég); ez a
  Fázis 12-től független, a követett fájlokat nem érinti.

*Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc*
