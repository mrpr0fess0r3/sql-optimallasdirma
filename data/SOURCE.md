# Uçuş məlumatlarının mənşəyi

İlkin mənbə ABŞ Nəqliyyat Statistikası Bürosunun (BTS) uçuşların vaxtında yerinə yetirilməsi üzrə bazasıdır. Hadley Wickham bu məlumatları **nycflights13** toplusunda sistemləşdirib. Michael Chow həmin məlumatları eyniadlı Python paketində yayır.

- [Dəyişənlərin izahı və BTS istinadı](https://nycflights13.tidyverse.org/reference/flights.html)
- [Hadley Wickham, nycflights13, CRAN](https://doi.org/10.32614/CRAN.package.nycflights13)
- [Michael Chow, Python üçün nycflights13 0.0.3, PyPI](https://pypi.org/project/nycflights13/0.0.3/)
- [Məlumatların istifadə şərti, CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

`flights.csv.zip` arxivi Python paketindəki `nycflights13/data/flights.csv.zip` faylının dəyişdirilməmiş surətidir. İçində 19 sütun və başlıqdan əlavə 336 776 sətir var. Zaman dövrü 2013-cü ilin yanvar–dekabr aylarını, əhatə dairəsi EWR, JFK və LGA hava limanlarından planlaşdırılan reysləri əhatə edir.

Arxivin SHA-256 dəyəri

```text
b6b5560eeae070d89916f5d6b7019179c07d97cef3a61db0887ca9cf78a7ad5d
```

`flights_clean.csv` faylını `src/prepare.py` yaradır. Hazır nüsxə `flights_clean.csv.gz` şəklində itkisiz sıxılıb. Hər sətrin ilkin mövqeyi `source_row` sütununda saxlanır. Planlaşdırılmış gün yerli tarixdir. Mənfi gecikmə vaxtından əvvəl uçuşu və ya enişi bildirir. Boş gecikmə müşahidə olunmamış göstəricidir. `distance_mi` mil, `air_min`, `dep_delay` və `arr_delay` dəqiqə ilə ölçülür. `flight_no` yalnız reys nömrəsidir və təkbaşına sətri müəyyən etmir.
