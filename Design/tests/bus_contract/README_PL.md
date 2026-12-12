# Kontrola FC kandydatów Pistorm4000

Testuje aktualne `host/p4000_transport.c` i aktualny silnik z katalogu `rtl/` wskazanego etapu. Domyślny etap jest wyznaczany z położenia `tests/bus_contract`; można podać `--stage` jawnie. Wyniki są zapisywane do nowego katalogu w `reports/bus_contract`, wraz z poleceniami i SHA-256 wejść przed/po.

```sh
python3 tests/bus_contract/run_bus_contract.py
```

## Wymagany kontrakt

- Zwykłe cykle FC1/2/5/6 pozostają obsługiwane z niezmienionym kodowaniem deskryptora.
- FC0/3/4/7 oraz żądania atomowe otrzymują `P4000_ERR_UNSUPPORTED` przed pierwszym callbackiem backendu; nie zmieniają własności slotów ani liczników.
- FC większe niż 7 nadal otrzymuje `P4000_ERR_ARGUMENT`.
- Odrzucenie IACK nie może zablokować późniejszego zwykłego cyklu ani uszkodzić już przyjętej operacji w drugim slocie.
- Odrzucanie FC7 nie implementuje IACK, AVEC, przerwań ani RMW.

## Rozdzielenie dowodów

`fixtures/v149_host` jest bajtową kopią V149 wyłącznie dla kontroli negatywnej. Oczekiwany jest kod procesu 1 oraz komunikat `FC_FAIL`: stary transport wykonuje COMMIT FC7. Nie jest to nieoczekiwany błąd aktualnego etapu.

Nowy test C ma cztery grupy: nieobsługiwane FC we wszystkich rozmiarach i obu slotach; prawidłowy odczyt/zapis każdego obsługiwanego FC po odrzuconym IACK; zachowanie i opróżnienie poprzedniej operacji; zachowanie odrzucenia atomików i wartości FC spoza trzech bitów. Model rejestrów pochodzi z testów granicy V147 i jest jawną atrapą, nie modelem timingu GPIO. Osobny test uruchamia rzeczywisty silnik HDL i sprawdza jego odrzucenie FC0/3/4/7 bez AS/DS oraz bez transferu danych.

Niezmieniony `test_emu_boundary.c` pochodzi z V147 i jest ponownie kompilowany z aktualnym transportem. `fixtures/V149_host_pg_snapshots.csv` pochodzi z końcowego przebiegu V149 `20261101T184520.472810Z_V149_FINAL_MASTER`: to zachowane wejście do nowego replay C. Wynik replay nie jest nowym uruchomieniem pełnej symulacji PG. Aktualny pełny przebieg FPGA/DA pozostaje oddzielnym testem etapu.

Historyczne surowe testy transportu V146 celowo sprawdzały przepuszczanie wszystkich FC0…7 przed powstaniem silnika V147. Nie są uznawane za regresję przechodzącą nową politykę. W tym katalogu znajduje się jawny test zgodności transportu z zakresem rzeczywistego silnika.

Wynik PASS nie oznacza uruchomienia Emu68, fizycznego A4000, kwalifikacji faz CPUCLK, fit, STA, bitstreamu ani JED.
