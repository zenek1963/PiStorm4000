# PISTORM4000 REV.2 · R33

**Własne materiały sprzętowe RetroZen są przeznaczone do użytku prywatnego i niekomercyjnego. RetroZen hardware design materials are for private, non-commercial use only.** [Warunki, autorzy i licencje](LICENSES.md)

R33 porządkuje oznaczenia dwóch złączy i dwóch diod. KiCad 10.0.8 eksportuje netlistę XML bez ostrzeżeń. ERC schematu i DRC płytki zgłaszają po **0 błędów i 0 ostrzeżeń**. Na całej płytce jest **0 otwartych połączeń** i **0 rozbieżności względem schematu**. [Schemat](Hardware/Pistorm4000.kicad_sch) · [PCB](Hardware/Pistorm4000.kicad_pcb) · [Netlista XML](Kontrola/Pistorm4000_R33.xml)

| R32 | R33 | Funkcja |
| --- | --- | --- |
| EXT | **J1** | Złącze diagnostyczne 3,3 V, 2 × 5 pinów |
| JGPIO | **J2** | Złącze GPIO Raspberry Pi, 2 × 20 pinów |
| LED_FPGA | **D2** | Dioda sygnalizacyjna FPGA |
| LED_PI | **D3** | Dioda sygnalizacyjna Raspberry Pi |

Nowe oznaczenia są zgodne w schemacie, PCB, eksporcie XML i zestawieniu pozycji montażowych SMT. KiCad zmienił automatyczne nazwy czterech pojedynczych sieci NC przy J1.6–8 i J2.1 zgodnie z nowymi oznaczeniami złączy. Weryfikacja objęła 233 elementy, 423 sieci i 1336 przypisań pinów. Zachowano nazwy sygnałów i geometrię płytki. Footprinty J1, J2, D2 i D3 powiązano z bieżącymi identyfikatorami ich symboli w schemacie. Lista montażowa obejmuje 220 pozycji SMT na górze. [Test zgodności oznaczeń](Verification/tools/check_reference_designators.py) · [Pozycje SMT](Kontrola/Pozycje_SMT_robocze.csv)

W 83 pozostałych footprintach identyfikator symbolu jest pusty albo różni się od identyfikatora w bieżącym schemacie. Pochodzi to z wcześniejszych rewizji. Przy zbiorczej aktualizacji PCB ze schematu te powiązania wymagają osobnego sprawdzenia.

## Widoki 3D

Widoki z edytora KiCad przedstawiają tę samą płytkę R33 z zamontowanymi elementami. Na górze widać oba złącza JTAG oraz złącza J1 i J2. Spód pokazuje złącze KEL. Widoki pokazują samą kartę, z odsłoniętymi układami pod Raspberry Pi. Użyto projektowych modeli GPIO, KEL i dławika oraz modeli STEP z biblioteki KiCad 10.0.0. [Biblioteka modeli KiCad](https://gitlab.com/kicad/libraries/kicad-packages3D/-/tree/10.0.0)

![Górna strona płytki R33](3D/PISTORM4000_REV2_R33_3D_gora.png)

![Dolna strona płytki R33 ze złączem KEL](3D/PISTORM4000_REV2_R33_3D_dol.png)

## Testy

Powtórne wypełnienie stref i kontrola zgodności ze schematem dały ten sam czysty wynik DRC. Sprawdzono 17 celowo niepodłączonych pinów, 462 pady zasilania i masy, 32 linie DA oraz 16 linii danych Pi. Test mapowania CN651 przeszedł 96/96 prób. Powtórzono symulacje RTL magistrali, przerwań i resetu. Pierwszy rozruch prototypu w A4000D Rev.B pozostaje do sprawdzenia na sprzęcie. [ERC](Kontrola/ERC_KiCad.json) · [DRC](Kontrola/DRC_KiCad.json) · [Wyniki](Kontrola/Wyniki_R33.json)

Aby powtórzyć kontrole w katalogu R33, użyj KiCad 10 z modułem Python `pcbnew`. Aby porównać obie listy pinów, dodaj do pierwszego polecenia `--baseline ../R32/Hardware/Pistorm4000.kicad_sch`. W udostępnionym XML pole `design/source` zawiera względną ścieżkę do schematu.

```sh
python3 Verification/tools/check_reference_designators.py --output /tmp/pistorm4000-r33.xml
kicad-cli sch erc --severity-all --exit-code-violations --format json -o /tmp/pistorm4000-r33-erc.json Hardware/Pistorm4000.kicad_sch
kicad-cli pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations --format json -o /tmp/pistorm4000-r33-drc.json Hardware/Pistorm4000.kicad_pcb
python3 przygotuj.py sprawdz
```

## English

R33 assigns J1 to the diagnostic header, J2 to the Raspberry Pi GPIO connector, D2 to the FPGA LED and D3 to the Pi LED. KiCad exports the XML netlist without diagnostics. R32 and R33 match across all 233 components, 423 nets and 1336 pin assignments after applying the reference changes and the corresponding automatic NC net names. ERC and DRC report zero errors and warnings. The board has zero opens and matches the schematic. Native top and underside 3D views are included above. [XML netlist](Kontrola/Pistorm4000_R33.xml) · [ERC](Kontrola/ERC_KiCad.json) · [DRC](Kontrola/DRC_KiCad.json) · [Terms and licences](LICENSES.md)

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

Źródła RTL i skrypty implementacji pochodzą z PiStorm4000 v211.1. Manifest tej rewizji powiązano z sumą SHA-256 aktualnego PCB po porównaniu 92 przypisań U1 i 24 U20. W katalogu głównym pakietu polecenie `python3 przygotuj.py sprawdz` powtarza kontrolę wejść. Po inicjalizacji Xilinx ISE 14.7 polecenie `python3 przygotuj.py cpld` buduje JED. Po inicjalizacji Efinity z obsługą Trion polecenie `python3 przygotuj.py fpga` uruchamia implementację U1 i eksport BIT, HEX oraz BIN. Wyniki trafiają do `Uruchomienia/`. Wsady JED i BIT dla R33 wymagają implementacji w narzędziach producentów. Do sprawdzenia na ukończonej rewizji pozostają czas po trasowaniu, pliki programujące i start z Pi.
