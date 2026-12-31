# PISTORM4000 REV.2 · R34

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R34 wiąże wszystkie **233 footprinty** z właściwymi symbolami schematu. Po ponownym otwarciu PCB KiCad odnalazł **233/233** footprinty według pełnej ścieżki symbolu. ERC i DRC zgłaszają po **0 błędów i 0 ostrzeżeń**. Na całej płytce jest **0 otwartych połączeń** i **0 rozbieżności względem schematu**. [PCB](Hardware/Pistorm4000.kicad_pcb) · [Schemat](Hardware/Pistorm4000.kicad_sch) · [Projekt KiCad](Hardware/Pistorm4000.kicad_pro)

## Powiązania PCB ze schematem

| Stan w R33 | Liczba | Zmiana w R34 |
| --- | ---: | --- |
| Identyfikator wskazywał inny lub dawny symbol | 75 | Przypisano pełną ścieżkę aktualnego symbolu |
| Brak powiązania | 8 | Dodano ścieżki przy C301–C307 i U20 |
| Właściwy symbol, nadmiarowy prefiks arkusza | 142 | Usunięto prefiks i zachowano identyfikator symbolu |
| Zgodna pełna ścieżka | 8 | Zachowano powiązanie |

Wskazane w R33 83 przypadki obejmowały 75 błędnych i 8 brakujących identyfikatorów. Osobna próba wyszukania footprintów bezpośrednio po pełnej ścieżce z eksportu KiCada ujawniła także 142 wpisy z nadmiarowym prefiksem. W R33 wyszukiwanie odnalazło 8 footprintów, w R34 wszystkie 233. Dla każdej pary sprawdzono oznaczenie, wartość, nazwę footprintu w bibliotece i przypisania numerowanych padów do sieci. Na kopii kontrolnej test wykrył celową zamianę powiązań C1 i C2, mimo że oba kondensatory mają tę samą wartość i ten sam footprint. CSV zawiera identyfikator fizycznego footprintu, obie ścieżki i wynik próby wyszukiwania przed korektą i po niej. [Tabela wszystkich 233 elementów](Kontrola/Powiazania_symboli_R34.csv) · [Skrypt weryfikacyjny](Verification/tools/check_symbol_links.py)

## Wyniki KiCad 10.0.8

| Kontrola | Wynik R34 |
| --- | ---: |
| Footprinty odnalezione po pełnej ścieżce symbolu | 233/233 |
| Błędy / ostrzeżenia ERC | 0 / 0 |
| Błędy / ostrzeżenia DRC po wypełnieniu stref | 0 / 0 |
| Otwarte połączenia / rozbieżności PCB–schemat | 0 / 0 |
| Ostrzeżenia podczas eksportu XML | 0 |

Porównanie R33 z R34 potwierdziło te same 423 sieci i 1336 przypisań pinów. Treść PCB poza powiązaniami symboli i numerem rewizji jest identyczna. Pliki pozycyjne 220 elementów SMT są zgodne bajt w bajt. W pakiecie zachowano widoki 3D z R33, które pokazują tę samą geometrię. [ERC](Kontrola/ERC_KiCad.json) · [DRC](Kontrola/DRC_KiCad.json) · [Netlista XML](Kontrola/Pistorm4000_R34.xml) · [Widok z góry](3D/PISTORM4000_REV2_R33_3D_gora.png) · [Widok od spodu](3D/PISTORM4000_REV2_R33_3D_dol.png)

Powtórzono kontrolę 17 pinów NC, ciągłości 462 padów zasilania i masy, 32 linii DA i 16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. Symulacje RTL objęły magistralę, przerwania i reset. Pierwszy rozruch prototypu w A4000D Rev.B pozostaje do sprawdzenia na sprzęcie. [Pełne wyniki](Kontrola/Wyniki_R34.json) · [Testy PCB](Kontrola/Testy_PCB_R34.txt)

## Powtórzenie kontroli

Polecenia dla katalogu R34 wymagają KiCad 10 z modułem Python `pcbnew`. Aby odtworzyć pełną tabelę zmian, dodaj do pierwszego polecenia `--baseline ../R33/Hardware/Pistorm4000.kicad_pcb --csv /tmp/pistorm4000-links.csv`.

```sh
python3 Verification/tools/check_symbol_links.py
python3 Verification/tools/check_reference_designators.py --output /tmp/pistorm4000-r34.xml
kicad-cli sch erc --severity-all --exit-code-violations --format json -o /tmp/pistorm4000-r34-erc.json Hardware/Pistorm4000.kicad_sch
kicad-cli pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations --format json -o /tmp/pistorm4000-r34-drc.json Hardware/Pistorm4000.kicad_pcb
python3 przygotuj.py sprawdz
```

## English

R34 repairs 75 obsolete symbol identifiers and adds eight missing links. Another 142 footprints already contained the right symbol identifier but had an extra sheet prefix. KiCad now finds all 233 footprints by their full schematic instance paths. Copper geometry, pad assignments and placement match R33. Repeat ERC and DRC report zero errors, warnings, board opens or schematic parity issues. The card remains a prototype pending hardware bring-up. [Per-footprint comparison](Kontrola/Powiazania_symboli_R34.csv) · [ERC](Kontrola/ERC_KiCad.json) · [DRC](Kontrola/DRC_KiCad.json) · [Terms and licences](LICENSES.md)

## Programowanie

Obie pionowe listwy THT mają raster 2,54 mm i odpowiadają SV1/SV2 z BFG9000 Rev.1.1. Patrząc od góry, pin 1 wyróżnia kwadratowy pad. Sygnały oznaczono na F.SilkS.

| Pin | Sygnał | JTAG1 · U20 XC95144XL | JTAG2 · U1 Trion T8Q144C4 |
| --- | --- | --- | --- |
| 1 | VTref 3,3 V | pad 57 | pad 23 |
| 2 | TDI | pad 45 | pad 27 |
| 3 | GND | pad 62 | pad 37 |
| 4 | TMS | pad 47 | pad 25 |
| 5 | TDO | pad 83 | pad 24 |
| 6 | TCK | pad 48 | pad 26 |

Pin 1 służy programatorowi jako odniesienie napięcia. Zasilanie karty przychodzi przez KEL. Na wszystkich 12 pinach sprawdzono ciągłość przez segmenty i przelotki w zapisanym pliku PCB. Sprawdzono cztery odgałęzienia FPGA do RN9. Dostęp do obu listew sprawdzono względem obrysu 65 × 56 mm Raspberry Pi. Przymiarka wtyku i próba elektryczna należą do uruchomienia prototypu. Przy programowaniu FPGA przez JTAG rozruch SPI z Pi powinien pozostawać nieaktywny. [Dokumentacja konfiguracji Trion, AN 006](https://www.efinixinc.com/docs/an006-configuring-trion-fpgas-v6.6.pdf)

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R34 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
