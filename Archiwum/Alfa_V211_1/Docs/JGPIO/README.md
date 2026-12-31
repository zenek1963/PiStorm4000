# JGPIO w PiStorm4000

## V211 · położenie po poprawce

Patrząc na wierzch karty ze złączem JGPIO przy górnej krawędzi, pin **1 jest na dole po prawej**. Pin 2 leży nad nim. Po lewej są piny 39 na dole i 40 na górze. Dotyczy to fabrycznej maliny 3A+ wpiętej pinami w dół na czterech dystansach HPI1–HPI4, z USB-A po lewej. Pin 1 jest na malinie wyjściem 3,3 V i w V211 ma pole NC. Zasilanie +5 V doprowadzają piny 2 i 4.

![Numeracja styków w widoku z góry na kartę](JGPIO_V211_widok_z_gory.png)

[40 styków V211 ze współrzędnymi pól lutowniczych](../../Verification/JGPIO/JGPIO_40.csv) · [Kontrola miedzi w Gerberze](../../Verification/JGPIO/Gerber.json)

## V210 · wstrzymanie montażu

**Nie podłączaj fabrycznego Raspberry Pi 3A+ do V210 i nie zasilaj takiego zestawu.** Błąd dotyczy bezpośredniego montażu fabrycznymi pinami w dół na czterech dystansach HPI1–HPI4. Gerbery i źródła z wydania V210 zawierają ten układ.

Patrząc na wierzch karty ze złączem JGPIO przy górnej krawędzi, pad 1 V210 leży po lewej w wewnętrznym rzędzie. W złożonym zestawie Raspberry Pi leży elementami do dołu, z portem USB-A po lewej. Fizyczny pin 1 Raspberry Pi wypada po prawej w wewnętrznym rzędzie. Otwory dystansów pokrywają się w takim złożeniu.

| Pad JGPIO na karcie V210 | Połączenie na karcie | Styk wpiętego fabrycznego Pi |
| --- | --- | --- |
| 2 | +5 V | pin 40, BCM21 |
| 4 | +5 V | pin 38, BCM20 |
| 39 | GND | pin 1, szyna 3,3 V Raspberry Pi |
| 1 | NC | pin 39, GND |

Nadruk „1” wskazuje rzeczywisty pad 1 projektu V210. Błąd wynika z lustrzanej kolejności 20 kolumn przy złożeniu dwóch płytek. Obrót symetrycznego korpusu o 180° na tej samej miedzi nie zmieni połączeń. DRC i porównanie PCB ze schematem sprawdzają przypisania wewnątrz projektu. Orientację trzeba dodatkowo porównać z fizycznym J8 Raspberry Pi.

[Wszystkie 40 styków i współrzędne padów na PCB V210](V210_JGPIO_40.csv) · [Rysunek mechaniczny Raspberry Pi 3A+](https://pip.raspberrypi.com/categories/512) · [Oficjalny rozkład GPIO](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio)
