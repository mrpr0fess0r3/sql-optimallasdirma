# SQL verilənlər bazasının optimallaşdırılması

**Praktikum: Python ilə data mühəndisliyi** fənni üzrə 9-cu mövzu. Bu layihədə 2013-cü ilə aid 336 776 uçuş qeydi üzərində PostgreSQL-in üç B-tree indeksindən necə istifadə etdiyi ölçülür. Nəticə 4 əsas sorğu və bir tarix filtrinin 7 müxtəlif müddəti üzrə yoxlanıb. Yeddi günlük sınaq Q2 ilə eynidir.

## Nəticələrə tez baxış

| Sorğu | İndekssiz median, ms | İndeksli median, ms | İndekslər olduqda oxuma üsulu |
|:---|---:|---:|:---|
| Q1. İyulda JFK–LAX reysləri | 16,6660 | 0,2610 | Index Only Scan |
| Q2. Yanvarın ilk həftəsi | 17,4840 | 1,1975 | Bitmap Heap Scan |
| Q3. Ən azı 180 dəqiqə gecikən uçuşlar | 18,5030 | 0,4405 | Index Only Scan |
| Q4. İllik hesabat | 86,4865 | 86,9590 | Seq Scan |

Bu rəqəmlər bir PostgreSQL 16.2 mühitində, məlumatlar buferdə olduğu vaxt alınıb. Q4 üçün 0,55%-lik fərq müşahidə edilən dəyişkənliyin daxilindədir. Başqa kompüterdə icra müddətləri fərqlənə bilər.

![Q1, Q2 və Q3 üzrə median müddətlər](reference/charts/2_time.png)

[Ölçmələr](reference/timings.csv) · [İcra planları](reference/plans/) · [Verilənlərin mənbəyi](data/SOURCE.md) · [Müdafiə üçün qeydlər](MUDAFIE.md)

## Qovluqlar və sənədlər

| Yol | Təyinat |
|---|---|
| `data/flights.csv.zip` | Açıq ilkin CSV arxivi. Əllə çıxarmağa ehtiyac yoxdur. |
| `data/flights_clean.csv.gz` | Sıxılmış, 10 sütunlu təmiz cədvəl. Pandas faylı birbaşa oxuyur. |
| `sql/` | Baza, cədvəl, indekslər, Q1–Q4, nümayiş və genişləndirilmiş statistika |
| `src/prepare.py` | Pandas ilə təmizləmə və NumPy ilə təsviri statistika |
| `src/benchmark.py` | COPY, ölçmə ardıcıllığı, nəticələrin müqayisəsi və JSON planları |
| `src/analysis.py` | Median, kvartillər, müddət nisbətləri və beş qrafik |
| `reference/` | Hesabatdakı sınağın sabit nəticələri. Yeni ölçmələr ayrıca saxlanır. |
| `backup/lab_flights.dump` | PostgreSQL-in arxiv formatında sxem, cədvəl və üç indeks |
| `tests/` | Yeddi avtomatik yoxlama, o cümlədən Pandas ilə ayrıca hesablama |
| `run.py` və `requirements.txt` | Proqramın giriş nöqtəsi və kitabxanaların versiyaları |

## 1. Python mühitini hazırla

Sınaq Python 3.12, PostgreSQL 16 və UTF-8 kodlaşdırması ilə aparılıb. Layihə qovluğunu açın. Windows-da PowerShell və ya VS Code terminalında aşağıdakı əmrləri ardıcıllıqla icra edin.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

macOS və Linux üçün mühiti belə yaratmaq olar.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Windows terminalında mühiti aktivləşdirməmisinizsə, növbəti əmrlərdə `python` əvəzinə `.venv\Scripts\python.exe` yazın. Yeddi yoxlama üçün məlumat bazasına qoşulmaq lazım deyil. Proqram hazır arxivi oxuyur, sətirləri, göstəriciləri və saxlanmış SQL nəticələrini yenidən yoxlayır.

## 2. PostgreSQL olmadan ilkin emalı yoxla

```bash
python run.py --prepare-only
```

`output/` qovluğunda `flights_clean.csv`, `quality.json` və `statistics.csv` yaranır. Çatışmayan gecikmələr CSV-də boş qalır. SQL-ə yüklənəndə bu xanalar NULL olur. Mənfi gecikmə planlaşdırılmış vaxtdan tez uçuş və ya eniş deməkdir.

## 3. Tam sınağı işə sal

Yerli PostgreSQL xidmətini başladın. pgAdmin-də `postgres` bazasının Query Tool pəncərəsində [00_database.sql](sql/00_database.sql) faylını bir dəfə icra edin. Terminalda psql quraşdırılıbsa, eyni işi bu əmrlə görə bilərsiniz.

```bash
psql -h 127.0.0.1 -U postgres -d postgres -f sql/00_database.sql
```

Artıq `lab_flights` adlı ayrıca tədris bazanız varsa, onu yenidən yaratmayın. Həmin bazada sxem yaratmaq hüququ olan istifadəçi adını yazın.

```bash
python run.py --database lab_flights --user postgres --password
```

Şifrə soruşulanda yerli PostgreSQL istifadəçisinin şifrəsini daxil edin. Şifrə fayllara yazılmır. Proqram libpq-nun PGHOST, PGPORT, PGDATABASE, PGUSER və PGPASSFILE parametrlərini də qəbul edir.

Proqram `flight_lab` sxemini yaradır, təmiz CSV-ni COPY ilə yükləyir, sətir sayını və identifikatorları yoxlayır. İndeksləri yalnız yeni sxemdə dəyişir. Sonda üç indeks saxlanır. Eyni təcrübəni təkrar etmək üçün yeni sxem və çıxış qovluğu seçin.

```bash
python run.py --user postgres --password --schema flight_lab_2 --output output/run2
```

Sxem adı təkrarlanarsa proqram dayanır. Təcrübə üçün ayrıca baza işlədin. Hazır ehtiyat nüsxəsini bərpa etdiyiniz sxemdə yeni ölçmə başladarkən başqa sxem adı seçin.

## 4. Nəticəni yoxla

- `summary.csv` əsas sorğuları, `ranges.csv` isə tarix intervalının təsirini göstərir.
- `timings.csv` daxilindəki hər bir `plan` adı `plans/` qovluğunda saxlanan konkret JSON faylına aiddir. Məsələn, [Q1 üçün indeksli plan](reference/plans/Q1_B_2_2.json) indeksi və cədvələ əlavə müraciətlərin sayını göstərir.
- `checks.csv` hər blokun nəticəsini birinci blokla müqayisə edir. `results/` qovluğunda sıralanmış sətirlər saxlanır.
- `environment.json` server konfiqurasiyasını, `costs.csv` indeks ölçülərini, `estimates.csv` Q1 üzrə say proqnozlarını saxlayır.
- Qrafikləri yeni ölçmələrdən təkrar yaratmaq üçün `python -m src.analysis output` əmrini icra edin. Hazır hesabatın ilkin məlumatları `reference/` qovluğunda qalır.

Yeni icranı sınaqdan keçirmək üçün PowerShell-də bu iki əmri işə salın.

```powershell
$env:RESULT_DIR = "output"
python -m unittest discover -s tests -v
```

Linux və macOS-da `RESULT_DIR=output python -m unittest discover -s tests -v` kifayətdir.

## 5. Ölçmə qaydası

A vəziyyətində cədvəldə indeks yoxdur. B vəziyyətində [üç indeks](sql/02_indexes.sql) mövcuddur. Blokların sırası **A B B A B A A B** şəklindədir. Hər blokda 10 sorğu variantının nəticəsi ayrıca alınır, sonra 2 hazırlıq və 5 ölçmə dövrü aparılır. Hər dövrdə sıra sabit başlanğıc qiyməti 666 olan təsadüfi qarışdırma ilə dəyişir. Beləliklə, 10 × 8 × 5 = 400 ölçmə alınır. Onların 160-ı Q1–Q4 sorğularına aiddir. Daha iki plan ayrıca statistika sınağına aiddir.

Əsas meyar `EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, SUMMARY ON, FORMAT JSON)` nəticəsindəki `Execution Time` sahəsidir. Planlaşdırma müddəti ayrıca saxlanır. Hər vəziyyətin 20 təkrarının medianı hesablanır. Sürətlənmə A medianının B medianına nisbətidir. Həm əsas, həm də köməkçi planlarda göstəriciləri toplamaq eyni bufer müraciətini iki dəfə saya bilər. Buna görə kök düyünün `Shared Hit Blocks` və `Shared Read Blocks` sahələri toplanır.

## 6. Hazır bazanı bərpa et və nümayiş etdir

Bu variant tam sınağın əvəzinə hazır sxemi başqa, boş bazaya yükləmək üçündür. PostgreSQL 16 və ya uyğun yeni versiyanın `pg_restore` proqramından istifadə edin.

```bash
createdb -h 127.0.0.1 -U postgres flights_demo
pg_restore -h 127.0.0.1 -U postgres --no-owner --no-privileges --exit-on-error -d flights_demo backup/lab_flights.dump
psql -h 127.0.0.1 -U postgres -d flights_demo -c "VACUUM (ANALYZE) flight_lab.flights"
psql -h 127.0.0.1 -U postgres -d flights_demo -v ON_ERROR_STOP=1 -f sql/04_demo.sql
```

pgAdmin-də də əvvəlcə boş baza yaradıb Restore pəncərəsində `backup/lab_flights.dump` seçmək olar. Sonra `VACUUM (ANALYZE) flight_lab.flights` əmrini tək icra edin. [04_demo.sql](sql/04_demo.sql) faylı bir tranzaksiyada Q1-in iki planını göstərir və ROLLBACK ilə indeksləri bərpa edir. Faylı bütöv icra edin. Digər SQL fayllarını tək işlətdikdə əvvəlcə `SET search_path TO flight_lab, pg_catalog` əmrini verin.

## 7. Git tarixçəsi

`git log --oneline` əmri məlumatların əlavə olunması, ilkin emal, SQL, ölçmə, yoxlama və sənədləşdirmə mərhələlərini göstərir. ZIP paketindəki Git tarixçəsini bərpa etmək üçün arxivi çıxarın və `layihe.bundle` faylının olduğu qovluqda `git clone layihe.bundle sql-git` əmrini icra edin. Bu əməliyyat üçün internet tələb olunmur.

Saxlanmış məlumatların mənşəyi və istifadə şərtləri [data/SOURCE.md](data/SOURCE.md) sənədində, elmi mənbələr və nəticələrin şərhi yekun hesabatdadır.

## 8. Müstəqil təkrar

[İkinci sınaq](reference/repeat/summary.csv) eyni CSV-dən ayrıca sxemə yeni yükləmə ilə aparılıb. Q1, Q2, Q3 üzrə müddət nisbətləri müvafiq olaraq 69,50, 13,83 və 37,74 olub. Q4 yenə tam oxuma ilə icra edilib. İki seriyanın vaxtları birləşdirilməyib. `reference/repeat/` daxilində ikinci seriyanın xam ölçmələri, planları və yoxlama nəticələri var.

## 9. Planın dəyişdiyi interval

[365 planın cədvəli](reference/calendar_plans.csv) Q2-nin 1 yanvardan başlayan bütün mümkün gündəlik intervallarını əhatə edir. `EXPLAIN (FORMAT JSON)` ilə alınan bu proqnozlar vaxt ölçmələrinə daxil deyil. Hər iki təkrar sınaqda 188 gün üçün Bitmap Heap Scan, 189-cu gündən etibarən Seq Scan seçilib. Parametrlər, fiziki sıra və ya verilənlər dəyişsə, keçid nöqtəsi də dəyişə bilər.
