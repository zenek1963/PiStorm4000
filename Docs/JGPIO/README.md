# JGPIO V210 · wstrzymanie montażu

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
