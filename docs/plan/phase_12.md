# Fázis 12 — Saját kiolvasási kalibráció és hardveres hibaköltségvetés: felderítő mérés, majd előrejelzési próba (`v1.2.0` terv)

| | |
|---|---|
| **Fázis** | 12 *(a Fázis 11 kísérleti ágának folytatása; a mesterterv 10. „közösségi visszacsatolás" fázisától független)* |
| **Dokumentum-verzió** | 1.0.0 *(a 0.4.0 tartalma, a szerző jóváhagyásával; a 0.1.0 változat megvitatása után átdolgozva, egy második, a tervet nem ismerő iránykeresés után kiegészítve, majd a szerző kérésére végzett harmadik átnézés alapján átdolgozva; a változásokat a 4.1, a 4.3–4.5 és a 15. fejezet írja le)* |
| **Dátum** | 2026-12-01 *(0.3.0: 2026-11-28)* |
| **Státusz** | **JÓVÁHAGYVA (2026-12-01, 14. fejezet):** a szerző a 14. fejezet javaslatait elfogadta (a 8. kérdésben az emberi visszajelzés kérését; külső regiszterről külön döntés nem született). Indulhat a 12.A (kód és tesztek, QPU-idő nélkül). Kód még nem készült, hardveres futtatás nem történt, QPU-idő nem fogyott; minden hardveres blokkhoz külön szerzői jóváhagyás kell. A 3. fejezet számai előzetes, kvóta nélküli ellenőrzésekből származnak (a K6 újraszámolja). |
| **Célverzió** | `v1.2.0` |
| **Tesztterv** | `TP-F12` *(a 12.A lépésben készül el)* |
| **Előzmény** | [`phase_11.md`](phase_11.md), [`TR-F11`](../testing/TR-F11_heron_modell.md) (13.6, 17., 18., 20., 21.), `v1.1.0` |
| **Szerző** | Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — az irányt a szerző kérésére (2026-11-27) gondoltuk végig, majd szintén a szerző kérésére az AiaszAI többügynökös MI-rendszerrel vitattuk meg, és a szerző kérésére (2026-11-28) az iránykeresést megismételtük; a szerző kérésére (2026-12-01) az MI a 0.3.0 változatot alaposan átnézte, majd a szerző kérte, hogy a javaslatok alapján, átgondolva dolgozzuk át (4.5); a terv szövegét és az előzetes számításokat az MI készítette, a döntések a szerzőéi (14. fejezet), lásd [`AI_DISCLOSURE.md`](../../AI_DISCLOSURE.md) |

> **Fontos a tervről.** Ez — a Fázis 11 tervéhez hasonlóan — nem külső regiszterben előre regisztrált protokoll, hanem a
> repóban, git-időbélyeggel rögzítendő **belső előzetes meghatározás**. Az MI írta; a döntéseket (14. fejezet) a szerző hozza
> meg. A tervet három MI-ellenőrzés érte: egy független MI-ellenőrző (külön ügynök) újraszámolta a 0.1.0 változat számait, az
> AiaszAI (más nyelvi modellek) két körben bírálta az irányt, majd egy második iránykeresésben — a terv ismerete
> nélkül — újra megvizsgálta (4.3); végül a tervet író MI (Claude) új munkamenetben — tehát **nem független** ellenőrzőként —
> a döntési szabályt a Fázis 11 adataiból vett paraméterekkel szimulálta (4.5). **Mind MI-kimenet, nem emberi szakértői
> vélemény**; az állításaikat, ahol lehetett, a projekt adataiból, helyi számítással és célzott irodalmi kereséssel
> ellenőriztük (3. és 4. fejezet).

---

## 0. Összefoglaló

**A felvetés.** A Fázis 11 a zajmodellt az IBM által **közölt** kalibrációs adatokból építette; ezek a mi mérésünknél
7–86 órával korábbi állapotot írtak le. A felvetés: ne ezekhez viszonyítsunk, hanem **mérjük meg mi magunk**, amit meg
tudunk mérni — elsősorban a kiolvasási hibát —, és a modellt ebből építsük.

**A megvitatás eredménye: az irány jó, de az első változat fő kérdése túl magától értetődő volt.** Ha a kiolvasási
mátrixot ugyanabban a jobban mérjük, mint a H₂-energiát, és a modell hibájának 60–75%-a kiolvasás, akkor a modell szinte
szükségszerűen javul — ezt hat héten át, 20 blokkal bizonyítani keveset érne. Az átdolgozott terv ezért három dolgot
változtat:

1. **A fő kérdés valódi előrejelzés lesz.** Nem az a kérdés, hogy az *egyidejű* saját mérés jobb-e, hanem hogy a **két
   nappal korábbi saját kiolvasási mérés, a job előtt fájlba írva,** jobb alap-e, mint a közölt kalibráció legjobb
   felhasználása. Ennek gyakorlati tétje is van: meddig érvényes egy saját kiolvasási kalibráció, kell-e egyáltalán minden
   jobba.
2. **Két szakasz, közte döntési ponttal.** Előbb egy **felderítő** szakasz (pilot, majd 10 blokk, ~3 hét), amely
   megméri azt, amit a Fázis 11 után csak becsülni tudunk: a blokkok közti valódi szórást, a kiolvasás elmászásának
   időskáláját és a gép hibájának forrásonkénti bontását. A **megerősítő** szakasz csak akkor indul, ha ezekből előre
   rögzített képlet szerint legfeljebb 20 blokk elég a hatás ±3,0 mHa pontosságú becsléséhez. A Fázis 11 pilotja egyetlen
   blokk volt, és a megerősítő mérésről utólag derült ki, hogy kevés hozzá a 8 blokk — ezt a hibát nem ismételjük meg.
3. **Gazdagabb blokk, ugyanabban a jobban:** minden bitstring mentve, saját kiolvasási kalibráció a mérés előtt és után,
   tükör-áramkör a kapuzaj közvetlen mérésére, rövid koherencia-próba. Ez egyben a Fázis 11 előre kimondott következő
   lépése: a reziduumok elemzése (`phase_11.md` 3. fejezet), immár olyan adattal, amelyből a hiba forrása kiolvasható.

**Mibe kerül.** Az 1. szakasz ~417 QPU-s (a pilot ~72 s decemberben, a tíz blokk és a mini-jobok ~345 s januárban), a
keret legfeljebb ~70%-áig akkor is, ha minden egyetlen 28 napos ablakba esne; a 2. szakasz (ha lesz) blokkonként ~31 s,
10–20 blokk. Új függőség és környezetváltás nem kell (3. fejezet). Párhuzamosan, QPU-idő nélkül javasolt a lezárt negatív
eredmény rövid angol összefoglalója és **emberi** visszajelzés kérése (13. fejezet).

**A második átnézés (2026-11-28).** A szerző kérésére az iránykeresést megismételtük úgy, hogy az AiaszAI **nem látta ezt
a tervet**, csak a projekt állapotát. A független javaslatok többsége ugyanide jutott (saját, futás előtti kiolvasási
kalibráció), a fő irány tehát nem változott. Ami változott: (1) az újdonságot **szűkebben** fogalmazzuk meg — az az
általános állítás, hogy a friss saját mérés többet ér a napi kalibrációnál, az irodalomban ismert (4.4); (2) bekerült egy
**QPU-idő nélküli előtanulmány** az IBM történeti kalibrációs adataiból (5.4); (3) a blokk elemei lövés- és bizonytalansági
költségvetést kaptak (5.2); (4) a döntési szabály számítása pontosabb lett (7. fejezet); (5) a kezdés időpontja külön
döntés lett, mert a későbbi kezdés több keretet és időt ad az emberi visszajelzésre (9.2, 14. fejezet).

**A harmadik átnézés (2026-12-01).** A szerző kérésére a 0.3.0 változatot az MI újra átnézte, és a döntési szabályt a
Fázis 11 adataiból vett paraméterekkel szimulálta (4.5; E12–E15). A fő irány itt sem változott, de öt dolog igen:
(1) a 7. fejezet régi szabálya a szimuláció szerint csak ~6–31% eséllyel engedte volna indítani a 2. szakaszt — akkor is,
ha a valódi hatás a tervezési hatás kétszerese —, ezért a blokkszámot a hatás **becslésének pontossága** határozza meg
(7. fejezet); (2) az **elsődleges végpont a kiolvasás szintjén** méri az előrejelzést, a H₂-mérés lövészaja nélkül (5.5);
az energiaszintű kérdés megmarad, rögzített sorrendben másodikként (8.1); (3) a megerősítő kérdés viszonyítási alapja a
közölt adat **legjobb** felhasználása (aszimmetrikus kiolvasás, MKa), nem a Fázis 11 szimmetrikus modellje; (4) bekerültek
a **naiv jóslatok** („a gép ma is annyit téved, mint az előző blokkban” — a Fázis 11-ben ez nagyjából olyan jó volt, mint a
közölt modell, E12) és egy blokkonként **változó ellenőrző áramkör**, amelynél naiv jóslat nincs; (5) az előrejelzéseket már
az 1. szakaszban is a job előtt commitoljuk, és az adat **feldolgozhatóságát** külön megtervezzük (séma, lapos CSV,
áramkörök, külön adat-DOI; 5.6). A pilot a 12.A után, decemberben, a sorozat 2027 januárjában (9.2).

**Közérthetően.** A Fázis 11-ben a kvantumgép „műszerlapjából” (a gyártó korábbi méréseiből) építettünk számítógépes
másolatot, és azt kérdeztük, megjósolja-e, mennyit téved a valódi gép. Nem sikerült kimutatni, hogy elég jól megjósolná.
Olyan ez, mint egy mérleg pontatlanságát a régi hitelesítési lapból megmondani. Az új terv két lépése: (1) **próbamérések**
— minden mérés előtt és után mi magunk teszünk ismert súlyt a mérlegre, és többféle ellenőrző mérést is végzünk, hogy
lássuk, *miből* adódik a tévedés, és mennyit változik a mérleg egyik napról a másikra; (2) ha a próbamérések szerint a
kérdés elég pontosan megválaszolható, **igazi jóslat**: a tegnapelőtti saját próbamérésből előre leírjuk, mennyit fog ma
tévedni a mérleg, és csak utána mérünk. A jóslatot a legegyszerűbb tippel is összevetjük — „ma is annyit téved, mint
legutóbb” —, mert egy műszerlapnak legalább ennél jobbnak kell lennie; és néha olyan súlyt is teszünk a mérlegre, amilyet
még sosem, mert ott a „legutóbb” nem segít, csak a jó modell. Három dolgot
érdemes szem előtt tartani: a kvantumgép továbbra sem „pontos” (nyers hibája a Fázis 11-ben 8–55 mHa volt, a kémiai
pontosság 1,6 mHa) — a kísérlet a *másolatot* teszteli, a mérce a valódi gép, a pontos értéket klasszikus számítás adja; a
saját próbamérés is géphasználat; és egy gép, egy qubitpár, egy molekula eredménye nem általánosítható.

---

## 1. Honnan jön a felvetés, és mit jelent pontosan

| Mikor | Mi történt | Hol |
|---|---|---|
| 2026-11-12 … 11-22 | Az `ibm_kingston` 10 napig nem közölt új kalibrációt a qubitpárunkra; a C6 85,8 órás adatokkal futott. A szerző ezt jelezte az IBM támogatásának. | TR-F11 12.1, 14.2 |
| 2026-11-23 | Az IBM válasza — a szerző tájékoztatása szerint; a szövegét az MI nem látta — egy oktatóanyagra hivatkozott. **Az oktatóanyag** szerint a közölt értékek olyan eljárásból származnak, amely „typically run about once a day”, a qubitek ennél gyorsabban is elmászhatnak, és a javasolt módszer a **futás előtti saját karakterizálás**. | TR-F11 13.6 |
| 2026-11-26 | A szerző a végleges jegyzőkönyv átnézésekor nyolc kérdést tett fel. A 4. (külön van-e a 0→1 és az 1→0 tévesztés) vezetett a szimmetrikus kiolvasás korlátjának felismeréséhez; a 7. éppen azt kérdezte, mennyit javítana egy futás előtt mért kiolvasási mátrix. | TR-F11 21.2 |
| 2026-11-26 | A jegyzőkönyv a lehetséges következő irányok között elsőként a saját, futás előtti karakterizálást nevezi meg. | TR-F11 20., 21.3 |
| 2026-11-27 | A szerző kérése: az irányt alaposan végig kell gondolni és meg kell tervezni; majd: az ötletet az AiaszAI-vel is meg kell vitatni, van-e jobb folytatás. | ez a dokumentum |
| 2026-11-28 | A szerző kérése: az iránykeresést az AiaszAI-vel még egyszer le kell futtatni, és az eredményt újra át kell nézni. | 4.3–4.4 |

**Mit jelent pontosan.** A zajmodell bemenete eddig az IBM `backend.properties()` adatai voltak (T1, T2, kiolvasási hiba,
kapuhibák). A felvetés szerint a bemenet egy része **saját mérés** legyen. Ez három dolgot változtat, és a tervnek ezeket
szét kell választania: (1) az **időpontot** (órák–napok helyett másodpercek vagy — az előrejelzésnél — két nap); (2) a
**körülményt** (a kiolvasási hibát pontosan úgy mérjük, ahogy a saját áramkörünk kiolvas: ugyanaz a két qubit, egyszerre
kiolvasva); (3) a **módszert** (saját négy áramkör az IBM kalibrációs eljárása helyett).

**Mit nem jelent.** Nem jelenti a gép pontosságának javítását, és a Fázis 11 eredménye sem változik: az változatlanul
közölve marad (H1 elutasítva), a küszöbét utólag nem módosítjuk.

---

## 2. Miért érdemes: mit mutatott a Fázis 11

Minden sor a `TR-F11` végleges (1.0.1) jegyzőkönyvéből való. A 17. és a 21. szakasz megfigyelései **utólagosak és
felderítők** — okot nem bizonyítanak, de kijelölik, hol érdemes keresni.

| # | Megfigyelés | Számok | Forrás |
|---|---|---|---|
| B1 | A modell hibájának nagy része kiolvasási hiba | a modellben a nyers hiba ~60–75%-a | `phase_11.md` M11 |
| B2 | A kiolvasás modellezése nélkül a modell sokkal rosszabb | H2 igaz: +252 mHa² [+131; +373], mind a 8 blokkban | TR-F11 15.2 |
| B3 | A gépen a kiolvasás hatása (nyers − TREX) nagyobb, mint a modellben, és blokkonként sem követi | 0,735 Å: 24,6 ↔ 17,4 mHa; r = −0,15 / −0,56 / −0,35 | TR-F11 17.2/2 |
| B4 | A modell ingadozását a q1 **közölt** kiolvasási hibája hajtja, a gépé ezt nem követi | r(modell, q1 kiolvasás) = +0,87 … +0,90; r(gép, q1 kiolvasás) = −0,16 / −0,58 / +0,01 | TR-F11 17.2/1 |
| B5 | A modell a kiolvasást szimmetrikusnak vette, pedig a q1-nél az 1→0 tévesztés 9 blokkból 8-ban nagyobb | pl. C5: 2,44% ↔ 0,88%; a 0,735 Å-es állapot 98,8%-ban éppen erre érzékeny | TR-F11 18.11, 21.2/4 |
| B6 | A közölt aszimmetrikus értékekkel a javulás kicsi | 0,735 Å: +7,72 → +6,46 mHa (a torzítás ~1/6-a) | TR-F11 21.2/4 |
| B7 | **Felső becslés:** ha a modell a gép saját, egyidejű kiolvasási hatását használná, a 0,735 Å-es torzítás nagy része eltűnne | +7,72 [+1,15; +14,29] → **+0,57 [−2,00; +3,15]**; 1,5 Å: +0,16 [−2,31; +2,62]; 2,0 Å: −1,20 [−2,58; +0,18] | TR-F11 21.2/7 |
| B8 | A közölt T2 egyszer irreálisan kicsi volt; a modell ~8 mHa-t ugrott, a gép alig | q1 T2 = 22 µs (C7) → 301 µs (C8); modell 32,5 → 24,4 mHa, gép 35,4 → 32,2 mHa (0,735 Å) | TR-F11 21.2/3 |
| B9 | A friss közölt kalibráció nem bizonyult pontosabbnak egy rögzítettnél | 8-ból 6 blokkban a rögzített (B0) kalibráció egyezett jobban | TR-F11 15.4 |
| B10 | Két job között órák is eltelhettek | a nyers job a C2-nél 15,0, a C6-nál 18,2 órát állt sorban | TR-F11 21.2/5 |
| B11 | A gép Pauli-tagonkénti viselkedése nem volt visszamérhető | az Estimator csak az összesített energiát adta; bitstringek nincsenek | TR-F11 21.2/1 |
| B12 | A terv előre kimondta a negatív eredmény következményét | „a reziduumok elemzése (drift? áthallás? egy-qubites hiba?) a következő lépés” | `phase_11.md` 3. |
| B13 | A legegyszerűbb jóslat — „a gép ma is annyit téved, mint az előző blokkban” — nagyjából olyan jó volt, mint a közölt modell | 0,735 Å, C2–C9: négyzetes középhiba 8,4 ↔ 7,3 mHa (naiv ↔ modell); a kiugró C1 nélkül (C3–C9) 4,6 ↔ 6,7 mHa; 1,5 Å: 6,0 ↔ 4,8; 2,0 Å: 2,5 ↔ 2,6 | E12 *(utólagos, 2026-12-01)* |

**Mit mond ez együtt.** B6 és B7: a *közölt* adatok jobb felhasználása alig segít, a gép *saját* kiolvasási viselkedése
viszont — a felső becslés szerint — az eltérés nagy részét megmagyarázná. B7 azonban **csak becslés** (a TREX-ből
visszaszámolva), és csak az *egyidejű* kiolvasásról szól. Hogy egy *korábbi* saját mérés mennyit ér, arról nincs adat;
B11 miatt azt sem tudjuk, a gép hibája tagonként miből áll. Ezt a kettőt méri meg az 1. szakasz. B13 pedig figyelmeztet:
a „jobb a közölt modellnél” gyenge mérce. Ugyanannak az áramkörnek a megismétlésére a modellnek a naiv jóslatot is meg
kellene vernie; a valódi haszna ott lehet, ahol naiv jóslat nincs — egy korábban le nem futtatott áramkörnél (5.2, F10).

---

## 3. Előzetes ellenőrzések (2026-11-27, kvóta nélkül)

A projekt saját konténerében (`vqebd:1.1.0`, hálózat nélkül), a mentett Fázis 11-es adatfájlokból és helyi szimulációból.
**Előzetes becslések:** eldobható szkriptekből származnak, amelyek nem részei a repónak; a 12.A lépésben tesztelt
szkriptként bekerülnek (`scripts/heron_jit_power.py`), és az 1. szakasz előtt újraszámoljuk őket.

| # | Ellenőrzés | Eredmény | Következmény |
|---|---|---|---|
| E1 | Megvan-e a szükséges eszköz a rögzített környezetben (Qiskit 1.4.6, Aer 0.17.2, qiskit-ibm-runtime 0.41.1)? | A `SamplerV2` és az `execution_span` modul importálható | **Nem kell környezetváltás** és új függőség. Az IBM-oktatóanyag Qiskit ≥ 2.0-t kér, de az a teljes, 156 qubites csomaghoz kell; két qubithez néhány egyszerű áramkör elég |
| E2 | Ugyanolyan mérés-e a Sampler nyers mérése, mint a Fázis 11 „nyers” (Estimator, resilience 0) mérése? | Az 5.H nyers jobjának mentett metaadata: `enable_measure: false`, `enable_gates: false`, `measure_mitigation: false`, `num_randomizations: 1` | Az 5.H nyers mérése twirling és enyhítés nélküli sima mintavétel volt; a Sampler ugyanezt adja, bitstringekkel. A Fázis 11 blokkfájljai a szerver metaadatát nem tárolták: a C1–C9-re ez **következtetés** (ugyanaz a kódút; a nyers jobok szórása és ensemble-hibája megegyezik, ami egyetlen randomizációra utal). A pilot „híd-mérése” (9.1) hardveren is ellenőrzi |
| E3 | Mibe kerül egy lövés? | nyers job: 49 152 lövés / 15 QPU-s = **0,305 ms/lövés** (C1–C9, mind a kilenc blokkban 15 s); 5.H: 81 920 lövés / 24 s = 0,293 ms/lövés | A költség jó közelítéssel a lövésszámmal arányos (9.1). A Sampler tényleges költségét a pilot méri újra |
| E4 | Mekkora a mérés saját lövészaja? | a nyers energia blokkon belüli standard hibája (C1–C9 átlaga): **2,99 / 2,42 / 1,67 mHa** (0,735 / 1,5 / 2,0 Å) | Alsó korlát a blokkok közti szórásra: 8192 lövéssel a 0,735 Å-nél ~3 mHa alá nem mehet |
| E5 | Működik-e a saját mátrixos modell elvben? — zárt hurkú szimuláció „virtuális eszközzel” (ismert, aszimmetrikus és enyhén korrelált kiolvasási mátrix, 0,4–2,0%-os tévesztések; a valódi H₂-áramkör és θ\*; 4000 ismétlés) | a saját mátrixból épített modell eltérése a „géptől”: **−0,06 / +0,05 / +0,01 mHa** (torzítatlan); egy szándékosan elavult, szimmetrikus „közölt” mátrixszal: +5,7 / +3,4 / +3,5 mHa | Az eljárás torzítatlan, ha a kiolvasás klasszikus tévesztési mátrixszal leírható — ezt a feltevést a hardver teszteli (R4) |
| E6 | Mennyi zajt visz a modellbe maga a kalibráció? (ugyanaz a szimuláció) | állapotonként 8192 kalibrációs lövéssel **~1,6 / 0,7 / 0,7 mHa** (4096-tal ~2,1 / 1,1 / 0,9). Két szórás különbségéből becsült értékek, ±0,1–0,2 mHa bizonytalanok (a független ellenőrzés saját szimulációja 0,735 Å-nél 1,4–1,9 mHa-t adott) | Állapotonként 8192 lövés (4096 a mérés előtt + 4096 utána) észszerű |
| E7 | Mekkora szórás várható a blokkok között? — a Fázis 11 legjobb helyettesítője: TREX-gép − kiolvasás nélküli modell (C1–C8) | átlag +0,75 / +0,77 / −1,32; szórás **4,41 / 3,76 / 2,35 mHa**; a TREX-mérés lövészajának (3,08 / 2,52 / 1,79 mHa, C1–C9 átlaga) levonása után ~3,2 / 2,8 / 1,5 mHa „valódi” blokk-közi eltérés marad (n = 8, nagyon bizonytalan) | A szórás **nem ismert elég pontosan** egy megerősítő mérés megtervezéséhez — ezért kell a felderítő szakasz |
| E8 | Kimutatható lett volna-e a javulás a Fázis 11 adatából? — helyettesítő páros összevetés a 0,735 Å-nél: \|gép − közölt modell\| − \|gép − B7 felső becslése\|, blokkonként | +24,5; +6,1; +1,5; −2,2; +6,6; +4,7; −0,9; +6,2; +8,8 mHa (C1…C9): átlag **+6,1**, szórás **7,8** (a C1 nélkül +3,9, ill. 3,9) | A javulás valószínű, de a páros különbség szórása 3,9 és 7,8 között bármi lehet — ettől függ, hogy 10 vagy 50 blokk kellene (7. fejezet). Ráadásul ez az *egyidejű* kiolvasás felső becslése, nem a két nappal korábbié |
| E9 | Mennyire érzékeny a modell a kiolvasási mátrix elmászására? (helyi számítás) | ha az 1→0 tévesztés mindkét qubiten 0,1 százalékponttal változik: **0,8 / 0,5 / 0,5 mHa**; 0,5 százalékponttal: 4,2 / 2,4 / 2,5 mHa | A korábbi saját mátrixból adott előrejelzés csak akkor jó, ha a kiolvasás két nap alatt legfeljebb néhány tized százalékpontot mászik el. **Hogy így van-e, nem tudjuk** — az 1. szakasz méri meg |
| E10 | Használható-e a tükör-áramkör (U·U†) a kapuzaj mérésére? (helyi szimuláció, a Heron-adatokhoz hasonló nagyságrendű zajjal) | a \|00⟩-ba visszatérés hiánya ~1,2–1,3%; fele akkora kapuzajnál ~0,9%, kétszeresnél ~2,0–2,1%; T2 = 22 µs mellett ~2,9%. 4096 lövéssel a hiány standard hibája ~0,17 százalékpont | A kétszeres kapuzaj vagy egy B8-szerű hibás T2 geometriánként is ≥ 4 standard hibányi jel: a tükör-áramkör olcsó, jó diagnosztika. **Korlát:** a tükrözés a rendszeres (koherens) hibák egy részét kioltja, ezért végpontnak nem alkalmas (4.1) |
| E11 | Befér-e az ingyenes keretbe? | a keret 2026-11-26-án 465 / 600 s; 11-30-án 114 s szabadul fel (TR-F11 22.4), utána 12-02 és 12-24 között a C1…C9 blokkonkénti 39 s-a | A pilot legkorábban 2026-11-30 után indítható; 2026-12-24-re a Fázis 11 használata teljesen kifut, a januári sorozat a keret legfeljebb ~70%-áig ér (9.2) |

**Kiegészítő ellenőrzések (2026-12-01, a harmadik átnézés; kvóta nélkül, a `c1…c9.json` blokkfájlokból és szimulációval).**
Ezek is eldobható szkriptekből származnak; a K6 tesztelt változatba veszi át és újraszámolja őket.

| # | Ellenőrzés | Eredmény | Következmény |
|---|---|---|---|
| E12 | Mennyire jó a Fázis 11 adatán a **naiv jóslat**? A blokk nyers gépi hibáját az előző blokk nyers hibájával (perzisztencia), ill. az eddigi blokkok átlagával jósoljuk, és ezt a közölt modellel (MK) vetjük össze | négyzetes középhiba, C2–C9 (0,735 / 1,5 / 2,0 Å): MK 7,3 / 4,8 / 2,6; perzisztencia 8,4 / 6,0 / 2,5; átlag 10,9 / 6,0 / 2,7 mHa. A kiugró C1 nélkül (C3–C9): MK 6,7 / 5,0 / 2,7; perzisztencia 4,6 / 5,0 / 2,3; átlag 4,9 / 3,7 / 2,1 mHa | A C1 után a gép elég stabil volt ahhoz, hogy a naiv jóslat a 0,735 Å-nél felérjen a modellel — a perzisztencia 4,6 mHa-je szinte tiszta lövészaj (√2 · 3 mHa). A naiv jóslatok a modell-létrába kerülnek (5.3); a modell igazi próbája egy változó, le nem futtatott áramkör (5.2) |
| E13 | Mennyit **ingadozik** blokkonként a közölt kiolvasási modell eltérése a gép kiolvasási hatásától? Helyettesítő: (nyers − TREX) − (modell kiolvasással − kiolvasás nélkül) | C1–C9 (0,735 / 1,5 / 2,0 Å): átlag +7,1 / +2,5 / +1,1 mHa, szórás 8,7 / 5,7 / 4,2; a két job lövészajának (4,3 / 3,5 / 2,5) levonása után ~7,6 / 4,5 / 3,4 mHa. A C1 nélkül a 0,735 Å-nél: átlag +5,0, ~4,4 mHa ingadozás | **Felső becslés** (a nyers és a TREX-job között órák teltek el, B10; a TREX sem tökéletes). A közölt kiolvasási modell hibája tehát nemcsak állandó torzítás, hanem blokkonként ~4 mHa-t ingadozik is — ez határozza meg a végpont szórását, bármelyik szinten mérjük (7. fejezet) |
| E14 | Mennyi eséllyel **indítható** a 2. szakasz, és mennyi eséllyel ad választ? Szimuláció: a közölt kiolvasási eltérés N(4,2…6,0; 3,0…4,4) mHa (E13), két nap alatti elmászás 0 / 0,8 / 2,5 / 4,2 mHa (0 / 0,1 / 0,3 / 0,5 százalékpont, E9), kalibrációs zaj 1,6 mHa (E6), kapumodell-eltérés N(0,6; 3,2) (B7, E7), H₂-lövészaj 3,0 mHa (E4); 9 felderítő érték, 6000 ismétlés | **A 0.3.0 szabálya** (energiaszintű végpont, 80%-os erő 3,0 mHa-re a szórás felső határával): indítható 6–31%, indul *és* a (0.3.0-beli) H12 igaz 2–13%. Ugyanez a szabály kiolvasási szintű végponttal: indítható 13–68%. **Pontossági szabállyal és kiolvasási szintű végponttal** (7. fejezet): indítható 54–98%, jellemzően 12–15 blokkal; a kiolvasási kérdés (H12a) igaz 24–73%, az energiaszintű (H12b) 11–50% — a legkisebb értékek a 0,5 százalékpontos elmászásnál, ahol a régi saját mátrix valóban nem jobb | A régi szabály nagy valószínűséggel akkor is „nem indítható”-t adott volna, ha a hatás a tervezési hatás kétszerese — a 7. fejezet ezért pontossági szabályra vált, és a végpont a kiolvasás szintjére kerül (5.5). A paraméterek durvák (E13 felső becslés), a számok csak nagyságrendet mutatnak |
| E15 | Beszámíthatók-e az 1. szakasz blokkjai a 2. szakasz próbájába („belső pilot”)? Szimuláció: nincs valódi hatás, a blokkszámot a 8 felderítő érték szórásából választjuk, és a 8 érték is a próbába kerül | az elsőfajú hiba 5% helyett 5,5–11% (a valódi szórástól függően; Wilcoxon és t-próba hasonlóan) | Nem számíthatók be — a terv eredeti döntése (6. fejezet) helyes, változatlan |

---

## 4. Az irány megvitatása

### 4.1 Az első változat (0.1.0) és a bírálata

**Az első változat:** saját kiolvasási mátrix ugyanabban a jobban; két megerősítő kérdés (jobb-e a saját mátrixos modell a
közöltnél; ±3,0 mHa-en belül van-e az átlagos eltérés); 1 pilot + 20 blokk, ~6 hét, ~564 QPU-s.

**A bírálat** (AiaszAI, két kör; MI-modellek válaszai) és amit belőle elfogadtunk:

| # | Kifogás | Értékelés | Mi lett belőle |
|---|---|---|---|
| 1 | **A „jobb-e” kérdés szinte magától értetődő:** ha a modellhiba nagy része kiolvasás, és azt ugyanabban a jobban mérjük, a javulás konstrukcióból adódik | **jogos** — a 0.1.0 is jelezte („részben magától értetődő”), de nem vonta le a következtetést | az egyidejű saját mátrixos modell csak leíró; a megerősítő kérdés **időbeli előrejelzés** (8. fejezet) |
| 2 | **A ±3,0 mHa-es egyenértékűségi próba alultervezett:** saját becslésünk szerint 20 blokkal is 35–90% az esély | **jogos** | nem marad megerősítő kérdés; leíróan közöljük |
| 3 | **A blokkok közti szórást nem ismerjük,** mégis hat hétre köteleznénk el magunkat | **jogos** (E7, E8) | **felderítő szakasz** előbb, döntési ponttal (6–7. fejezet) |
| 4 | Olcsó kiegészítések ugyanabban a jobban sokkal többet adnának: tükör-áramkör, Hartree–Fock-referencia, koherencia-próba, minden bitstring mentése | **jogos**; a tükör-áramkört helyi számítással ellenőriztük (E10) | bekerültek a blokkba (5.2) |
| 5 | A tükör-áramkör a koherens hibák egy részét kioltja, ezért a modell javára torzíthat | elfogadva (ismert tulajdonság; a projektben nem mértük) | a tükör-áramkör **diagnosztika**, nem végpont |
| 6 | A blokkszámot ne a felderítő szórás pontbecsléséből, hanem annak felső konfidenciahatárából számoljuk, előre rögzített képlettel és plafonnal | **jogos** | 7. fejezet |
| 7 | 6 felderítő blokk kevés a szórás becsléséhez; legalább 8–10 kell | **jogos** (8 blokknál a szórás 80%-os felső határa ~1,35-szöröse a becslésnek, 6-nál ~1,46-szorosa) | 8 blokk (a 0.4.0-ban 10, 9 kétnapos értékkel) |
| 8 | Az előrejelzést minden job **előtt** fájlba kell írni és commitolni | **jogos** | 8.2 |
| 9 | Érdemesebb lenne hibaenyhítéseket összehasonlítani azonos lövésköltségen (saját mátrix ↔ TREX ↔ ZNE), 4–6 qubiten is | **nem vettük át fő iránynak** (4.2, C) — a második körben a bíráló is a zajmodell-validálást tartotta értékesebbnek | tartalék irány, ha a megerősítő szakasz nem indítható |
| 10 | A legszűkösebb erőforrás nem a QPU-idő, hanem a külső (emberi) visszajelzés | **jogos**; a Fázis 11 R6 javaslata (emberi statisztikus) sem teljesült | párhuzamos, QPU nélküli sáv (13. fejezet) |

### 4.2 A megfontolt irányok

| | Irány | Mellette | Ellene | Döntés |
|---|---|---|---|---|
| **A** | **Kétszakaszos terv:** felderítő hibaköltségvetés saját kiolvasási kalibrációval → előrejelzési próba | a Fázis 11 előre kimondott következő lépése (B12); a legerősebb bizonyíték (B1–B7) erre mutat; a megerősítő kérdés valódi előrejelzés; a kötelezettség először csak ~3 hét; a második, a tervet nem ismerő iránykeresés is a saját kiolvasási kalibrációt rangsorolta elsőnek (4.3) | két qubiten nincs QPU-megtakarítás — az érték diagnosztikai és módszertani | **javasolt** |
| B | Az első változat: egyidejű saját mátrix, 20 megerősítő blokk | egyszerű | a 4.1 1–3. kifogása | elvetve |
| C | Hibaenyhítések összehasonlítása azonos lövésköltségen | relatív összevetés, robusztus az elmászásra; gyakorlati kérdés | a projekt saját áttekintése szerint a hibaenyhítések hardveres összehasonlítása ismert terület, a zajmodell-validálás látszott nyitottnak ([`10_literature_positioning.md`](../10_literature_positioning.md) 3. és 6.); két qubiten a kiolvasás dominál, az eredmény előre sejthető; 4–6 qubites UCCSD-nél a saját zajos szimulációnk mélységi falat mutatott (LiH (2e,3o): +466 mHa) | tartalék |
| D | Skálázás 4–8 qubitre (ahol a modell tényleg megtakarítana) | ez lenne a gyakorlati haszon | korai: két qubiten sem értjük az eltérést; egyszerre túl sok új változó | későbbi fázis, ha az A után a modell kapu- és koherenciarésze megbízhatónak látszik |
| E | Teljes saját karakterizálás az IBM-oktatóanyag szerint (kiolvasás, T1, T2, randomizált benchmarking) | minden bemenet saját | új környezet (Qiskit ≥ 2.0, a rögzített lock megbontása); ha minden egyszerre változik, nem tudjuk, mi segített | elvetve; a koherencia-próba (5.2) ennek olcsó töredéke |
| F | A gép időbeli stabilitása önálló eredményként | biztosan lesz mérési eredmény | önmagában kevés | **az A része** (6. fejezet, F3) |
| G | Replikáció másik qubitpáron vagy eszközön | az általánosíthatóság egyetlen útja | a Fázis 11 szabálya szerint új tanulmány; előbb egy páron értsük meg | későbbi fázis |
| H | A mérés szüneteltetése, a negatív eredmény megírása és külső visszajelzés | 0 QPU-s; a legnagyobb hiányt pótolja | a mérést nem helyettesíti | **párhuzamos sáv** (13. fejezet) |
| I | A zajmodell **rangsorolási** képessége: megjósolja-e legalább a qubitpárok (vagy beállítások) sorrendjét a H₂-energiahibára *(a második iránykeresés új javaslata, 4.3)* | olcsó (néhány pár, egy geometria); az „egy qubitpár” korlátot is érinti; mindkét kimenetel közölhető | a kalibráció-alapú qubit- és elrendezésválasztás ismert terület (4.4); ha a párok kiolvasási hibája nagyon eltér, a sorrend magától értetődő, ha kevéssé, a blokkok közti szórás (E7) mellett eldönthetetlen; több pár a Fázis 11 szabálya szerint új tanulmány | tartalék; az 5.4 előtanulmány megmutatja, van-e a párok között elég nagy és tartós különbség |
| J | Többqubites kiolvasási felmérés minden blokkban (közölt ↔ mért kiolvasási hiba 12–16 qubiten, ~+1,3 s blokkonként) | a kiolvasási részre enyhítené az „egy qubitpár” korlátot | sok qubit egyidejű kiolvasása más körülmény, mint a pár mérése (áthallás); a fő kérdéshez nem kell; a blokk már így is széles (4.3) | **nem kerül az 1. szakaszba**; a közölt adatokról az 5.4 ad ingyenes képet |
| K | A hardveren futó (zárt hurkú) optimalizálás | a VQE „igazi” formája | 15–18 órás sorban állás és 600 s-os keret mellett kivitelezhetetlen; a QPU-optimalizálót a Fázis 11 óta nem használjuk | elvetve |

### 4.3 A második iránykeresés (2026-11-28)

**Miért és hogyan.** Az első megvitatásban az AiaszAI a kész tervet bírálta — egy bíráló pedig hajlamos abból kiindulni,
amit elé tesznek. A szerző kérésére ezért az iránykeresést megismételtük úgy, hogy az első két futás **csak a projekt
állapotát** kapta meg (eredmények, keret, korlátok), ezt a tervet nem.

| Futás | Mit kapott | Mit kértünk |
|---|---|---|
| 1 | csak a projekt állapotát | három független javaslattevő három-három iránya, majd összehasonlítás, rangsor és egyetlen ajánlás |
| 2 | csak a projekt állapotát | szigorú bíráló szerepében: melyik egy kísérletet látná a legszívesebben, és mi lenne időpazarlás |
| 3 | a jelenlegi tervet és az új ötleteket | visszaegyeztető bírálat |

**Amit a terv ismerete nélkül javasoltak (1–2. futás):**

| Javaslat | Ki javasolta | Viszonya a tervhez |
|---|---|---|
| Saját, futás előtti kiolvasási kalibráció | három javaslattevőből kettő első helyen (az egyik aszimmetrikus enyhítő mátrixként); az összesítő is ezt rangsorolta elsőnek | **ez a terv iránya** (4.2 A). A javasolt változat azonban az egyidejű mátrix ±3,0 mHa-es próbája volt — az, amelyet a 4.1 1–2. kifogása miatt már elvetettünk; az alulméretezettség veszélyét az összesítő maga is jelezte |
| A zajmodell rangsorolási képessége (qubitpárok, beállítások) | két javaslattevő (az egyiknél fő javaslat) | új ötlet; tartalék (4.2 I) |
| LiH (4 qubit) hardveren, ZNE és TREX együtt | egy javaslattevő, harmadik helyen | 4.2 D — későbbi fázis |
| ZNE ↔ TREX összehasonlítás hardveren | a bíráló szerepű futás | 4.2 C — tartalék |
| Közlés, benchmark-adatbázis, szakértői visszajelzés | egy javaslattevő; az összesítő és a bíráló szerint **ez legyen előbb** | 13. fejezet; a kezdés időpontja a szerző döntése (9.2, 14. fejezet) |
| A hardveren futó optimalizálás | egy javaslattevő, utolsó helyen; a többi kifejezetten ellenezte | elvetve (4.2 K) |

**Az összesítő ajánlása (1. futás):** új QPU-kísérlet előtt legyen erőelemzés a meglévő adatból, rögzített legkisebb
kimutatandó hatás és emberi szakértői átnézés; ha az erőelemzés szerint a hatás kimutatható, a saját kiolvasási
kalibráció a következő lépés. Az erőelemzést a 3. fejezet (E7, E8) és a 7. fejezet már tartalmazza, és éppen azt mutatta,
hogy a szórás nem ismert elég pontosan — ezért **felderítő** az 1. szakasz, és ezért van előre rögzített döntési pont.

**A visszaegyeztető kör (3. futás) megállapításai:**

| # | Megállapítás | Értékelés | Mi lett belőle |
|---|---|---|---|
| 1 | A blokk sok elemet zsúfol össze, és nincs megmutatva, melyik mennyi bizonytalanságot csökkent | **jogos** | lövés- és bizonytalansági költségvetés (5.2) |
| 2 | A döntési szabály számítása nincs elég pontosan megadva (a szórás képlete, mely blokkok számítanak, hiányos jobok, több geometria) | **részben jogos** (a geometria és a kizárás rögzítve volt; a képlet és a hiányzó blokk esete nem) | 7. fejezet, 7–8. pont |
| 3 | Az újdonságot szűkebben kell megfogalmazni | **jogos** | 4.4 |
| 4 | Többqubites kiolvasási felmérés: az áthallás miatt több zajt hoz, mint információt; a fő kérdéshez nem kell | elfogadva | nem kerül be (4.2 J) |
| 5 | A rangsor-irány mint fő irány elvetése | egyetértettek | tartalék (4.2 I) |
| 6 | A történeti kalibrációs adatok elemzése hasznos az elmászás időskálájához, de a célpár egyidejű mérését nem helyettesíti | elfogadva | 5.4 |
| 7 | Bayes-faktoros megállási szabály a mostani helyett | **nem vettük át** — a futás összesítője maga is szükségtelennek ítélte; a 7. fejezet szabálya előre rögzített | — |
| 8 | „Ne várj emberi visszajelzésre” (a 3. futás két részválasza) ↔ „előbb emberi átnézés” (az 1. futás összesítője, a 2. futás) | **egymásnak ellentmondó tanácsok** | a szerző döntése; javaslat: korlátos várakozás (9.2, 14. fejezet) |

**A válaszok minőségéről.** A 3. futás két részválasza félreolvasta a tervet: azt hitte, a saját kiolvasási mátrix csak
6–10 órával a mérés után készül, és erre építette a fő kifogását; a futás összesítője ezt maga helyesbítette. A javaslatok
QPU-becslései (például 130 s nyolc blokkra, vagy 3000 s) nem a mi költségadatunkból (E3) származnak, és részben a keretet
is meghaladják; nem használtuk fel őket. A 2. futás válasza több értelmetlen szót tartalmazott. Mindez megerősíti: ezek
**MI-kimenetek**, a tartalmukat egyenként kellett mérlegelni, és emberi szakértői véleményt nem pótolnak.

### 4.4 Szakirodalmi ellenőrzés: mi ismert, és mi marad a terv saját kérdése

A második iránykeresés ötleteihez 2026-11-28-án célzott, **nem szisztematikus** keresést végeztünk. Az MI a művek
kivonatát és nyilvános HTML-változatát olvasta (a második műnél csak a kivonatot és a keresőtalálat összefoglalóját);
**ember nem olvasta el őket** — a
[`10_literature_positioning.md`](../10_literature_positioning.md) fenntartásai itt is érvényesek.

| Mű | Mit állít (a kivonat és a HTML-változat szerint) | Következmény a tervre |
|---|---|---|
| Wilson, Singh, Mueller (2020): *Just-in-time Quantum Circuit Transpilation Reduces Noise*, [arXiv:2005.12820](https://arxiv.org/abs/2005.12820) | Régebbi IBM-eszközökön (Almaden, Paris) a közvetlenül a futás előtt mért kiolvasási és kétqubites kapuhibákból jobb qubit-leképezés adódott, mint a napi kalibrációból; a kalibráció utáni elmászást is leírja. Zajmodellt nem épít, a hardver viselkedését nem jósolja | Az, hogy **a friss saját mérés többet ér a napi kalibrációnál, nem új** — a terv ezt nem állíthatja saját eredményként |
| Nation, Treinish (2023): *Suppressing Quantum Circuit Errors Due to System Variability*, PRX Quantum 4, 010327, [arXiv:2209.15512](https://arxiv.org/abs/2209.15512) | Kalibrációs adatból számolt költségfüggvénnyel rangsorol qubit-elrendezéseket (mapomatic); jelzi, hogy a kalibrációs adat a valós teljesítményt nem fogja meg teljesen | A rangsor-irány (4.2 I) **ismert területre** esne |
| `[bautra2026]` (már a projekt irodalomjegyzékében): *Evaluating Calibration-Based Digital Twins for IBM Quantum Hardware Simulation*, [arXiv:2603.14607](https://arxiv.org/abs/2603.14607) | Kalibrációból épített „digitális ikreket” vet össze hardverrel (`ibm_brisbane`, `ibm_sherbrooke`), véletlen ötqubites áramkörök kimeneteloszlásán; a jobokat az elmászás csökkentésére kötegelve futtatja, de a kalibráció korát változóként nem elemzi, a kiolvasást külön nem vizsgálja | Más feladat és mérőszám; a kalibráció kora és a kiolvasás szerepe ott nem vizsgált kérdés |

**A terv kérdése szűkebben megfogalmazva.** Nem azt vizsgáljuk, hogy a saját mérés általában jobb-e a közöltnél, hanem
ezt: *egy Heron r2 eszköz egy rögzített qubitpárján, a H₂ VQE-energiahibáján, a job előtt rögzített előrejelzéssel*
(a) a hardveres energiahiba mekkora része kiolvasás, és mekkora kapu- és koherenciahiba, a modell megfelelő részéhez
képest; (b) meddig marad érvényes egy saját kiolvasási mátrix (másodpercek, órák, napok); (c) egy két nappal korábbi
saját mátrix jobb előrejelzést ad-e, mint a közölt kalibráció. Ez **benchmark- és validálási tanulmány**, nem új módszer.
Hogy ezek a kérdések valóban nyitottak-e, azt ez a keresés nem bizonyítja; a publikálás előtti szisztematikus keresés és
emberi megerősítés (`10_literature_positioning.md` 6.) továbbra is kötelező.

### 4.5 A harmadik átnézés (2026-12-01)

**Miért és hogyan.** A szerző kérésére a 0.3.0 változatot újra átnéztük: megfelel-e a kutatás folytatására, és hogyan
legyen az eredménynek további haszna és feldolgozhatósága. Az átnézést a tervet író MI (Claude) végezte, új
munkamenetben — **ez nem független ellenőrzés**. Ezért a megállapításokat számokra építettük: a Fázis 11 blokkfájljaiból
számoltunk (E12, E13), és a döntési szabályt szimuláltuk (E14, E15). A szerző ezután kérte, hogy a javaslatok alapján,
átgondolva dolgozzuk át a tervet. Az átdolgozás közben az átnézés egyik saját becslése is módosult: az első, durvább
szimuláció szerint a kiolvasási szintű végpont 8 blokkal annyit érne, mint az energiaszintű 16-tal; a Fázis 11-ből vett
paraméterekkel (E13) ez túl optimistának bizonyult, és kiderült, hogy a fő gond a döntési szabály (1. sor).

| # | Megállapítás | Alap | Mi lett belőle |
|---|---|---|---|
| 1 | **A 7. fejezet szabálya szinte biztosan „nem indítható”-t ad,** akkor is, ha a valódi hatás a tervezési hatás kétszerese: a 80%-os erő a 3,0 mHa-es hatásra *és* a szórás felső határa együtt jellemzően 25–55 blokkot kívánna, a plafon 20 | E13, E14 | **pontossági szabály:** a blokkszám a hatás ±3,0 mHa pontosságú becsléséhez kell (7. fejezet); a régi szabály alternatíva marad (14. fejezet, 6. kérdés) |
| 2 | **Az energiaszintű végpont a legzajosabb úton méri a kérdést:** a H₂-mérés lövészaja (~3 mHa) és a kapuzaj ingadozása mindkét abszolút eltérésbe belekerül, és nem esik ki | E4, E7, E14 | **elsődleges végpont a kiolvasás szintjén** (5.5); az energiaszintű kérdés rögzített sorrendben másodikként megmarad (8.1, H12b), mert az nem körkörös (R18) |
| 3 | **A megerősítő kérdés ellenfele gyenge:** a Fázis 11 szimmetrikus modellje (MK) nem használja a közölt adatban meglévő aszimmetriát | B5, B6 | a viszonyítási alap az **MKa**; az MK leíró, a folytonosság kedvéért (5.3, 8.1) |
| 4 | **Hiányzik a naiv viszonyítási alap;** a Fázis 11-ben az „előző blokk értéke” nagyjából olyan jó volt, mint a közölt modell | E12, B13 | naiv jóslatok a modell-létrában (5.3); blokkonként **változó ellenőrző áramkör**, ahol naiv jóslat nincs (5.2, F10) |
| 5 | Az előrejelzések commitolása csak a 2. szakaszban volt kötelező, pedig a kód úgyis elkészül | 8.2 | **már az 1. szakaszban is** (6. fejezet): a felderítő adat is valódi, időbélyeges előrejelzés lesz |
| 6 | **A feldolgozhatóság nincs megtervezve:** a Fázis 11 blokkfájljainak sincs leírt sémája (a [`04_data_schema.md`](../04_data_schema.md) csak az SQLite-táblát írja le), a futtatott áramkörök nincsenek mentve, a jegyzőkönyvek csak magyarul vannak | a repó | **adatcsomag** (5.6, K10–K11); az angol összefoglaló a 12.A elejére kerül (13. fejezet) |
| 7 | A pilot és a sorozat összekötése kétnapos ütemben szoros keretet és ünnepi blokkokat hozna | E11 | a pilot a 12.A után, decemberben; a sorozat 2027 januárjában, amikor a Fázis 11 használata már kifutott (9.2) |
| 8 | Az 1. szakasz blokkjai ne számítsanak bele a 2. szakasz próbájába | E15 | megerősítve, változatlan |

**Ami nem változott:** a kétszakaszos felépítés; az eszköz, a qubitpár, a geometriák és a lövésszám; a Wilcoxon-próba;
a 3,0 mHa mint a tervezés léptéke; a 20 blokkos plafon; minden hardveres szabály (blokkonkénti jóváhagyás, szárazfutás,
80%-os kapu).

---

## 5. A mérés felépítése

### 5.1 Mi marad a Fázis 11-ből, és mi változik

| Változatlan | Változik |
|---|---|
| eszköz: `ibm_kingston`; fix fizikai qubitpár: **[1, 2]** | a hardveres mérés a **Samplerrel** fut (bitstringek), az energiát magunk számoljuk |
| molekula és geometriák: H₂, R ∈ {0,735; 1,5; 2,0} Å; ugyanaz az ansatz és θ\* | egy blokk = **egyetlen job** (eddig kettő) |
| 8192 lövés mérőáramkörönként; ugyanaz a transzpilálás (3-as szint, rögzített seed) | saját kiolvasási kalibráció, tükör-áramkör és koherencia-próba a jobon belül |
| a blokk a statisztikai egység | a megerősítő kérdés előrejelzés, nem egyenértékűség; a blokkokban nincs TREX-job |
| 80%-os kvótaszabály, élő `usage()` kapu, `--dry-run`, blokkonkénti külön szerzői jóváhagyás, nincs automatikus futtatás, nincs QPU-optimalizáló | a közölt kalibráció frissülésére **nem várunk** (az életkort rögzítjük) |
| a közölt kalibrációból épített modell mint viszonyítási alap | két szakasz, közte döntési ponttal |

### 5.2 Egy blokk tartalma (egyetlen Sampler-job, a PUB-ok ebben a sorrendben)

| # | Tartalom | Áramkör | Lövés | Mire jó |
|---|---|---|---|---|
| 1 | **Kiolvasási kalibráció a mérés előtt:** a pár négy alapállapota (\|00⟩, \|01⟩, \|10⟩, \|11⟩), mindkét qubit egyszerre kiolvasva | 4 | 4 × 4096 | a pár teljes 4 × 4-es kiolvasási mátrixa; a Hartree–Fock-állapot Z-tagjai ingyen (az egyik alapállapot maga a HF-állapot) |
| 2 | **H₂-mérés:** geometriánként a θ\*-beli ansatz Z-bázisban (IZ, ZI, ZZ), majd X-bázisban (XX) | 6 | 6 × 8192 | a nyers energia és a Pauli-tagonkénti értékek |
| 2b | **Változó ellenőrző áramkör:** az ansatz egy blokkonként más, előre sorsolt paraméterrel (a sorsolás seedje a protokollban rögzül), Z- és X-bázisban; az energia a 0,735 Å-es Hamilton-operátorral | 2 | 2 × 4096 | a modell jóslata egy **korábban nem futtatott** áramkörre — itt a naiv jóslat (B13) nem használható, csak a modell (F10) |
| 3 | **Tükör-áramkör:** geometriánként az ansatz és az inverze egymás után (kétszer annyi kapu), Z-bázisban | 3 | 3 × 4096 | a kapu- és koherenciazaj közvetlen, a közölt adatoktól független mérése (E10) |
| 4 | **Koherencia-próba** *(az 1. szakaszban; a szerző döntése, 14. fejezet)*: Hahn-echo két késleltetéssel és egy T1-pont, mindkét qubiten egyszerre | 3 | 3 × 2048 | hihető-e a közölt T1/T2 a mérés idején (B8) |
| 5 | **Kiolvasási kalibráció a mérés után:** mint az 1. | 4 | 4 × 4096 | a jobon belüli elmászás |
| | **Összesen** | 22 | **108 544** | ~33 QPU-s (a 4. nélkül 102 400 lövés, ~31 s) |

- **Beállítások:** twirling (kapu és mérés) és dinamikus szétcsatolás kikapcsolva, enyhítés nincs (E2); explicit, a
  blokkfájlba mentve.
- **Sorrend:** a geometriák sorrendje blokkonként váltakozik (a pilot és a páratlan blokkok: növekvő R; a párosak:
  csökkenő); egy geometrián belül a Z-bázis az első; a változó ellenőrző áramkör a H₂-mérés után következik.
- **A mérőáramkörök:** a Fázis 11 ISA-áramkörére (ugyanaz a transzpilálás, [1, 2] pár) kerül rá a bázisváltás (az ISA
  kapukészletében) és a kiolvasás, így az ansatz kapusorozata a Fázis 11-ével azonos. A változó ellenőrző áramkörnél a
  12.A rögzíti, hogyan marad a kapusorozat szerkezete a θ\*-os áramkörével azonos (a paramétert a már transzpilált
  áramkörbe kötjük, nem transzpiláljuk újra). A kalibráló áramkörök közvetlenül az
  [1, 2] fizikai qubitekre épülnek. A tükör-áramkörben az ansatz és az inverze között határoló (`barrier`) áll, hogy a
  transzpiler ne egyszerűsítse ki a kettőt. A logikai qubit → fizikai qubit → klasszikus bit hozzárendelést a blokkfájl
  rögzíti.
- **Beépített önellenőrzés:** mind a nyolc kalibráló áramkörnél a leggyakoribb bitstringnek az előkészített állapotnak
  kell lennie. Ha nem az, az kódhiba vagy elcserélt hozzárendelés jele: a sorozat megáll, a hibát ki kell vizsgálni; a
  gép − modell eltérésre ez a szabály nem néz rá.
- **Mentés:** minden áramkör nyers bitstring-gyakorisága **és lövésenkénti eredménye** (a Sampler `BitArray`-je változatlanul;
  hogy a lövések sorrendje az időrend-e, a szolgáltató nem dokumentálja, ezért elemzést nem ígérünk rá), a végrehajtási
  időszakaszok (`execution_spans`), a job időbélyegei és QPU-ideje, a közölt kalibráció pillanatképe a job előtt és után
  (`refresh=True`, az irányonkénti `prob_meas0_prep1` / `prob_meas1_prep0` értékekkel) és az életkora, a futtatott
  áramkörök kivonata (SHA-256) és a job előtt commitolt előrejelzés-fájl commit-azonosítója. A formátumot az 5.6 írja le.
- **A kiolvasási mátrix összevonása:** a mérés előtti és utáni gyakoriságok egyszerű összege, **feltétel nélkül**.

**Lövés- és bizonytalansági költségvetés** — mit vesz az egyes elemekre fordított lövés (a 4.3 visszaegyeztető körének
kérésére; előzetes számok, a K6 újraszámolja):

| Elem | A blokk lövéseiből | Mit ad | Ha a felére csökkentenénk |
|---|---|---|---|
| Kiolvasási kalibráció (előtte + utána, együtt állapotonként 8192) | 30% | a saját mátrixos modell kalibrációs zaja ~1,6 / 0,7 / 0,7 mHa (E6) — a H₂-mérés lövészaja alatt marad | ~2,1 / 1,1 / 0,9 mHa; ~5 s megtakarítás blokkonként, de a jobon belüli elmászás (előtte ↔ utána) mérése is zajosabb |
| H₂-mérés | 45% | a nyers energia lövészaja 2,99 / 2,42 / 1,67 mHa (E4), a Fázis 11-ével azonos | sérülne a Fázis 11-gyel való összevethetőség |
| Változó ellenőrző áramkör | 8% | egy blokkban nagyságrendileg ~4 mHa lövészaj (a 8192 lövéses H₂-mérés ~3 mHa-jének ~√2-szerese; a pontos érték a sorsolt paramétertől függ), tíz blokk átlagában ~1,3 mHa | a tíz blokk átlaga ~1,8 mHa-re romlana; ~1,2 s megtakarítás blokkonként |
| Tükör-áramkör | 11% | a visszatérési hiány standard hibája ~0,17 százalékpont; a kétszeres kapuzaj ≥ 4 standard hibányi jel (E10) | ~0,24 százalékpont; a kétszeres kapuzaj még ~3 standard hibányi |
| Koherencia-próba | 6% | egy B8-szerű hibás közölt T2 (22 µs a 120–300 µs helyett) egy 20 µs-os echo-ponton ~0,70-es visszatérést jelentene a ~0,92–0,97 helyett, ~0,01-es standard hiba mellett *(analitikus becslés tiszta exponenciális lecsengéssel; a késleltetések a 12.A-ban rögzülnek)* | még bőven elég — **a legkönnyebben csökkenthető elem** |

A H₂-mérés a lövések közel felét kapja. Az elsődleges végpont (5.5) zaját a közölt kiolvasási adat blokkonkénti
ingadozása (E13) és a kalibrációs zaj uralja, az energiaszintűét emellett a H₂-lövészaj és a kapuzaj ingadozása — nem a
kiegészítő elemek. A tükör-áramkör és a koherencia-próba teljes elhagyása blokkonként ~6 s-ot (17%) takarítana meg — az
1. szakaszban ez egy-két további blokkra lenne elég —, cserébe elveszne a hibaforrások szétválasztása, amiért a felderítő
szakasz készül. A 2. szakasz blokkjának tartalmát az 1. szakasz adata alapján véglegesítjük (8.3).

### 5.3 A modellek

A rövidítésekben **K** = közölt, **S** = saját. Mindegyik ugyanazzal a hardveres számmal áll szemben, blokkonként.

| Modell | Kiolvasás | Kapu- és koherenciarész | Jellege |
|---|---|---|---|
| **MK** | közölt, szimmetrikus (átlagos `readout_error`) — a Fázis 11 modellje | közölt | leíró, a Fázis 11-gyel való folytonosság kedvéért; a job előtt kiszámítható |
| **MKa** | közölt, aszimmetrikus (0→1 és 1→0 külön), a két qubit mátrixának szorzata | közölt | **a megerősítő kérdés viszonyítási alapja** (8.1): a közölt adat legjobb felhasználása; a job előtt kiszámítható |
| **MSf** | saját, qubitenkénti mátrixok szorzata, **ugyanabból** a jobból | közölt | leíró, utólagos |
| **MS** | saját, a pár 4 × 4-es mátrixa, **ugyanabból** a jobból | közölt | leíró, utólagos (a 4.1/1 miatt nem bizonyíték) |
| **MS-előző** | saját 4 × 4-es mátrix az **előző blokkból** (~2 nappal korábbi) | közölt | **előrejelzés**: a job előtt kiszámítható — a 2. szakasz vizsgált modellje |
| **MS-fix** | mint az MS | közölt, de rögzített (az 1. szakasz előtti napé) | leíró érzékenységi változat (B8, B9) |
| **N-előző** | — | — | **naiv:** a gép előző blokkbeli nyers hibája ugyanarra az áramkörre (perzisztencia); a job előtt ismert; leíró |
| **N-átlag** | — | — | **naiv:** a gép eddigi blokkjainak átlagos nyers hibája; a job előtt ismert; leíró |

- Az MK → MKa és az MSf → MS lépés egyetlen dolgot változtat (aszimmetria, ill. korreláció). Az MKa → MSf lépés hármat
  egyszerre (időpont, körülmény, módszer); ebből az **időpontot** az MS ↔ MS-előző összevetés választja le.
- **A naiv jóslatok** (E12) csak a már futtatott áramkörökre léteznek; a változó ellenőrző áramkörre (5.2, 2b) nincs naiv
  jóslat, ott csak a modellek versenyeznek (F10). Az első blokkban (J1) az N-előző a pilotból jön, az N-átlag a J2-től
  értelmes.
- **Számítás:** a modellek **egzakt** (mintavétel nélküli) számítások: a kapuzajt tartalmazó, kiolvasási hiba nélküli
  zajmodellből (`NoiseModel.from_backend(…, readout_error=False)`, sűrűségmátrix-szimuláció) kapott kimeneti
  valószínűségekre alkalmazzuk a kiolvasási mátrixot, és ebből számoljuk az energiát; a bázisváltó kapuk a modellben is
  zajosak. Az MK egzakt változatát a 12.A-ban összevetjük a Fázis 11 mintavételes útvonalával (AC-12.1). A **hardveres
  energia** a mért gyakoriságokból ugyanazzal a képlettel adódik (II, IZ, ZI, ZZ, XX). A saját mátrix inverzével a mérés
  **enyhíthető** is; ez választja szét a gép hibáját kiolvasási és kapu- + koherenciarészre.
- **Melyik közölt kalibráció számít:** a leíró (utólagos) modelleknél az, amely a job futásának kezdetekor (`running`)
  érvényes volt, a történeti lekérdezésből (a Fázis 11-ben ez mind a kilenc blokknál 0,00 mHa eltéréssel adta vissza a
  modellt, TR-F11 21.1). Az **előrejelzéseknél** (8. fejezet) értelemszerűen a beküldés előtti pillanatkép.

### 5.4 Előtanulmány a történeti kalibrációs adatokból (QPU-idő nélkül)

Az IBM a korábbi kalibrációkat is visszaadja (`backend.properties(datetime=…)`, csak olvasás — a Fázis 11 életkor-elemzése
már így készült: `scripts/heron_calibration_age.py`). Ebből **0 QPU-s** költséggel, a 12.A lépésben elkészíthető az
`ibm_kingston` közölt kiolvasási, T1- és T2-adatainak idősora (például az elmúlt 60–90 napra, minden qubitre):

| Kérdés | Mire használjuk |
|---|---|
| Mennyit változik a **közölt** kiolvasási hiba (irányonként) egyik kalibrációról a másikra, és 2, 4, 8 nap alatt? | előzetes nagyságrend az F3-hoz és az E9-hez: néhány tized százalékpont, vagy több? |
| Milyen gyakran marad el a frissítés (mint 2026-11-12 és 11-22 között), és a gép mely részét érinti? | mire számítsunk a közölt kalibráció életkoránál (9.2) |
| Mennyire tipikus az [1, 2] pár a gép többi párjához képest (kiolvasási hiba, aszimmetria, ingadozás)? | az „egy qubitpár” korlát (R14) pontosabb megfogalmazása; a 4.2 G és I irány megalapozása |
| Milyen gyakoriak a B8-szerű, irreális közölt T1/T2 értékek? | az MS-fix változat és a koherencia-próba indokoltsága |

**Mire nem jó.** A közölt adat a gyártó eljárásának eredménye, nem a gép viselkedése a mi mérésünk alatt — éppen ez a
Fázis 11 tanulsága (B3, B4). Az előtanulmány ezért a saját mérést **nem helyettesíti**, a 7. fejezet szabályába nem számít
bele, és megerősítő állítás nem épül rá; leíró eredményként kerül a `TR-F12`-be. Hálózati hozzáférést és az IBM-fiókot
igényli, ezért a szerző jóváhagyásával fut. Hogy a szolgáltató milyen régre ad vissza adatot, azt a futtatás deríti ki.

### 5.5 Az elsődleges végpont: a kiolvasási szintű előrejelzési hiba

Az MKa és az MS-előző **csak a kiolvasási mátrixban** különbözik, a kapu- és koherenciarészük ugyanaz. Az összevetésük ezért
a kiolvasás szintjén is elvégezhető, a H₂-mérés lövészaja és a kapuzaj ingadozása nélkül:

- p_g: a kapu- és koherenciarész egzakt kimeneti eloszlása (a kiolvasás előtt) a g geometria mérőáramköreire, a job
  futásakor érvényes közölt kapuadatokból (5.3); E_g(M): az energia, ha erre az M kiolvasási mátrixot alkalmazzuk.
- **M_ma:** a jobon belüli saját kalibráció (előtte + utána, összevonva) — ez a viszonyítási pont. **M_Ka:** a beküldés
  előtti közölt, aszimmetrikus mátrix. **M_előző:** az előző blokk saját mátrixa.
- e_K = E_g(M_Ka) − E_g(M_ma); e_S = E_g(M_előző) − E_g(M_ma).
- **d_RO = \|e_K\| − \|e_S\|** (mHa) a 0,735 Å-nél; pozitív, ha a két nappal korábbi saját mátrix áll közelebb a maihoz.

A d_RO zaját a két saját mátrix kalibrációs zaja (~1,6 mHa, E6) és a közölt adat blokkonkénti ingadozása (E13) adja; a
H₂-mérés lövészaja nem kerül bele. A két jóslat (M_Ka és M_előző) a job előtt ismert, és az előrejelzés-fájlba kerül (8.2).

- **Érzékenységi változat (leíró):** ugyanez p_g helyett az ideális (zajmentes) eloszlással. Ha a két változat lényegesen
  eltér, a kapumodell befolyásolja a végpontot — ezt közöljük.
- **Korlát — körkörösség (R18):** a mai mátrixot ugyanazokkal a kalibráló áramkörökkel mérjük, mint az előzőt, ezért a
  saját mátrix az időtől függetlenül is előnyben van (ugyanaz az eljárás, ugyanaz a körülmény). A d_RO tehát azt méri,
  hogy a két nap elmászás felemészti-e ezt az előnyt — a gyakorlati kérdés (meddig használható egy saját kiolvasási
  kalibráció) éppen ez. Azt viszont nem mutatja meg, hogy a gép tényleges H₂-energiáját is jobban jósolja-e, és azt sem,
  ha a kiolvasás nem írható le klasszikus mátrixszal (R4). Ezt a második, energiaszintű kérdés vizsgálja (H12b, 8.1),
  amely a gép mért energiájához mér, tehát nem körkörös.

### 5.6 Adatcsomag és feldolgozhatóság

Az adat akkor hasznos tovább, ha a projekt kódja és a magyar jegyzőkönyvek nélkül is érthető és újraelemezhető. A Fázis 11
adatánál ez nem teljesül: a blokkfájlok sémája nincs leírva, a futtatott áramkörök nincsenek mentve, a jegyzőkönyvek csak
magyarul vannak. A Fázis 12 adatkönyvtára (`docs/figures/data/f12/`) ezért a következőket kapja:

| Elem | Tartalom | Mire jó |
|---|---|---|
| **Séma** | JSON Schema a blokkfájlokhoz (`schema/block.schema.json`) és angol mezőleírás mértékegységekkel (`SCHEMA.md`); `schema_version` minden fájlban | gépi ellenőrzés; aki a kódot nem ismeri, az is tudja, mi a mező |
| **Lövésenkénti adat** | áramkörönként a Sampler `BitArray`-je tömörítve (`jN_shots.npz`); a gyakoriságok a blokkfájlban is | bármilyen későbbi elemzés (például korreláció, jobon belüli időbeli változás, ha a sorrend időrend) |
| **Áramkörök** | a futtatott ISA-áramkörök egyszer, a protokoll mellett (QPY és OpenQASM 3), SHA-256 kivonattal; a blokkfájl a kivonatot rögzíti | más szoftverrel is újraszimulálható; igazolható, hogy minden blokk ugyanazt futtatta |
| **Előrejelzés-fájlok** | blokkonként a job előtt commitolt jóslatok (8.2) | az előrejelzés időbélyege a git-történetből ellenőrizhető |
| **Lapos CSV** | `f12_counts.csv` (blokk, áramkör, szerep, geometria, bázis, bitstring, darab), `f12_energies.csv` (blokk, geometria, modell vagy mérés, érték mHa-ben), `f12_calibration.csv` (saját és közölt kiolvasási, T1-, T2- és kapuadatok, időbélyeggel) | táblázatkezelővel, R-rel, bármivel elemezhető; a teszt az energiákat a CSV-ből is visszaszámolja |
| **A Fázis 11 adata** | a `b0.json` és a `c*.json` sémája utólag leírva (angolul), és ugyanilyen CSV-export — a Fázis 11 fájljai nem módosulnak | a kiadott `v1.1.0` adat is feldolgozható lesz |
| **Közzététel** | angol `README` az adatkönyvtárban; a `v1.2.0` kiadással **külön Zenodo-adatrekord** (saját DOI), a szoftverrekordra hivatkozva; az adat licence a szerző döntése (14. fejezet) | az adat önállóan idézhető és megtalálható |

---

## 6. 1. szakasz — felderítő mérés (pilot + 10 blokk)

**Döntési szabály nincs, megerősítő állítás nem születik.** A szakasz célja, hogy a 2. szakasz megtervezhető legyen, és
hogy elvégezze a Fázis 11 után esedékes reziduum-elemzést. A fishing-veszély ellen a közlendő eredmények **előre
felsorolva** (mind a `TR-F12`-be kerül, akármit mutat):

| # | Előre megnevezett leíró eredmény | Mit tudunk meg belőle |
|---|---|---|
| F1 | **Hibaköltségvetés a hardveren**, geometriánként és Pauli-tagonként: nyers hiba = kiolvasási rész (nyers − saját mátrixszal enyhített) + kapu- és koherenciarész (enyhített − ideális); mindkettő a modell megfelelő részével összevetve | hol tér el a gép a modelltől: a kiolvasásban, a kapuzajban, vagy máshol (B3, B11); és mennyire viszi közel a pontos értékhez a hardvert önmagában a saját mátrixos kiolvasási enyhítés (a ±3,0 mHa-hez és az 1,6 mHa-hez mérve) |
| F2 | A **saját és a közölt** kiolvasási hiba összevetése, irányonként, a közölt adat életkorának függvényében | mennyire tér el a „műszerlap” attól, amit a gép a mi mérésünk alatt csinál — a felvetés közvetlen ellenőrzése |
| F3 | A kiolvasási mátrix **elmászása**: jobon belül (előtte ↔ utána), órák alatt (kalibráló mini-jobok, 9.1), 2, 4, 6 … nap alatt; mHa-ra átszámítva (E9) | meddig érvényes egy saját kiolvasási kalibráció |
| F4 | A **modell-létra** reziduumai (MK, MKa, MSf, MS, MS-előző, MS-fix) és a **naiv jóslatoké** (N-előző, N-átlag): átlag, négyzetes középhiba, blokkonkénti értékek; az energiaszintű páros különbségek \|gép − MKa\| − \|gép − MS-előző\| és \|gép − MK\| − \|gép − MS-előző\| | megveri-e a modell a naiv jóslatot (B13); a H12b végpontjának szórása |
| F5 | **Tükör-áramkör:** a mért visszatérési hiány (saját mátrixszal korrigálva) a modell jóslata mellett; a **koherencia-próba** a közölt T1/T2 mellett | hihető-e a modell kapu- és koherenciarésze a mérés idején (B8) |
| F6 | **Szórás-felbontás:** lövészaj (a gyakoriságokból számítva) ↔ kalibrációs zaj ↔ blokkok közti valódi eltérés | mi korlátozza a pontosságot: a lövésszám vagy a gép |
| F7 | A reziduumok **időbeli lefutása** (sorozatábra, elsőrendű autokorreláció) | függetlenek-e a blokkok (a Fázis 11 nem vizsgálta, TR-F11 18.12) |
| F8 | **Híd-mérés** (csak a pilotban): Sampler nyers ↔ Estimator nyers; saját mátrixos enyhítés ↔ TREX | összevethetők-e a Fázis 11 és a Fázis 12 számai |
| F9 | **Az elsődleges végpont becslése:** a d_RO (5.5) blokkonként, átlaga és mediánja 95%-os intervallummal (J2…J10); mellette az ideális eloszlású érzékenységi változat | a 2. szakasz blokkszáma (7. fejezet); **próbát nem végzünk** |
| F10 | **Le nem futtatott áramkör:** a változó ellenőrző áramkör (5.2, 2b) energiahibája a gépen, az MK, MKa és MS-előző jóslata mellett | mire jó a modell ott, ahol naiv jóslat nincs — a zajmodell tényleges felhasználási helyzete |

- **A pilot külön áll** (P0, a 12.A után, decemberben); a sorozat (J1…J10) 2027 januárjában indul (9.2). A J1 „előző”
  mátrixa ezért a hetekkel korábbi pilotmátrix: a J1 előrejelzése **hosszú késleltetésű** adatpont az F3-hoz, a 7. fejezet
  szabályába nem számít. A kétnapos d_RO értékek a J2…J10 blokkokból jönnek (9 érték).
- **Az előrejelzések már itt is rögzítettek:** minden blokk előtt a 8.2 szerint fájlba írva és commitolva (MK, MKa,
  MS-előző, N-előző, N-átlag; a változó áramkörre az MK, az MKa és az MS-előző). Így az 1. szakasz akkor is valódi,
  időbélyeges előrejelzési adatot ad, ha a 2. szakasz nem indul.
- A blokkok 2 naponként követik egymást, így a tíz blokk több IBM-kalibrációs ciklust fog át.
- **Nincs kizárás:** minden blokk, amelynek a jobja lefutott és az adata mentve van, szerepel az eredményekben. Blokk csak
  akkor ismételhető, ha **nincs adata** (megszakadt, lemondott vagy hibás job; a naplóját megőrizzük, mint a C6-nál).
- Az 1. szakasz adata a 2. szakasz megerősítő próbájába **nem számít bele** (E15: beszámítva az elsőfajú hiba 5% helyett
  5,5–11% lenne).

---

## 7. Döntési pont — előre rögzített szabály

Az 1. szakasz után a `TR-F12` első része elkészül, és az alábbi, **most rögzített** szabály dönt arról, indítható-e
megerősítő szakasz, és hány blokkal.

1. **A végpont:** a 0,735 Å-nél blokkonként a d_RO (5.5; mHa); pozitív, ha a két nappal korábbi saját mátrix áll
   közelebb a maihoz. A J2…J10 blokkokból 9 érték lesz; a J1 (a pilothoz mért, hosszú késleltetésű) értéke nem számít.
2. **A szórás:** a d_RO értékek szórásának **80%-os egyoldali felső konfidenciahatára** (s_U), nem a pontbecslés
   (9 értéknél a becsült szórás ~1,32-szerese).
3. **A megkívánt pontosság:** a 2. szakaszban a d_RO átlagára adott 95%-os intervallum fél szélessége, s_U-val számolva,
   legfeljebb **Δ = 3,0 mHa** legyen — ennél pontatlanabb becslés a Fázis 11 ±3,0 mHa-es küszöbe mellett a modell
   megítélésén nem tudna változtatni. *(Választás, nem mért érték; a szerző döntése, 14. fejezet.)*
4. **A blokkszám:** N a legkisebb n, amelyre t(0,975; n − 1) · s_U / √n ≤ 3,0 mHa (a Student-eloszlás kvantilisével), **legalább 10**:

   | s_U (mHa) | ≤ 4,0 | 4,5 | 5,0 | 5,5 | 6,0 | 6,4 | > 6,4 |
   |---|---|---|---|---|---|---|---|
   | Blokkszám | 10 | 12 | 14 | 16 | 18 | 20 | nem indul |

5. **A plafon: 20 blokk.** Ha 20 blokk sem elég, **megerősítő szakasz nem indul**: az 1. szakasz eredménye leíróként
   közölve, a folytatásról (például a 4.2 C vagy G iránya) a szerző új döntést hoz.
6. **Mi nem számít a döntésbe:** az, hogy az 1. szakaszban a d_RO vagy az energiaszintű d átlaga mekkora vagy milyen
   előjelű. A megerősítő szakasz akkor is indítható, ha az előjel kedvezőtlen (akkor a próba ezt fogja kimutatni), és akkor
   sem „spórolható meg”, ha kedvező.
7. **A számítás pontosan:** s a d_RO értékek korrigált tapasztalati szórása (n − 1-gyel osztva); s_U = s · √((n − 1) / χ²),
   ahol χ² az n − 1 szabadsági fokú khi-négyzet-eloszlás 20%-os kvantilise (n = 9-nél a szorzó 1,32). Minden blokk számít,
   amelynek adata van (6. fejezet); kiugró érték miatt blokk nem hagyható ki. A másik két geometria, az energiaszintű d és
   a Pauli-tagonkénti értékek a döntésbe nem számítanak bele.
8. **Ha 9-nél kevesebb d_RO érték van** (például az eszköz leállása miatt): legalább 6 értékkel a szabály ugyanígy
   alkalmazandó (a szorzó ekkor nagyobb: n = 6-nál 1,46); 6-nál kevesebbel megerősítő szakasz nem indul.

**Miért pontossági és nem erőszabály (változás a 0.3.0-hoz képest).** A 0.3.0 szabálya 80%-os erőt kívánt *éppen a
3,0 mHa-es* hatásra, a szórás felső határával. A közölt kiolvasási adat blokkonként ~4 mHa-t ingadozik (E13), ezért ez
jellemzően 25–55 blokkot kívánt volna, és a szabály a szimulációban akkor is jellemzően „nem indítható”-t adott, ha a valódi hatás
ennek kétszerese volt (E14). Az új szabály azt kérdezi, amire mindig van értelmes válasz: **elég pontosan becsüljük-e meg
a hatást**. Ára: éppen a 3,0 mHa-es hatásra a próba ereje (ha indul) csak ~55–80%, a szórástól függően; 4,5 mHa-es hatásra
~85–99%, 6 mHa-esre ~97–100% (szimuláció, 3–5 mHa-es szórással; a várható hatás 4–6 mHa, E13). Hogy a Wilcoxon-próba mit dönt, az a hatás nagyságától függ; a hatás becslése és intervalluma (8.1) mindenképp
közölve lesz. A régi szabály alternatívaként a 14. fejezetben marad.

**Őszintén a kilátásokról.** A szimuláció (E14; durva, a Fázis 11-ből vett paraméterekkel) szerint az új szabállyal a
2. szakasz az esetek ~54–98%-ában indítható, jellemzően 12–15 blokkal; a H12a az esetek ~24–73%-ában igazolódik — a
legkevésbé akkor, ha a kiolvasás két nap alatt ~0,5 százalékpontot mászik el, de akkor éppen ez a válasz. Az
energiaszintű H12b esélye kisebb (~11–50%). Ha a szabály mégis „nem indítható”-t ad, az sem kudarc: a felderítő szakasz
akkor is megadja a hibaköltségvetést (F1–F10), amely megmondja, merre érdemes továbbmenni.

---

## 8. 2. szakasz — megerősítő előrejelzési próba (keret)

A 2. szakasz **új, külön befagyasztott protokollt** kap (`protocol-f12b-frozen`) az 1. szakasz után; itt a kerete rögzül,
hogy az 1. szakasz eredménye ne alakíthassa a kérdést.

### 8.1 A megerősítő kérdések (rögzített sorrendben)

| | |
|---|---|
| **H12a (elsődleges)** | A **két nappal korábbi saját kiolvasási mátrix** (MS-előző) jellemzően közelebb áll-e a mai saját mátrixhoz — a H₂-energiára gyakorolt hatásában mérve —, mint a közölt, aszimmetrikus kiolvasási adat (MKa)? **Végpont:** d_RO (5.5), a 0,735 Å-nél |
| **H12b (másodlagos)** | A job előtt rögzített MS-előző előrejelzés jellemzően pontosabb-e a **nyers hardveres energiahibára**, mint az ugyancsak a job előtt rögzített MKa? **Végpont:** d_E = \|gép − MKa\| − \|gép − MS-előző\| (mHa), a 0,735 Å-nél. **Csak akkor értékeljük megerősítő módon, ha a H12a igaz** (rögzített sorrendű tesztelés: így a két kérdés együtt is legfeljebb 5% eséllyel ad téves állítást) |
| **Döntési szabály** (mindkettőre) | **Igaz**, ha a Wilcoxon-féle előjeles rangpróba (egzakt, kétoldali, α = 0,05) szignifikáns **és** a végpont mediánja pozitív. **Fordítva igaz** (a közölt adat a jobb), ha szignifikáns és a medián negatív. **Egyébként eldöntetlen.** |
| **Blokkszám** | a 7. fejezet szabálya szerint, 10–20; a befagyasztáskor rögzül, köztes eredmény alapján nem változik |
| **Értelmezési sáv** | a hatás nagysága (a végpont átlaga, 95%-os intervallummal) a próba mellett közölve; 1,6 mHa (a kémiai pontosság) alatti átlagos javulás „kimutatható, de gyakorlatilag kicsi” |

- **Miért a 0,735 Å:** az egyensúlyi geometria, a Fázis 11 legnagyobb eltérésének helye, és itt a legérzékenyebb az
  energia a kiolvasásra. A másik két geometria ugyanígy kiszámítva, **leíróként** szerepel.
- **Miért két kérdés, ebben a sorrendben:** a H12a tiszta, de részben körkörös (5.5); a H12b a gép mért energiájához mér,
  de zajosabb (E14). Ha a H12a nem igaz (eldöntetlen vagy fordítva), a H12b-t csak leíróan közöljük.
- **Miért az MKa a viszonyítási alap:** a közölt adat legjobb felhasználásával szemben kell nyerni, nem a Fázis 11
  szimmetrikus modelljével. Az MK ↔ MS-előző összevetés (a 0.3.0 H12-je) leíróan, a folytonosság kedvéért szerepel.
- **A naiv jóslatok** (N-előző, N-átlag) a H12b mellett leíróan: megveri-e az MS-előző a „legutóbbi érték” tippet.
- **Miért rangpróba:** a különbségek eloszlása ferde (egy C1-szerű blokk uralja az átlagot, E8). Ára: a *tipikus*
  blokkról szól, egy ritka nagy tévedést nem büntet — ezért az átlag és a blokkonkénti legnagyobb eltérés is a jelentés része.
- **A ±3,0 mHa-es egyenértékűség nem megerősítő kérdés** (4.1/2), de leíróan közöljük: a 90%-os intervallumot, a reziduum
  négyzetes középértékét és a ±3,0 mHa-en belüli blokkok arányát, mindegyik modellre.

### 8.2 Az előrejelzés rögzítése (minden blokk előtt)

1. A szárazfutás (0 QPU-s) kiszámítja az előrejelzéseket: az MK-t és az MKa-t a friss közölt kalibrációból
   (`refresh=True`), az MS-előzőt az előző blokk mentett saját mátrixából és ugyanabból a közölt kapu- és
   koherenciaadatból, a naiv jóslatokat (N-előző, N-átlag) a korábbi blokkfájlokból; a változó ellenőrző áramkörre az MK,
   az MKa és az MS-előző jóslatát. A fájlba a d_RO két jóslata (M_Ka és M_előző) is bekerül. **Ez az 1. szakaszban is így
   megy** (6. fejezet), nemcsak a 2.-ban.
2. Az előrejelzés fájlba kerül, és **commitolva van a beküldés előtt**; a futtató a commit azonosítóját a blokkfájlba írja,
   és megtagadja a beküldést, ha az előrejelzés-fájl nincs commitolva vagy módosult.
3. A szerző jóváhagyása után indul a job. Ha a job órákig sorban áll, az előrejelzés nem frissül (ez a valóság része;
   a várakozási idő rögzítve).

### 8.3 Amit az 1. szakasz után, a befagyasztáskor kell véglegesíteni

- **Adatminőségi kapu** (előre kimondott, a gép − modell eltéréstől független bukási feltétel): például a mérés előtti és
  utáni kiolvasási mátrix megengedett legnagyobb eltérése, vagy a tükör-áramkör megengedett legnagyobb visszatérési
  hiánya. A határokat az 1. szakasz eloszlásaiból kell megadni; a kapun elbukó blokk „technikailag érvénytelen”, és
  **pótolható**. Ha az 1. szakasz szerint ilyen kapura nincs szükség, nem lesz — akkor minden blokk számít.
- A blokk tartalma (a koherencia-próba marad-e), a pontos lövésszámok és a költség.
- Az „előző blokk” megengedett legnagyobb kora (ha egy blokk csúszik).

### 8.4 A döntés következménye (előre kimondva)

| Eredmény | Jelentés | Következő lépés |
|---|---|---|
| **H12a és H12b igaz** | ezen az eszközön, qubitpáron és időszakban egy két nappal korábbi saját kiolvasási mérés jellemzően jobb alapot ad a modellnek, mint a közölt kalibráció — a kiolvasás szintjén és a gép energiájának jóslásában is | a kapu- és koherenciarész vizsgálata (F5, F10 alapján), majd — külön protokollal — nagyobb áramkör (4.2 D) |
| **Csak a H12a igaz** | a régi saját mátrix jobban leírja a mai kiolvasást, de ez a gép energiahibájának jóslásán nem mutatható ki: a kapu- és koherenciarész, vagy a nem klasszikus kiolvasás (R4) a szűk keresztmetszet | az F1, F5 és F10 alapján a modell kapu- és koherenciarésze |
| **A H12a eldöntetlen** | a különbség ekkora mintán nem mutatható ki | közölve; a hatás becslése és intervalluma megmondja, mekkora minta kellene |
| **A H12a fordítva igaz** | a kiolvasás két nap alatt annyit mászik, hogy a régi saját mérés rosszabb a közöltnél | **negatív eredmény, közlendő**; az F3 időskálája megmondja, milyen friss kalibráció kellene (például aznapi) |

A küszöb, a végpont és a blokkszám a mérés ismeretében nem módosítható; bármely további blokk csak kiegészítő (mint a C9).

---

## 9. Hardveres terv és kvóta

### 9.1 Költség (becslés az E3-ból; a pilot méri újra)

| Egység | Tartalom | Költség (becslés) |
|---|---|---|
| **Pilot (P0)** | egy teljes blokk (5.2) **+ híd-mérés:** a Fázis 11 két jobja (Estimator nyers 15 s + TREX 24 s) ugyanarra a három geometriára | 33 + 39 = **72 s** |
| **Felderítő blokk (J1…J10)** | egy blokk (5.2) | 108 544 × 0,305 ms = **33 s** |
| **Kalibráló mini-job** *(3 alkalommal; a szerző döntése)* | csak a négy kalibráló áramkör, egy blokk után 6–10 órával | 16 384 lövés = **5 s** |
| **Megerősítő blokk (2. szakasz)** | a blokk a koherencia-próba nélkül *(véglegesítés: 8.3)* | 102 400 lövés ≈ **31 s** |

- A **híd-mérés** csak leíró, elfogadási küszöb nélkül; egyetlen blokkból durva ellenőrzés (a különbség standard hibája
  ~4 mHa a 0,735 Å-nél). Sorrend: a Sampler-job, utána az Estimator nyers, végül a TREX. Ha valamelyik Estimator-job a
  Sampler-job vége után több mint 10 perccel indul, „nem egyidejű” jelöléssel közöljük, és **nem ismételjük meg**.
- A kapu a becslés 1,25-szörösével számol (mint a Fázis 11-ben). Ha a pilot a lövésenkénti költséget > 20%-kal eltérőnek
  méri, a táblázatot a J1 előtt újraszámoljuk; ha így nem fér a 80%-os szabály alá, a blokkok távolságát növeljük.

### 9.2 Ütemezés

| Lépés | Mikor (javaslat) | QPU |
|---|---|---|
| 12.A: kód, tesztek, `TP-F12`, adatséma, angol összefoglaló (13. fejezet); az előtanulmány (5.4) | 2026 december | 0 s |
| `protocol-f12a-frozen`, majd **P0** (pilot + híd-mérés) | a 12.A elkészülte után, decemberben; a pontos nap a szerző döntése | ~72 s |
| a pilot kiértékelése; csak technikai eltérések (11. fejezet) | a pilot után | 0 s |
| **J1 … J10**, 2 naponként; kalibráló mini-job a J2, a J4 és a J6 után | 2027 január elejétől; a 2026-12-24 és 2027-01-01 közötti ünnepi időszakban nem indul blokk | 10 × ~33 s + 3 × 5 s |

- **A keret.** 2026-12-24-re a Fázis 11 használata teljesen kifut a gördülő keretből. A pilot (~72 s) a januári sorozat
  közepére szintén kifut (28 nappal a futása után). A legrosszabb esetben, ha a pilot, a tíz blokk és a mini-jobok egyetlen
  28 napos ablakba esnének: 72 + 330 + 15 = **417 s (70%)**; a blokkonkénti kapu a J10 előtt legfeljebb
  384 + 1,25 × 33 ≈ 425 s-mal számol — a 480 s alatt. **A tényleges kapu mindig az élő `service.usage()`**, nem ez a számítás.
- **Ára a különválasztásnak:** a J1 előrejelzése hetes késleltetésű (6. fejezet) — ez az F3-nak hasznos adatpont, a
  7. fejezet szabályából pedig kimarad. Cserébe a pilot tanulságai (technikai eltérések) a sorozat előtt beépíthetők, a
  szerzőnek nem kell az ünnepek alatt kétnaponta jóváhagyni, és van idő emberi visszajelzést kérni (13. fejezet).
- **A 2. szakasz** (ha indul): N (10–20) blokk × ~31 s, 2 naponként; állandósult állapotban 14 blokk × 31 s = 434 s
  (72%) a gördülő 28 napban, a kapu a 14. blokk előtt 403 + 1,25 × 31 ≈ 442 s-mal számol. A kezdetén az 1. szakasz
  maradéka még a keretben lehet, ezért az indulás időpontját az élő kapu határozza meg.
- **A közölt kalibrációra nem várunk** (a Fázis 11-ben a C7 négy napot várt, mert a pár adatait tíz napig nem mérték
  újra): az életkort rögzítjük. Ára: az MK és az MKa régebbi közölt adatból is épülhet; ezért az eredményeket a legfeljebb 48 órás
  közölt kalibrációjú blokkokra külön is közöljük (a Fázis 11 2026-11-19-i életkor-definíciójával).
- A Fázis 11 többi szabálya változatlan: minden blokk előtt friss `--dry-run` és a szerző külön jóváhagyása; nincs
  automatikus futtatás (ADR-0008); megszakadt blokkot nem „fejezünk be”, hanem újra futtatjuk; kimaradt blokkot aznap
  nem pótolunk, az ütem tolódik; ha az `ibm_kingston` megszűnik, másik eszközre nem váltunk; a QPU-optimalizálót nem
  használjuk.

---

## 10. Szükséges kódváltozások (kvóta nélkül, 12.A)

A Fázis 11 kódja, adatai és befagyasztott protokollja **nem módosul**; a Fázis 12 külön modulokat, protokollt és
adatkönyvtárat (`docs/figures/data/f12/`) kap.

| # | Változás | Megjegyzés |
|---|---|---|
| K1 | `vqebd.heron_jit` — a protokoll (ujjlenyomat a meglévő `protocol_fingerprint`-tel); a kalibráló, a tükör-, a koherencia- és a változó ellenőrző áramkörök (a sorsolás seedje a protokollban); a kiolvasási mátrix becslése a gyakoriságokból | tiszta függvények, hardver nélkül tesztelhetők |
| K2 | Energia a bitstring-gyakoriságokból (Z- és X-bázisú tagcsoportok, a fizikai qubitekre leképezve), Pauli-tagonkénti értékek, a saját mátrixszal enyhített energia; a kiolvasási szintű végpont (d_RO, 5.5) és az ideális eloszlású érzékenységi változata | **konvenció-teszt:** a teljes Sampler-út egy olyan Aer-szimulátoron, amelynek a két qubitje eltérő és aszimmetrikus kiolvasási hibát kap az Aer saját `ReadoutError`-jával — a qubitek felcserélése vagy a mátrix megfordítása (0→1 ↔ 1→0) néhány mHa-t tolna a modellen, és egy közös konvenciójú zárt hurok nem venné észre |
| K3 | Az egzakt modellszámítás és a modellek (5.3), a naiv jóslatokkal (N-előző, N-átlag) | teszt: az egzakt MK mintavételi hibán belül egyezik a Fázis 11 mintavételes MK-jával |
| K4 | `scripts/run_heron_jit_blocks.py` — blokkfuttató a `run_heron_blocks.py` mintájára: egyetlen Sampler-job, `--dry-run`, kvótakapu, `FROZEN`-ellenőrzés, felülírás-tilalom, azonnali és atomi mentés (a lövésenkénti `BitArray` is), a végleges QPU-idő megvárása; a pilot híd-mérése; a kalibráló mini-job; az önellenőrzés (5.2); **mindkét szakaszban** az előrejelzés-fájl megírása a szárazfutásban, és a beküldés megtagadása, ha nincs commitolva vagy módosult (8.2) | a Fázis 11-ben megtanult védelmek (TR-F11 14.3, 22.) öröklődnek |
| K5 | `vqebd.heron_jit_analysis` + `scripts/analyze_heron_jit.py` — az F1–F10 táblázatai; a 7. fejezet pontossági szabálya; a 2. szakasz rögzített sorrendű próbája (H12a → H12b) | **a mérések előtt megírva, szintetikus adaton tesztelve**; a meglévő `tost_equivalence` a leíró intervallumokhoz újrahasználva |
| K6 | `scripts/heron_jit_power.py` — a 3. és a 7. fejezet számításai (E1–E15, köztük a döntési szabály szimulációja) reprodukálható, tesztelt formában | az 1. szakasz előtt újrafuttatva; az eltéréseket a terv javítja |
| K7 | Zárt hurkú teszt „virtuális eszközzel” (ismert kiolvasási mátrix, elmászás, korreláció, ismert kapuzaj a tükör-áramkörhöz) | az E5, E9, E10 tesztelt változata |
| K8 | `TP-F12`; README / CHANGELOG / mesterterv; a szakirodalmi pozicionálás kiegészítése (a 4.4 művei a `gen_references.py`-on át; a kiolvasási kalibráció időbeli stabilitása, tükör-áramkörök, zajmodell-validálás) | a jóváhagyás után; az irodalmi rész továbbra sem szisztematikus áttekintés |
| K9 | A történeti kalibrációs idősor lekérdezése és leíró elemzése (5.4): a lekérdezés a meglévő `heron_calibration_age` mintájára, az elemzés tiszta függvényekben | csak olvasás, 0 QPU-s; hamis (fake) backenddel tesztelve, mint a `test_heron_calibration_age.py`; a valódi lekérdezés a szerző jóváhagyásával |
| K10 | Az adatcsomag (5.6): JSON Schema és angol `SCHEMA.md`; a futtatott ISA-áramkörök mentése (QPY, OpenQASM 3, SHA-256); `scripts/export_f12_tidy.py` a lapos CSV-khez; angol adat-`README` | teszt: minden blokkfájl megfelel a sémának; az energiák a CSV-ből is visszaszámolhatók; a kivonatok egyeznek |
| K11 | A Fázis 11 adatának utólagos leírása: a `b0.json` / `c*.json` sémája (angolul) és CSV-exportja | 0 QPU-s; a Fázis 11 fájljai bájtra változatlanok (AC-12.9) |

---

## 11. Lépések és elfogadási kritériumok

| Lépés | Tartalom | Kvóta | Jóváhagyás |
|---|---|---|---|
| **12.0** | Ennek a tervnek a jóváhagyása (14. fejezet) | 0 s | **szerző** |
| **12.A** | K1–K11, tesztek, `TP-F12`; az angol összefoglaló (13. fejezet); szárazfutás (0 QPU-s) | 0 s | a terv jóváhagyása után |
| **12.A-előtanulmány** | a történeti kalibrációs idősor lekérdezése és leíró elemzése (5.4) | 0 s | **szerző** (hálózat, IBM-fiók) |
| **12.A-fagyasztás** | git-címke `protocol-f12a-frozen`, `docs/figures/data/f12/FROZEN`: a blokk tartalma, az F1–F10 lista, a 7. fejezet szabálya és a 8.1 kérdései | 0 s | **szerző** |
| **12.B0** | a pilot (P0, híd-méréssel), decemberben; kiértékelés, csak technikai eltérések | ~72 s | **szerző** |
| **12.B** | 1. szakasz: J1 … J10 (és a mini-jobok), 2027 januárjában | ~345 s | **szerző, blokkonként** |
| **12.C** | `TR-F12` I. rész (F1–F10); a 7. fejezet szabályának alkalmazása | 0 s | szerző |
| **12.D** | *csak ha a szabály engedi:* `protocol-f12b-frozen`; 2. szakasz, 10–20 blokk | ≤ 20 × ~31 s | **szerző, blokkonként** |
| **12.E** | a végleges `TR-F12`; README / CHANGELOG; `v1.2.0`; az adatrekord (5.6) | 0 s | szerző |

A pilot **után** a protokoll csak **technikai okból** módosítható — dokumentált eltérésként, új ujjlenyomattal, a J1 előtt:
(1) a job belső sorrendje nem az, amit feltételeztünk; (2) a lövésenkénti költség > 20%-kal eltér; (3) kódhiba (például az
önellenőrzés elbukik, vagy a mentés hiányos); (4) a szolgáltató egy beállítást vagy áramkört (például a késleltetést) nem
fogad el. A pilot gép − modell eltérése nem ok a módosításra.

| AC | Kritérium |
|---|---|
| AC-12.1 | A bitstringekből számolt energia a szimulátoron ugyanabból a gyakoriságból megegyezik az Estimator-út értékével; az egzakt MK mintavételi hibán belül egyezik a Fázis 11 MK-jával |
| AC-12.2 | Zárt hurkú teszt: ismert kiolvasási mátrix mellett az MS reziduuma statisztikailag nulla; egy elrontott „közölt” mátrix torzítását az elemzés kimutatja. A konvenció-teszt zöld: a felcserélt qubitekkel vagy megfordított mátrixszal számoló változat **elbukik** |
| AC-12.3 | Az elemző szkript szintetikus adaton: ismert javulást kimutat, javulás nélkül nem jelez; a 7. fejezet táblázatát visszaadja |
| AC-12.4 | Egyetlen blokk sem lépi át a 80%-os használatot; a kapu tesztelt (`--dry-run`, kimerült kvóta, hiányzó engedély, hiányzó `FROZEN`, létező kimenet) |
| AC-12.5 | A `protocol-f12a-frozen` címke megelőzi az első hardveres blokkot; a 2. szakaszban a `protocol-f12b-frozen` az első megerősítő blokkot; **mindkét szakaszban** minden előrejelzés commitja megelőzi a saját jobját (a commit-időbélyeg és a job `created` időbélyege igazolja) |
| AC-12.6 | Minden blokkhoz mentve: a nyers bitstring-gyakoriságok és a lövésenkénti adat, a két saját kalibráció, a közölt kalibráció pillanatképe és életkora, a végrehajtási időszakaszok, az áramkörök kivonata, az előrejelzés commitja |
| AC-12.7 | Az F1–F10 mind közölve; a 7. fejezet szabálya betű szerint alkalmazva; a 2. szakasz (ha volt) az előre kimondott, rögzített sorrendű szabály szerint kiértékelve; a felderítő és a megerősítő adat külön jelölve |
| AC-12.8 | A `TR-F12` minden korlátot kimond (12. fejezet) |
| AC-12.9 | A Fázis 11 befagyasztott elemei változatlanok: a `PROTOCOL` ujjlenyomata, a `FROZEN` és az `analysis.json` elsődleges része bájtra azonos |
| AC-12.10 | Az adatcsomag (5.6) teljes: minden blokkfájl megfelel a sémának; a lapos CSV-ből a projekt kódja nélkül visszaszámolt energiák egyeznek a blokkfájlokéval; az áramkörök kivonata minden blokkban egyezik a mentett áramkörökével; a Fázis 11 adata is le van írva és exportálva |

---

## 12. Kockázatok és korlátok

| # | Kockázat / korlát | Kezelés |
|---|---|---|
| R1 | A job belső sorrendje vagy időzítése nem az, amit feltételezünk | a pilot az `execution_spans` alapján ellenőrzi. Ha az időszakaszok nem bontják fel a PUB-okat, a sorrend nem ellenőrizhető: korlátként közöljük (az összevont mátrix a sorrendtől nem függ; az egész job ~30 másodperc) |
| R2 | A Sampler lövésenkénti költsége eltér az Estimatorétól | a pilot újraméri; 20% fölött újraszámolás; a kapu az élő használatot nézi |
| R3 | **A megerősítő szakasz nem lesz indítható** (a pontossági szabállyal a szimuláció szerint ~2–46% eséllyel, E14) | előre kimondva; az 1. szakasz önmagában is teljes, közölhető eredmény (F1–F10), a job előtt rögzített előrejelzésekkel |
| R4 | A kiolvasás nem írható le klasszikus tévesztési mátrixszal (állapotfüggő hatások) | a kísérlet ezt teszteli; a maradékot a Pauli-tagonkénti bontás (F1) mutatja. A saját mátrixos enyhítés maradék kiolvasási hibát hagyhat a „kapu- és koherenciarészben” — az F1 értelmezésénél kimondva |
| R5 | A kalibráló áramkörök előkészítési hibája (az X kapu hibája ~0,02%) beleszámít a „kiolvasási” mátrixba | elhanyagolható az ~1%-os kiolvasási hibához képest; kimondva |
| R6 | A tükör-áramkör a koherens hibák egy részét kioltja, a koherencia-próba néhány pontból áll | mindkettő **diagnosztika**, nem végpont és nem modellbemenet |
| R7 | A koherencia-próba késleltető utasítását a szolgáltató nem fogadja el, vagy az időzítése nem az elvárt | a szárazfutás és a pilot kideríti; ha nem megy, a 4. tétel kimarad (technikai eltérés), a többi változatlan |
| R8 | A kapu- és koherenciarész közölt adat marad; egy hibás közölt érték (B8) a modellt elviheti | MS-fix változat; a koherencia-próba jelzi; az életkor rögzítve |
| R9 | Az 1. szakaszban sok összevetés készül — a véletlenből is adódhat „érdekes” minta | döntési szabály nincs; a közlendő eredmények előre felsorolva (F1–F10); szignifikanciát nem állítunk; megerősítő állítás csak a 2. szakaszból |
| R10 | A blokkok nem függetlenek (lassú sodródás); a „2 nappal korábbi” mátrix kora csúszás esetén változik | 2 napos távolság; F7; a megengedett legnagyobb kor a 2. szakasz protokolljában (8.3) |
| R11 | Szelekciós rugalmasság a két szakasz között (a kérdés hozzáigazítása az 1. szakasz eredményéhez) | a 2. szakasz kérdése, végpontja, próbája, tervezési hatása és plafonja **most** rögzül (7–8. fejezet); a 8.3 három technikai eleme véglegesíthető csak |
| R12 | Az eszköz megszűnik, hosszan áll, vagy a szolgáltató felülete változik (a rögzített qiskit-ibm-runtime 0.41.1 mellett) | minden blokk előtt szárazfutás; eszközt nem váltunk; környezetváltás csak dokumentált eltérésként |
| R13 | A terv, a kód és az elemzés MI-munka; a bírálat is MI-től származik; **nem lektorált**; külső előregisztráció nincs | `AI_DISCLOSURE.md`; a szerző dönt; emberi visszajelzés kérése javasolt (13. fejezet) |
| R14 | Egy eszköz, egy qubitpár, 2 qubit, H₂, egy időszak; két qubiten a modell nem takarít meg QPU-időt | a közlés nem állíthat általános érvényt; az érték diagnosztikai és módszertani |
| R15 | A 3. és a 7. fejezet számai előzetesek; a szimulációk zajparaméterei feltevések | K6: tesztelt szkript, az 1. szakasz előtt újraszámolva |
| R16 | Az újdonság szűkebb, mint elsőre látszott: a futás előtti saját mérés haszna a qubit-leképezésnél ismert (4.4); a keresés nem szisztematikus, a műveket ember nem olvasta | szűkebb megfogalmazás (4.4); a közlés nem állít új módszert; szisztematikus keresés és emberi megerősítés a publikálás előtt |
| R17 | A blokk széles (ötféle mérés); egy kiegészítő elem hibája az egész jobot érintheti | az elemek haszna számszerűsítve (5.2); a szárazfutás és a pilot ellenőrzi; a koherencia-próba technikai okból elhagyható (R7) |
| R18 | Az elsődleges végpont (d_RO) részben körkörös: a mai mátrixot ugyanazzal az eljárással mérjük, mint az előzőt, ezért a saját mátrix időtől függetlenül is előnyben van; nem klasszikus kiolvasásnál (R4) a végpont nem lát | kimondva (5.5); a H12b a gép mért energiájához mér; a H12a eredménye csak a kiolvasási kalibráció érvényességi idejéről szól |
| R19 | A 0.4.0 változásait a tervet író MI javasolta és ellenőrizte (nem független); a szimuláció paraméterei durvák (E13 felső becslés) | a számok forrása megnevezve, a K6 tesztelt változatba veszi és újraszámolja; emberi visszajelzés kérése (13. fejezet) |
| R20 | A változó ellenőrző áramkör kapusorozata eltérhet a θ\*-osétól, ha a paraméterkötés után a szolgáltató újraoptimalizál | a 12.A rögzíti a kötés módját; a szárazfutás és a pilot összeveti a futtatott és a mentett áramkör kivonatát; ha nem egyezik, technikai eltérés |

---

## 13. Párhuzamos sáv QPU-idő nélkül (javaslat)

A megvitatás egyik megállapítása: a projekt legszűkösebb erőforrása nem a QPU-idő, hanem a **külső, emberi visszajelzés**
(a Fázis 11 R6 javaslata — emberi statisztikus bevonása — nem teljesült, és ezt a tervet is csak MI-k bírálták). A 12.A
alatt, a mérésekkel párhuzamosan javasolt:

1. a Fázis 11 negatív eredményének rövid (1–2 oldalas), angol nyelvű összefoglalója a már kiadott `v1.1.0` anyagból —
   **a 12.A elején**, mert a jegyzőkönyvek csak magyarul vannak, és enélkül emberi visszajelzés nem kérhető; mellé a
   Fázis 11 adatának angol leírása (K11);
2. ezzel és a jelen terv 7–8. fejezetével **egy-két hozzáértő ember megkeresése** (kísérleti kvantumszámítás, ill.
   statisztika), lehetőleg az 1. szakasz befagyasztása előtt;
3. a visszajelzés rögzítése és a terv ennek megfelelő javítása.

Ez a mesterterv 10. fázisához (közösségi visszacsatolás) kapcsolódik; hogy megtörténik-e és hogyan, a szerző döntése.

**A második iránykeresés (4.3) ezt megerősítette, de nem egyértelműen.** A tervet nem ismerő két futás egymástól
függetlenül azt tanácsolta, hogy az írás és a szakértői visszajelzés **előzze meg** az új mérést; a visszaegyeztető kör két
részválasza ellenben azt, hogy ne várjunk. A javaslat a kettő között van: a 12.A kódolása (néhány hét) alatt úgyis telik
az idő, a keret is ekkor szabadul fel (9.2) — ez alatt érdemes megkeresni valakit. Ha a 12.A végéig nem érkezik
visszajelzés, a mérés emiatt ne álljon tovább: a felderítő szakasz nem tesz megerősítő állítást, a 2. szakasz befagyasztása
előtt pedig újra lesz alkalom a visszajelzés beépítésére.

---

## 14. A szerző döntésére váró kérdések

> **Eldöntve (2026-12-01):** a szerző minden kérdésben a „Javaslat” oszlopot fogadta el (a 8. kérdésben: emberi
> visszajelzés kérése igen; külső regiszterről külön döntés nem született).

| # | Kérdés | Javaslat | Alternatíva |
|---|---|---|---|
| 1 | Az irány: kétszakaszos terv (felderítő hibaköltségvetés → döntési pont → előrejelzési próba), 4.2 A | **igen** | a 0.1.0 változat (20 megerősítő blokk egyből), a hibaenyhítés-összehasonlítás (C), a rangsor-vizsgálat (I), vagy a mérés szüneteltetése |
| 2 | Az 1. szakasz mérete | **külön pilot, majd 10 blokk** (J1…J10, ~19 nap, ~345 s; 9 kétnapos érték a döntéshez, 6. és 7. fejezet) | 8 blokk (7 kétnapos érték; a szórás becslése bizonytalanabb) |
| 3 | A blokk kiegészítései: tükör-áramkör, koherencia-próba és változó ellenőrző áramkör (5.2) | **mind a három** (~33 s/blokk; a koherencia-próba csak ha a szárazfutás elfogadja) | a változó áramkör nélkül (~31 s), vagy csak a tükör-áramkör (~29 s) |
| 4 | Kalibráló mini-jobok három napon (a kiolvasás órás időskálájához, +15 s, három külön jóváhagyás) | **igen** | nem (akkor az F3 csak a másodperces és a napos időskálát méri) |
| 5 | Híd-mérés a pilotban (Estimator nyers + TREX, +39 s) | **igen** | nem (a pilot 33 s) |
| 6 | A megerősítő szakasz kerete (változott, 4.5): **H12a** (kiolvasási szintű végpont, 5.5) → **H12b** (energiaszintű) rögzített sorrendben; viszonyítási alap az **MKa**; **pontossági szabály** (a 95%-os intervallum fél szélessége ≤ 3,0 mHa; 10–20 blokk) | **igen** | a 0.3.0 kerete (energiaszintű végpont, MK, 80%-os erő 3,0 mHa-re) — a szimuláció szerint ~6–31% eséllyel indítható (E14); vagy más Δ |
| 7 | Eszköz, qubitpár, geometriák, lövésszám, kvótaszabály, blokkonkénti jóváhagyás változatlanul a Fázis 11-ből; a közölt kalibrációra várakozás nélkül | **igen** | — |
| 8 | Párhuzamos sáv: angol összefoglaló és emberi visszajelzés kérése (13. fejezet); külső regiszter (OSF) | a szerző dönt (az emberi visszajelzés javasolt) | — |
| 9 | A kezdés időpontja | **a pilot a 12.A elkészülte után, decemberben; a J1…J10 sorozat 2027 január elejétől**, az ünnepek után (9.2); a visszajelzésre a sorozat kezdetén túl nem várunk (13. fejezet) | a sorozat is decemberben (a keret szorosabb, az ünnepekre is esnek blokkok), vagy várakozás az emberi visszajelzésig, határidő nélkül |
| 10 | QPU-idő nélküli előtanulmány a történeti kalibrációs adatokból (5.4) | **igen** | nem (akkor az elmászás nagyságrendjéről a pilotig nincs előzetes kép) |
| 11 | Többqubites kiolvasási felmérés a blokkokban (4.2 J) | **nem** az 1. szakaszban | igen (~+1,3 s blokkonként; a kiolvasási részre enyhítené az „egy qubitpár” korlátot, de más mérési körülmény) |
| 12 | Adatcsomag (5.6): séma, lapos CSV, áramkörök, lövésenkénti adat, a Fázis 11 adatának utólagos leírása; a `v1.2.0`-val **külön Zenodo-adatrekord** | **igen**; az adat licence **CC BY 4.0** (az adatnál ez a megszokott; a kód MIT marad) | csak a repóban, a szoftverrekord részeként; az adat is MIT licenccel |

**A 0.4.0 változásai (4.5) a 6. kérdésben összpontosulnak;** a 2., 3., 9. és 12. kérdés is érinti őket.

**A jóváhagyás a tervre vonatkozna, nem egyetlen hardveres blokk beküldésére sem:** minden blokk előtt külön `--dry-run` és
a szerző külön igenje kell, ahogy a Fázis 11-ben.

---

## 15. A dokumentum változásai

| Verzió | Dátum | Változás |
|---|---|---|
| 0.1.0 | 2026-11-27 | Első tervezet: saját kiolvasási mátrix ugyanabban a jobban; két megerősítő kérdés; 1 pilot + 20 blokk. Egy független MI-ellenőrző újraszámolta a számait (öt kisebb pontatlanság, hét tervezési gyengeség — javítva). |
| 0.2.0 | 2026-11-27 | A szerző kérésére az AiaszAI-vel megvitatva (két kör) és átdolgozva: kétszakaszos felépítés; a megerősítő kérdés időbeli előrejelzés lett; tükör-áramkör, koherencia-próba, kalibráló mini-jobok; előre rögzített döntési szabály a blokkszámra; párhuzamos, QPU nélküli sáv. A megfontolt és elvetett irányok: 4.2. |
| 0.3.0 | 2026-11-28 | A szerző kérésére második iránykeresés az AiaszAI-vel, ezúttal a terv ismerete nélkül, majd visszaegyeztető kör (4.3) és célzott irodalmi ellenőrzés (4.4). A fő irány nem változott. Új: az újdonság szűkebb megfogalmazása; QPU-idő nélküli előtanulmány a történeti kalibrációs adatokból (5.4, K9); lövés- és bizonytalansági költségvetés (5.2); a döntési szabály pontos számítása és a hiányzó blokk esete (7. fejezet, 7–8. pont); a kezdés időpontja mint külön döntés (9.2); új megfontolt irányok (4.2 I–K); R16–R17; a 14. fejezet 9–11. kérdése. |
| 0.4.0 | 2026-12-01 | A szerző kérésére az MI (Claude, a terv írója, új munkamenetben — nem független) újra átnézte a tervet; a döntési szabályt a Fázis 11 adataiból vett paraméterekkel szimulálta (E12–E15), majd a szerző kérésére a javaslatok alapján átdolgoztuk (4.5). Fő változások: pontossági döntési szabály (7.); elsődleges végpont a kiolvasás szintjén (5.5), az energiaszintű kérdés rögzített sorrendben második (8.1, H12a → H12b); viszonyítási alap az MKa; naiv jóslatok (B13, 5.3) és változó ellenőrző áramkör (5.2, F10); előrejelzés-commit már az 1. szakaszban; adatcsomag (5.6, K10–K11, AC-12.10); külön pilot decemberben, 10 blokkos sorozat 2027 januárjában (9.2); R18–R20; a 14. fejezet 2., 3., 6., 9. kérdése módosult, a 12. új. |
| 1.0.0 | 2026-12-01 | A szerző jóváhagyta a 0.4.0 tervet: a 14. fejezet minden javaslatát elfogadta. Tartalmi változás nincs; a státusz és a 14. fejezet döntési sora frissült. |

*Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc*
