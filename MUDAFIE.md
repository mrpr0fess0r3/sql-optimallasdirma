# Fərdi müdafiə üçün qeydlər

## Beş dəqiqəlik nümayiş

**İlk dəqiqə.** Bu işdə bir sualı yoxladım. PostgreSQL-də indeks hansı sorğuda əlavə yaddaş sərf etməyə dəyər? 2013-cü ildə Nyu-York bölgəsinin üç hava limanından planlaşdırılan 336 776 reysin məlumatlarını götürdüm. Mənfi vaxt fərqi erkən eniş deməkdir. Eniş fərqi məlum olmayan 9 430 sətri saxladım. Onlar reys sayına daxildir, orta qiymətin məxrəcinə daxil olmur.

**İkinci dəqiqə.** Python arxivi oxuyur. Pandas tarixləri və kodları eyni formaya salır. NumPy orta qiyməti, medianı, dispersiyanı və digər göstəriciləri hesablayır. Sonra COPY vasitəsilə 10 sütunu PostgreSQL cədvəlinə yazıram. [Təmizləmə nəticəsini](reference/quality.json) və [SQL cədvəlini](sql/01_table.sql) göstərirəm.

**Üçüncü dəqiqə.** [Q1](sql/q1_route.sql) iyulda JFK-dən Los-Ancelesə planlaşdırılan 985 reysi daşıyıcı üzrə qruplaşdırır. İndeks olmadan server bütün cədvəli oxuyur. Birləşik indeks əvvəlcə iki hava limanına, sonra tarix intervalına görə axtarır. Daşıyıcı və eniş fərqi də indeksdə saxlandığı üçün həmin planda əsas cədvələ əlavə müraciət sayı sıfırdır.

**Dördüncü dəqiqə.** [İcra müddətləri](reference/charts/2_time.png) qrafikində Q1 üçün median 16,666 millisaniyədən 0,261 millisaniyəyə düşür. Göstərici təxminən 64 dəfə sürətlənmə deməkdir. Lakin [tarix intervalını genişləndirəndə](reference/charts/3_range.png) bir həftəlik seçimdəki üstünlük azalır. İllik Q4 sorğusunda hər iki plan bütün cədvəli oxuyur.

**Son dəqiqə.** Bir əlavə sınaqda serverin proqnozunu yoxladım. Əvvəlcə PostgreSQL iyul marşrutu üçün 467 sətir gözləyirdi. Çıxış və təyinat hava limanlarını birlikdə təsvir edən statistika yaratdıqdan sonra proqnoz 984 oldu. Faktiki say 985 idi. Planın növü dəyişmədi. Deməli, yaxşılaşan göstərici proqnozun dəqiqliyidir. Üç indeks cəmi 15,52 MiB yer tutduğuna görə seçim zamanı sorğunun tezliyini də nəzərə almaq lazımdır.

## Canlı SQL nümayişi

1. README-dəki qayda ilə hazır bazanı bərpa edin və ya tam sınağı əvvəlcədən icra edin.
2. pgAdmin-də müvafiq bazanın Query Tool pəncərəsində [04_demo.sql](sql/04_demo.sql) faylını bütöv icra edin. İki planın görünməsi üçün psql da işlətmək olar. Tranzaksiya sonda geri qaytarılır.
3. Müdafiədə hər iki planı eyni anda göstərmək üçün [indekssiz JSON](reference/plans/Q1_A_1_1.json) və [indeksli JSON](reference/plans/Q1_B_2_2.json) fayllarında `Node Type`, `Actual Rows`, `Shared Hit Blocks` və `Heap Fetches` sahələrini müqayisə edin. Ayrı bir icra medianla eyni vaxt verməyə bilər.
4. [Sorğu nəticəsində](reference/results/Q1.csv) AA sətrinə baxın. 272 reys var, lakin orta fərqi hesablamaq üçün 270 müşahidə mövcuddur.

## Mümkün suallar

**Baza niyə ilk mərhələdə əsas açarsızdır?** PostgreSQL əsas açar üçün unikal indeks yaradır. Burada ilkin ölçmə tam indekssiz olmalıdır. İdentifikatorların təkrarı Python və SQL-də ayrıca yoxlanır. Daimi iş bazasında bütövlük üçün əsas açar saxlamaq daha münasibdir.

**Müddəti nə üçün medianla ölçmüsünüz?** Q3-ün indekssiz icralarından biri 99,096 ms çəkib. Bu halda orta qiymət 22,792 ms, median 18,503 ms olur. Median tək-tək uzun icralardan daha az təsirlənir.

**INCLUDE nə edir?** Əlavə sütunların dəyərlərini indeksdə saxlayır. Onlar axtarış açarının ardıcıllığını müəyyən etmir.

**Qismən indeksin məhdudiyyəti nədir?** Q3 üçün indeksə yalnız ən azı 180 dəqiqə gecikənlər düşür. 120 dəqiqədən başlayan sorğuya təkcə bu indeks cavab verə bilməz.

**Niyə bufer bloku sayı diskdən oxunan blok sayına bərabər deyil?** Hit artıq buferdə olan bloka müraciətdir. Bu sınağın əsas planlarında Shared Read Blocks sıfır idi.

**Sorğuların eyni nəticəni verdiyini necə bilirsiniz?** Hər blokda sıralanmış nəticələr birinci blokla müqayisə olunur. Əlavə test 10 variantın nəticələrini Pandas ilə müstəqil hesablayır.

**Hər yerdə 64 dəfə sürətlənmə gözləmək olarmı?** Bu rəqəm yalnız həmin marşrut, cədvəl, server parametrləri və keş vəziyyəti üçün ölçülüb. Başqa məlumat paylanmasında plan dəyişə bilər.
