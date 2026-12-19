# Hướng dẫn văn phong

Luật văn phong cho mọi lượt dịch và review bản Việt hoá *Sunless Sea*. Đọc cùng
[quy-trinh.md](quy-trinh.md) (nguyên tắc dịch, rubric) và [glossary/thuat-ngu.tsv](../glossary/thuat-ngu.tsv).
Thứ tự ưu tiên khi các luật vênh nhau: **kỹ thuật** (token, thẻ, xuống dòng) > **chính xác** > **glossary** >
**văn phong** > **độ dài**.

Mọi ví dụ trong tài liệu này là câu tự viết theo tinh thần game, không phải câu trong game.
Thuật ngữ xuất hiện trong ví dụ (như "Kinh Hãi" cho Terror) chỉ là tạm; bản đúng luôn lấy từ glossary.
Bản dịch thử ở khao-sat.md mục 9 (ghi chú `POC`) không ràng buộc, sẽ dịch lại sau G2.

## Các điểm chờ người dùng chốt ở G2

| Mã | Câu hỏi | Khuyên | Mục |
|---|---|---|---|
| PA-NGOI | Người kể gọi thuyền trưởng là gì | PA2: "bạn" tiết chế, lược chủ ngữ khi câu vẫn rõ | 2 |
| PA-XUNGHO | Quý tộc, quan chức gọi thuyền trưởng là gì | PA2: "thuyền trưởng", tự xưng "tôi"/"ta" theo vị thế | 3 |
| PA-Z | Xử lý `zee`, `zailor`, `zubmarine` | PA1: dịch thường (biển, thủy thủ, tàu ngầm) | 5 |
| Neath | Tên thế giới ngầm và cư dân | PA1, Cõi Ngầm và dân Cõi Ngầm | 4.1, glossary |
| Echo | Đồng tiền và tên đầy đủ của Chợ | PA1, Tiếng Vọng và Chợ Tiếng Vọng | glossary |
| Drownie | Tên dân dưới nước và ba bài hát | PA1, Người Đuối | glossary |
| First Officer | Chức danh sĩ quan đứng thứ hai, gồm cả First Mate | PA1, Đại Phó | 4.1, glossary |
| DANHXUNG (xin duyệt) | Chữ các bậc của quality *Addressed as* (token `[q:Addressed as]`) | `Bà`, `Ông`, `Công dân`, `Ngài`, `Phu nhân`, `Thuyền trưởng`, `(lầm bầm)` | 3 |
| VIETHOA-Q (xin duyệt) | Viết hoa tên quality | Viết hoa mọi âm tiết của từ chính, kể cả tên dài (như tên riêng, mục 4.3) | 4.3, 6 |

Hai dòng "xin duyệt" là quyết định đã có đề xuất duy nhất nhưng ảnh hưởng rộng, cần người dùng gật đầu.
Các dòng cùng nhóm trong glossary dùng chung một lựa chọn. Bản dịch thử dùng phương án khuyên ở mỗi dòng.

---

## 1. Giọng chung

**Quy tắc**

- Văn kể chuẩn mực, hơi cổ điển, giống truyện dịch văn học thế kỷ 19. Câu ngắn và câu dài xen nhau như bản gốc;
  câu chốt ngắn ở cuối đoạn giữ đúng chỗ cuối đoạn.
- **Hài hước khô:** nói giảm, giọng tỉnh bơ. Không thêm từ cảm thán, không giải thích câu đùa, không thêm dấu `!`
  mà gốc không có.
- **Rùng rợn tiết chế:** tả đúng mức gốc. Gốc nói "khó chịu" thì đừng viết "kinh hoàng tột độ".
  Để chi tiết và khoảng lặng gây sợ, không để tính từ gây sợ.
- **Hán Việt vừa phải:** dùng khi cần sắc thái trang trọng, cổ hoặc lạnh (hải đồ, tử khí, ân huệ);
  không chồng ba bốn từ Hán Việt liền nhau. Hành động và cảm giác cơ thể ưu tiên từ thuần Việt.
- **Tránh văn hiện đại:** không dùng từ mượn đời nay (OK, check, stress, team, sếp, xịn, đỉnh, chill, toang),
  không tiếng lóng mạng (khum, j, z, ét o ét), không từ ngữ hành chính (tiến hành, thực hiện, triển khai).
- **Giọng theo nhân vật:** quý tộc nói trau chuốt, vòng vo; thủy thủ nói mộc, cộc, có tiểu từ (đấy, chứ, nhỉ, à);
  dân London tầng lớp dưới nói thân mật, suồng sã. **Không** dùng chính tả phương ngữ (dzậy, hông, mô, răng)
  để tả giọng quê hay giọng Cockney: người đọc sẽ gắn nhân vật với một vùng miền Việt Nam.
  (Lối viết cổ chỉ dùng cho bia khắc, văn bản xưa – mục 8 – không dùng cho giọng nói nhân vật.)
- Đơn vị đo giữ hệ Anh theo tên Việt quen dùng (dặm, sải, pao, thước Anh); tiền tệ theo glossary.

**Ví dụ** (EN là câu tự viết để minh hoạ)

> EN: The fog lifts. The lighthouse is gone. So, regrettably, is the keeper.
> Nên: Sương tan. Ngọn hải đăng đã biến mất. Đáng tiếc thay, người gác đèn cũng vậy.
> Tránh: Khi màn sương mù tan đi, ngọn hải đăng đã hoàn toàn biến mất một cách bí ẩn, và thật đáng buồn là người gác hải đăng cũng biến mất luôn rồi!

> EN: Something knocks on the hull. Twice. The nearest port is very far away.
> Nên: Có gì đó gõ vào thân tàu. Hai lần. Cảng gần nhất còn xa lắm.
> Tránh: Một tiếng gõ rợn người, ghê rợn đến kinh hoàng vang lên từ thân tàu...

## 2. Ngôi kể

Người kể nói với người chơi ở ngôi thứ hai, thì hiện tại, có lúc thân tình, có lúc mỉa mai
(người kể có lúc thản nhiên báo trước cái chết của chính thuyền trưởng). Cách dịch "you" phải chịu được cả hai giọng.

**Đã chốt, áp cho mọi phương án**

- Thuyền trưởng **không có giới tính** trong văn kể: không bao giờ gọi thuyền trưởng là anh, chị, ông, bà, hắn, cô ta.
- Lời thoại của chính thuyền trưởng ("you say...") tự xưng **"tôi"**, ở mọi phương án.
- Ghi chú cơ chế trong ngoặc vuông `[...]` dùng "bạn" ở mọi phương án (văn hướng dẫn, cần rõ ràng).
- "your" thường bỏ được: "your ship" → "tàu", "con tàu"; chỉ thêm "của bạn"/"của mình" khi có thể nhầm chủ sở hữu.

**PA-NGOI – chờ chốt ở G2**

> EN (tự viết): You light your pipe and study the crew. They will not meet your eyes. You are, it must be said, losing at cards.

- **PA1 – "bạn" ở mọi câu có chủ ngữ "you".**
  "Bạn châm tẩu, quan sát đám thủy thủ. Họ không dám nhìn vào mắt bạn. Phải nói thật, bạn đang thua bài."
  Ưu: rõ, dễ làm đều tay, quen với người chơi game Việt. Nhược: "bạn" lặp dày đặc nghe như sách hướng dẫn,
  kéo giọng về hiện đại.
- **PA2 – "bạn" tiết chế (khuyên).** Dùng "bạn" ở câu mở đoạn và khi đổi chủ thể; các câu tiếp theo lược chủ ngữ
  hoặc đổi cấu trúc để "bạn" không lặp quá một lần trong hai câu.
  "Bạn châm tẩu, lặng nhìn đám thủy thủ. Chẳng ai dám nhìn lại. Phải nói thật, ván này bạn đang thua."
  Ưu: tự nhiên như văn viết tiếng Việt, giữ được giọng mỉa. Nhược: agent dịch phải tự cân, reviewer phải soát.
- **PA3 – "ngài".**
  "Ngài châm tẩu, lặng nhìn đám thủy thủ. Chẳng ai dám nhìn vào mắt ngài. Phải nói thật, ngài đang thua bài."
  Ưu: trang trọng, có màu cổ. Nhược: người kể thành kẻ hầu; câu mỉa nghe như lời gia nhân; "ngài" còn dùng cho
  quý tộc trong lời thoại nên dễ lẫn.

**Khuyên PA2:** giữ giọng văn chương mà vẫn rõ ai làm gì; PA1 là phương án lùi nếu người dùng muốn đều tay hơn.

## 3. Bảng xưng hô theo cặp vai

**Nguyên tắc nền (đã chốt)**

1. **Thuyền trưởng trung tính giới.** Người chơi chọn cách được gọi qua quality *Addressed as*
   (Madam, Sir, Citizen, my lord, my lady, Captain, (mumble); chữ Việt đề xuất ở điểm 2 dưới đây). Vì vậy ngoài token, mọi nhân vật gọi thuyền trưởng bằng
   **"thuyền trưởng"** (cả khi hô gọi lẫn làm đại từ ngôi hai), hoặc "ngài", "mày", "ngươi" tuỳ vai –
   các từ này không mang giới tính. Không bao giờ dùng anh/chị/ông/bà/cô/cậu cho thuyền trưởng ngoài token.
2. **Token `[q:Addressed as]` chỉ là tiếng hô gọi.** Game thay token bằng chữ của bậc được chọn. Đặt token ở
   vị trí hô gọi: đầu lời thoại, hoặc sau "thưa" ở cuối câu; người thô lỗ dùng dạng "[q:Addressed as] này, ...".
   Không dùng token làm chủ ngữ hay tân ngữ (bậc "(lầm bầm)" sẽ làm câu vô nghĩa). Viết token đúng từng ký tự,
   kể cả biến thể lạ có dấu `:` bên trong.
   **Đề xuất DANHXUNG (xin duyệt ở G2)** – chữ các bậc, `LevelDescriptionText` của quality 102969, theo thứ tự
   Madam, Sir, Citizen, my lord, my lady, Captain, (mumble): `Bà`, `Ông`, `Công dân`, `Ngài`, `Phu nhân`,
   `Thuyền trưởng`, `(lầm bầm)`. Đây là danh sách duy nhất; nơi khác trong tài liệu dẫn về đây. Viết hoa chữ đầu để đứng được ở đầu câu và đọc như danh xưng
   kính trọng khi đứng giữa câu; không gắn sẵn "thưa" để người dịch tự quyết mức lễ độ theo người nói.
   > Ví dụ: "[q:Addressed as], chuyến hàng này không được chậm." / "Tôi không quên ơn đâu, thưa [q:Addressed as]."
3. **Mỗi nhân vật lặp lại giữ nguyên một cách xưng hô.** Batch đầu tiên gặp nhân vật quyết định và ghi vào `note`
   dạng `XUNG-HO: <tên> tự xưng tôi, gọi thuyền trưởng là thuyền trưởng, kể: ông ta`. Điều phối chép vào
   cột `ghi_chu` của glossary (loại `nhan-vat`); batch sau phải theo. Đổi xưng hô chỉ khi truyện đổi quan hệ
   (kết bạn, phản bội) và phải ghi `note`.

**Nhân vật nói với thuyền trưởng**

| Cặp vai | Tự xưng | Gọi thuyền trưởng | Ghi chú |
|---|---|---|---|
| Người kể → thuyền trưởng | – | theo PA-NGOI (khuyên "bạn" tiết chế) | mục 2 |
| Thủy thủ, sĩ quan → thuyền trưởng | tôi; số đông: chúng tôi, thủy thủ thô: bọn tôi | Thuyền trưởng | "Cap'n", "Skipper" cũng là "Thuyền trưởng", độ suồng sã thể hiện bằng tiểu từ |
| Trẻ em → thuyền trưởng | em, số đông dùng bọn em | thuyền trưởng | Ví dụ Slivvy. Giữ tật nói lắp theo mục 8 |
| Dân thường, chủ quán, con buôn → thuyền trưởng | tôi | thuyền trưởng; kẻ khúm núm, nịnh: ngài | |
| Quý tộc, quan chức (Bộ Hải Quân, quan cai trị) → thuyền trưởng | **PA-XUNGHO** | **PA-XUNGHO** | xem dưới |
| Kẻ thù thô lỗ (cướp biển, côn đồ, lính đánh thuê) → thuyền trưởng | tao; số đông: bọn tao | mày | |
| Kẻ thù kẻ cả, có học, vua chúa thù địch → thuyền trưởng | ta | ngươi | |
| Kẻ đáng sợ mà lịch thiệp (ác quỷ, gián điệp, kẻ buôn linh hồn) → thuyền trưởng | tôi | thuyền trưởng, hoặc ngài (giọng mỉa) | sự lịch sự là một phần cái rợn, đừng làm thô đi |
| Người thân thiết, người tình → thuyền trưởng | tôi | thuyền trưởng; "my friend" → bạn tôi, "my dear" → bạn thân mến, "darling" → cưng | đều trung tính giới |
| Sinh vật, thực thể siêu nhiên biết nói → thuyền trưởng | ta; số đông: chúng ta | ngươi | gốc viết HOA thì giữ HOA |

**Thuyền trưởng nói với người khác** (luôn tự xưng **"tôi"**, trừ khi thách thức)

| Cặp vai | Thuyền trưởng tự xưng | Gọi đối phương |
|---|---|---|
| → sĩ quan, thủy thủ | tôi | chức danh hoặc tên; ngôi hai: anh/chị (trẻ: cậu/cô, già: ông/bà) theo giới tính gốc đã cho; cả đoàn: mọi người |
| → dân thường | tôi | ông/bà/anh/chị theo tuổi và giới tính gốc |
| → quý tộc, quan chức | tôi | ngài, phu nhân, bà |
| → kẻ thù | tôi (lạnh lùng) / ta (thách thức) | ông/bà (lạnh lùng) / ngươi (thách thức); tránh tao–mày trừ khi gốc thô tục rõ |
| → thực thể siêu nhiên | tôi | ngài (kính sợ) / ngươi (thách thức) |

**PA-XUNGHO – quý tộc, quan chức gọi thuyền trưởng – chờ chốt ở G2**

> EN (tự viết): "I trust the voyage was not too tiresome, Captain. Do sit. The Admiralty has a small request."

- **PA1 – "ngài", tự xưng "tôi".**
  "Tôi mong chuyến đi không làm ngài quá mệt, thưa thuyền trưởng. Mời ngài ngồi. Bộ Hải Quân có một thỉnh cầu nhỏ."
  Ưu: lịch sự, quen tai kiểu phim dịch. Nhược: cùng một người nói, token cho ra "thưa Bà" (hay "thưa Ông",
  "Công dân") rồi câu sau lại "ngài" – hai kính ngữ khác bậc cho cùng thuyền trưởng, đọc như đổi người;
  thêm nữa xoá thứ bậc xã hội mà game hay đem ra mỉa (quý tộc London coi thuyền trưởng là kẻ làm thuê),
  và "ngài" thành từ dùng cho cả hai phía.
- **PA2 – "thuyền trưởng", tự xưng "tôi"; vua chúa và kẻ kiêu ngạo tự xưng "ta" (khuyên).**
  "Chuyến đi không đến nỗi mệt chứ, thuyền trưởng? Mời ngồi. Bộ Hải Quân có một việc nhỏ."
  Một ông hoàng: "Ta nghe danh thuyền trưởng đã lâu. Ngồi đi."
  Ưu: giữ thứ bậc, lịch sự mà lạnh; "thuyền trưởng" là tên vai, đứng cạnh chữ của token ("thưa Bà... thuyền trưởng")
  không vênh bậc như "ngài". Nhược: lặp "thuyền trưởng" –
  xử lý bằng cách lược ngôi hai khi câu vẫn rõ.

**Khuyên PA2:** đúng quan hệ xã hội thời Victoria và giữ "ngài" làm dấu hiệu của sự khúm núm hay mỉa mai.

**Ngôi thứ ba trong văn kể (đã chốt)**

- Chọn theo vị thế và thái độ của truyện với nhân vật: **ông ta/bà ta** (lớn tuổi, có địa vị), **anh ta/cô ta**
  (trẻ, ngang hàng), **gã/mụ** (đáng ngờ, thô lỗ), **hắn/ả** (phản diện, nguy hiểm), **y** (nam, trang trọng, dùng thưa).
- "it" chỉ thú, vật, sinh vật → **nó**. "it" chỉ một nhân vật dạng người mà bản chất không rõ → lặp danh hiệu
  ("kẻ lạ mặt", "vị khách") hoặc **nó**, không gán "hắn"/"ả". "they" số ít (nhân vật không rõ hoặc không theo giới) → lặp danh hiệu,
  hoặc "người đó", "người ấy"; không tự gán giới tính.
- Không dùng **anh ấy/cô ấy** (giọng hiện đại, xem mục 9).
- Người khác nói về thuyền trưởng: "thuyền trưởng", "vị thuyền trưởng", "người đó".
- Thực thể thần thánh: văn kể lặp tên hoặc dùng "nó" nếu gốc là "it"; trong lời tín đồ dùng **Ngài** viết hoa.

> EN (tự viết): The Bosun spits. "She's not right, that one." The stranger at the bar raises its glass to you.
> VI: Viên thủy thủ trưởng nhổ toẹt. "Mụ đó không bình thường đâu." Kẻ lạ mặt bên quầy nâng ly về phía bạn.
> (Kẻ lạ dạng người được gốc gọi "it": lặp danh hiệu "kẻ lạ mặt", không gán "hắn" hay "ả".)

## 4. Tên riêng

### 4.1 Thủ tục quyết định

Đi theo thứ tự; dừng ở bước đầu tiên khớp. Đề xuất mới (chưa có trong glossary `approved`) ghi `note`
dạng `TERM? en => vi`.

| Bước | Loại tên | Quyết định | Ví dụ minh hoạ (glossary chốt bản cuối) |
|---|---|---|---|
| 0 | Đã có trong glossary `approved` | Dùng đúng bản glossary, không biến tấu | – |
| 1 | **Tên người** (tên, họ, tên ngoại lai) | **Giữ nguyên** chính tả, không phiên âm kiểu Việt | Penstock, Zaira, Lorenzo, Mihir |
| 2 | Biệt danh dạng **"Mr/Mrs + từ thường"** là chơi chữ (các Chủ nhân ở Chợ, nhân vật huyền thoại) | **Dịch nghĩa** thành "Ngài/Bà + nghĩa" | Mr Iron → Ngài Sắt (tạm) |
| 3 | **Danh hiệu mô tả** (tính từ + danh từ, kiểu nhân vật đặc trưng của game) | **Dịch nghĩa**, đảo trật tự Việt (danh từ trước), viết hoa mỗi âm tiết | Haunted Doctor → Bác Sĩ Bị Ám ("Bị" viết hoa, xem 4.3); Pirate-Poet → Thi Sĩ Hải Tặc |
| 4 | **Địa danh thật** hoặc **tên không mang nghĩa tiếng Anh** (bịa, cổ, ngoại lai) | **Giữ nguyên** | London, Low Barnet, Irem, Varchas, Dahut, Polythreme |
| 5 | Địa danh **"danh từ chung + tên riêng"** | Dịch phần chung, **đặt trước**, giữ phần riêng | Port Carnelian → Cảng Carnelian; Mount X → Núi X |
| 6 | Địa danh **mô tả bằng từ tiếng Anh thường** | **Dịch nghĩa** nếu đạt cả hai điều kiện ở 4.2; không đạt → giữ nguyên | Isle of Cats → Đảo Mèo; Mutton Island → Đảo Thịt Cừu; Fallen London → London Sa Ngã |
| 7 | **Phe phái, quốc gia, dân tộc, loài** | Dịch nghĩa nếu là từ tiếng Anh có nghĩa; giữ nguyên nếu là từ bịa | Admiralty → Bộ Hải Quân; Khanate → Hãn Quốc; Clay Men → Người Đất Sét |
| 8 | **Thuật ngữ thế giới** (cõi, tiền tệ, thế lực vũ trụ), kể cả từ bịa ghép từ từ có nghĩa | Dịch nghĩa phần có nghĩa thành từ Việt ngắn, viết hoa như tên riêng. **Ngoại lệ: Unterzee giữ nguyên** (tên bịa mang dáng ngoại, mang luôn nét lạ chữ z – mục 5). **Neath** chưa chốt ở đây: glossary đưa thành PA lên G2 | Surface → Mặt Đất |
| 9 | **Tên tàu** | **Giữ nguyên**, thêm "tàu" phía trước khi câu cần | tàu Nocturne |
| 10 | **Tên tác phẩm** (sách, bài hát, vở kịch) | Dịch nghĩa, viết hoa chữ đầu và tên riêng bên trong (kiểu tên sách Việt); giữ `<i>` nếu gốc có | – |
| 11 | **Chức danh, vị trí trên tàu** | Dịch nghĩa; viết hoa khi gốc viết hoa (dùng như tên, tên quality), viết thường khi là danh từ thường | First Officer → Đại Phó (PA1 chờ duyệt); the surgeon → bác sĩ tàu |
| 12 | **Tên trùng từ thường** (chỉ số, tài nguyên, thực thể) | Xem 4.4 | Iron, Hearts, Pages, Veils, Mirrors |

**Tước hiệu đi với tên người giữ nguyên:** Mr → ông, Mrs → bà, Miss → cô, Madame → bà,
Doctor → bác sĩ, Captain X → thuyền trưởng X (viết thường trong câu kể, hoa ở đầu câu và khi hô gọi);
Lord → Huân tước, Lady → Phu nhân, Sir (hiệp sĩ) → Ngài, King/Queen → Vua/Nữ hoàng
(chỉ viết hoa chữ đầu của tước hiệu: "Huân tước X", "Nữ hoàng X" – tước hiệu đứng trước tên người là danh xưng,
không phải tên dịch nghĩa, nên không áp luật viết hoa mọi âm tiết ở 4.3; chữ các bậc DANHXUNG cũng vậy). Lý do: theo lệ dịch tiểu thuyết Anh sang tiếng Việt, người đọc quen.

### 4.2 Khi nào dịch nghĩa địa danh và tên mô tả

Dịch nghĩa khi **cả hai** đúng:

1. Người đọc tiếng Anh hiểu ngay nghĩa của tên, và nghĩa đó góp vào không khí hay gợi ý về nơi chốn;
2. Bản Việt ngắn, nghe tự nhiên khi gọi tên. Địa danh nên gói trong bốn âm tiết. Tên quality theo giới hạn ở mục 6.

Không đạt điều kiện nào → giữ nguyên. Từ ghép bịa nghĩa mờ (kiểu một từ tiếng Anh hiếm hoặc giả Latin)
→ giữ nguyên. Trường hợp nước đôi: chọn giữ nguyên, ghi `TERM?` để điều phối quyết.

> Ví dụ tự đặt: "Gallows Reef" → "Rạn Giá Treo" (nghĩa rõ, ngắn, có không khí: dịch).
> "Quillmarrow" (từ ghép bịa, nghĩa mờ) → giữ "Quillmarrow".

### 4.3 Viết hoa, sở hữu cách, số nhiều

- **Viết hoa:** tên dịch nghĩa viết hoa chữ cái đầu **mỗi âm tiết của từ chính** (danh, động, tính, số từ);
  hư từ (của, và, với, những, các, ở, nơi, cho) viết thường, trừ khi đứng đầu tên.
  **"bị", "được" trong tên tính là từ chính, viết hoa** ("Bác Sĩ Bị Ám"): trong tên chúng mang nghĩa, và viết thường
  giữa tên trông như lỗi gõ. Ví dụ hư từ: "Ân Huệ Miễn Cưỡng của Quan Cảng".
  Danh từ chung là một phần của tên thì viết hoa ("Đảo Mèo"); đứng một mình làm danh từ thường thì viết thường
  ("hòn đảo"). Gạch nối tiếng Anh bỏ ở bản dịch nghĩa ("Thi Sĩ Hải Tặc"), giữ trong tên giữ nguyên.
- **Sở hữu cách trong tên** "X's Y": Y dịch trước, X sau, **không thêm "của"**.
  X là tên người → giữ X ("Morley's Landing" → "Bến Morley"); X là danh từ thường → dịch cả
  ("Widow's Lantern" → "Đèn Quả Phụ"). Tên được glossary giữ nguyên thì giữ **cả cụm**, kể cả `'s`;
  không bao giờ dịch một nửa.
- **Sở hữu cách trong câu** "Penstock's ledger" → "sổ cái của Penstock" hoặc "sổ cái Penstock" (bỏ "của" khi rõ nghĩa).
- **Số nhiều:** tiếng Việt không đổi dạng tên. "Snuffers", "the Drownies" → tên + lượng từ theo sắc thái:
  trung tính **những/các**, khinh miệt **bọn/lũ**, không cần lượng từ khi câu đã rõ số nhiều.
  Glossary ghi dạng số ít; `terms_in` tự nhận thêm đuôi `s`/`'s`. **Số nhiều bất quy tắc** (Clay Man / Clay Men,
  dạng `-ies`...) không được nhận tự động: glossary ghi riêng từng dạng thực sự xuất hiện trong game, cùng một bản Việt.
- **Tên chỉ dân, tính từ chỉ nơi chốn:** "Londoner" → "dân London"; "Iremi craft" → "đồ thủ công Irem";
  "Khanate envoy" → "sứ giả Hãn Quốc".
- **Dạng rút gọn:** gốc gọi tắt (the Isle, the Port, Hands) thì dùng dạng tắt Việt glossary ghi kèm
  (thường là phần chung hoặc từ khoá: "Đảo", "Cảng"); chưa có thì ghi `TERM?`.

### 4.4 Tên trùng từ thường (Iron, Hearts, Pages, Veils, Mirrors và tương tự)

- **Khi là tên chỉ số, quality hoặc thực thể** – nhận ra nhờ gốc viết hoa giữa câu và ngữ cảnh: tăng/giảm,
  kiểm tra kỹ năng, sĩ quan tăng chỉ số, ngoặc cơ chế `[...]`, tên lựa chọn "Increase your X" – dùng **đúng**
  bản glossary, viết hoa chữ đầu, không biến tấu, không thêm "điểm"/"chỉ số" nếu câu không cần.
- **Khi là nghĩa thường** (thanh sắt, trái tim, trang sách, tấm mạng che, tấm gương) → dịch tự nhiên, viết thường.
- Năm chỉ số dịch **giữ hình ảnh** (kim loại, gương, mạng che, trang sách, trái tim), không đổi thành tên kỹ năng
  mô tả kiểu "Sức Mạnh", "Quan Sát". Lý do: game dùng chính hình ảnh ấy trong văn, và mô tả quality đã giải thích nghĩa.
  Mỗi tên 1–2 âm tiết.
- Câu cố ý nối hai nghĩa (nghĩa chỉ số và nghĩa thường) → mục 8.
- `check` chỉ cảnh báo `GLOSSARY_MISS` (warn) với các từ này; reviewer xét theo ngữ cảnh, không sửa máy móc.
- **Cho người soạn glossary:** cột `ghi_chu` của các từ này ghi "chỉ áp khi là tên chỉ số" (hoặc "khi là tên thực thể").
  Không bao giờ đưa từ thường (sắt, tim, gương, trang, mạng che...) vào cột `cam`: `FORBIDDEN_TERM` là lỗi `error`
  và so khớp không phân biệt hoa thường, nên sẽ chặn cả câu dùng nghĩa thường.

> EN (tự viết): [The Bosun increases Iron.] / He bends the iron bar with a grunt.
> VI: [Thủy thủ trưởng tăng ‹Iron›.] / Gã rên một tiếng, bẻ cong thanh sắt.
> (‹Iron› là bản glossary, viết hoa; "thanh sắt" là nghĩa thường, viết thường.)

### 4.5 Tên quality phải duy nhất

Game tra quality theo tên, tên trùng sẽ lỗi. Tên quality dịch không được trùng tên dịch hay tên gốc của quality khác
(`check` báo `DUP_QUALITY_NAME`, `QUALITY_NAME_COLLISION`). Không đưa `[`, `]` hay khoảng trắng đầu/cuối vào tên.
Trường hợp gốc đã có tên trùng, glossary ghi cách phân biệt.

## 5. Từ cố ý viết lệch (`zee`, `zailor`, `zubmarine`)

Bản gốc viết "zee" thay "sea", "zailor" thay "sailor", "zubmarine" thay "submarine" và các từ ghép
(zee-beast, zeewater, zailing, zeeworthy...). Đọc lên vẫn như từ thường; cái lạ nằm ở mặt chữ.

**Quy ước chung**

- **Unterzee giữ nguyên** "Unterzee" (tên riêng, khoảng 126 lần): tên bịa mang dáng ngoại, giữ luôn nét lạ chữ z
  ở mọi phương án dưới đây (ngoại lệ của mục 4.1 bước 8). Tên DLC Zubmariner và tên quality có chữ z theo glossary.
- Các dạng hiếm cố ý chèn z vào từ khác – `zzoup` (22 lần), `ztory` (13), `ztories` (10), `zzouls` (4) – là trò đùa
  riêng của một nhân vật hay món đồ: xử lý như chơi chữ ở mục 8, chèn z vào từ Việt tương ứng nếu vẫn đọc ra
  (zzoup: "xúp" → "zzúp"; ztory/ztories: "chuyện" → "zhuyện", số nhiều không đổi dạng, Zee-Ztory → "Zhuyện Biển"
  theo PA đang áp; zouls/zzouls: "linh hồn" → "linh zồn"/"linh zzồn"), ghi `CHOI-CHU`;
  các cách chơi chữ hiếm này là ngoại lệ của quy tắc chính tả ở mục 1. Xem từng dạng trong nhóm PA-Z của glossary, kể cả zider, zong và zonar (máy zò âm).

**PA-Z – chờ chốt ở G2**

> EN (tự viết): Every zailor knows the zee keeps what it takes. Even a zubmarine comes back lighter.

- **PA1 – dịch thường (khuyên):** zee → biển, zailor → thủy thủ, zubmarine → tàu ngầm; từ ghép theo nghĩa
  (zee-beast → thủy quái, quái vật biển; zeewater → nước biển).
  "Thủy thủ nào cũng biết: thứ gì biển đã nuốt thì biển giữ. Đến tàu ngầm trở về cũng nhẹ đi."
  Ưu: tự nhiên, dịch đều tay. Nhược: mất nét lạ ở mặt chữ.
- **PA2 – giữ "Zee" làm tên riêng của biển ngầm:** zee → Zee (biển Zee, ra Zee, quái vật Zee);
  zailor và zubmarine vẫn dịch thường.
  "Thủy thủ nào cũng biết: thứ gì Zee đã nuốt thì Zee giữ. Đến tàu ngầm trở về cũng nhẹ đi."
  Ưu: còn dấu vết chữ z. Nhược: một từ tiếng Anh lặp gần nghìn lần trông như chưa dịch,
  và chỉ giữ được một trong ba từ.
- **PA3 – giữ chất lạ bằng bộ từ riêng cho cả ba:** zee → **bể** (từ văn chương cổ chỉ biển: ra bể, giữa bể,
  nước bể, rong bể, đáy bể, quái vật bể), zailor → **dân đi bể**, zubmarine → **tàu lặn**; "sea" thường
  (biển Mặt Đất, nghĩa chung) vẫn là "biển".
  "Dân đi bể nào cũng biết: thứ gì bể đã nuốt thì bể giữ. Đến tàu lặn trở về cũng nhẹ đi."
  Ưu: cả ba từ đều có dấu riêng, đọc vẫn ra, hơi cổ và lạ tai, tách được biển ngầm khỏi biển thường như bản gốc;
  "bể" ghép được vào mọi chỗ "biển" đứng (danh từ, sau giới từ, trong từ ghép), không phải xoay câu.
  Nhược: lạ ở chữ dùng chứ không ở mặt chữ, nên không phải cùng một trò đùa; "bể" còn nghĩa "bể chứa" và "vỡ"
  (miền Nam), ngữ cảnh thường gỡ được nhưng thỉnh thoảng phải đặt câu tránh nước đôi; "dân đi bể" là cụm đặt ra,
  lặp gần 500 lần có thể nghe gượng; khác biệt "tàu lặn"/"tàu ngầm" mờ với người đọc.
  (Đã cân nhắc "khơi" thay "bể": "khơi" chỉ đứng tốt sau động từ "ra khơi", ghép kém – "nước khơi", "quái vật khơi"
  nghe sai – nên loại.)
- (Đã loại: viết lệch chính tả tiếng Việt như "ziển", "thủy zủ" – trông như lỗi gõ hoặc chữ teen.)

**Khuyên PA1:** trò đùa ở tiếng Anh sống nhờ "zee" đọc giống "sea"; tiếng Việt không có cặp tương đương mà không
trông như lỗi chính tả hay chữ teen, làm hỏng giọng gothic. Nét lạ chữ z được giữ qua tên riêng Unterzee (đã chốt
giữ nguyên) và các dạng hiếm. PA3 là lựa chọn thứ hai nếu người dùng muốn giữ chất lạ ở cả ba từ.
Nếu chọn PA1, glossary có thể ghi "biển Zee" vào cột `cam`.

## 6. Chữ giao diện và lựa chọn

| Trường | Quy tắc | Giới hạn |
|---|---|---|
| `Name` của branch (nút lựa chọn) | Câu ngắn, **mở đầu bằng động từ**, lược chủ ngữ, không "bạn"; không thêm dấu chấm cuối khi gốc không có, giữ `!`, `?`, `...` cuối như gốc. Gốc là cụm danh từ hay tiêu đề cố ý (tên nơi, tiêu đề một mục) thì giữ dạng cụm danh từ. Gốc là lời thoại trong ngoặc kép thì giữ ngoặc kép, dịch như lời thoại (không ép mở đầu bằng động từ) | hướng dẫn mềm: không dài hơn gốc quá 30% (`check` không kiểm) |
| `Description` của branch | Câu gợi ý trước khi chọn; giữ nguyên điều kiện và hệ quả, kể cả phần trong `[...]` | – |
| `Name` của event | Tiêu đề ngắn, cụm danh từ hoặc câu cảm thán như gốc; gốc có ngoặc kép thì giữ | – |
| `Teaser` | Dòng mồi của event, thường là đoạn mở của `Description`. Viết lại cho gọn, giữ cái móc câu; gốc kết `...` thì giữ `...` | **≤ 70 ký tự** (game cắt ở 70; `check` chỉ cảnh báo `TEASER_LONG`, mức warn; 1.943/5.633 teaser gốc đã dài hơn 70) |
| `Name` của quality: (a) 63 quality code dùng trực tiếp, (b) quality có tên gốc ≤ 24 ký tự | Cụm danh từ, viết hoa như tên riêng (mục 4.3, đề xuất VIETHOA-Q), duy nhất | **≤ 24 ký tự, bắt buộc** |
| `Name` của quality khác (tên gốc > 24 ký tự) | Như trên | **không dài hơn tên gốc**, cố gắng ngắn hơn |
| `LevelDescriptionText`, `ChangeDescriptionText` | Dạng `N\|chữ~N\|chữ`: giữ số, `\|`, `~`, thứ tự và khoảng trắng lạ đúng như gốc, chỉ dịch phần chữ | `check` báo `LEVEL_FORMAT` |
| Ghi chú cơ chế `[...]` | Văn hướng dẫn rõ, dùng "bạn", tên chỉ số theo glossary, giữ đúng con số | – |
| Tutorials, chữ giao diện | Ngắn, mệnh lệnh nhẹ ("Bấm", "Rê chuột lên") | – |

- Độ dài tính theo số ký tự Unicode đã chuẩn hoá NFC, kể cả khoảng trắng và dấu câu. Với Teaser có token:
  `check` đếm chuỗi thô, tính cả chữ của token như đang viết (`[q:...]` tiếng Anh); game hiện tên Việt thay vào.
  Giữ cả hai cách đếm ≤ 70.
- 63 quality code dùng trực tiếp nằm ở `work/terms/well-known-ids.tsv` (khao-sat.md ghi 65, số đúng là 63).
  Quality nào thực sự hiện ở thanh bên sẽ xác nhận ở plan 04; cho tới khi đó áp đúng bảng trên.
- Tên quality dạng "Nơi chốn: Tiêu đề" giữ cấu trúc có dấu hai chấm.
- Cả trường giữ nguyên như gốc (ví dụ nút chỉ là một tên riêng giữ nguyên) → ghi `GIU-NGUYEN` vào `note`.

**Ví dụ**

> Nút (EN tự viết: "Offer the stranger a cigar") → "Mời người lạ một điếu xì gà".
> Tránh: "Bạn mời người lạ hút xì gà." (có chủ ngữ, nghe như câu kể)

> Teaser: "Gã thủy thủ già cứ nhìn chằm chằm vào ngọn đèn mũi tàu, môi mấp máy như đang đếm thứ gì đó mà chỉ gã thấy..." (108 ký tự, bị cắt)
> → "Gã thủy thủ già nhìn ngọn đèn mũi tàu, môi mấp máy đếm gì đó..." (63 ký tự)

> Quality (tự đặt, nghĩa "sự nể mặt miễn cưỡng của quan cảng"): "Ân Huệ Miễn Cưỡng của Quan Cảng" (31, quá dài) → "Quan Cảng Nể Mặt" (16).

## 7. Dấu câu và định dạng

**Dấu câu**

- **Nháy thẳng** như bản gốc: lời thoại trong `"..."`, trích lồng trong `'...'`. Không đổi sang nháy cong,
  không đổi sang lối gạch đầu dòng hội thoại kiểu sách Việt. Lý do: font game có sẵn nháy thẳng, và lời thoại
  hay xen giữa câu kể.
- **Gạch ngang:** gốc dùng ` - ` (gạch nối có khoảng trắng hai bên) làm gạch ngang → giữ đúng ` - `;
  vài chỗ hiếm có `—`, `–`, `--` thì giữ đúng ký tự gốc.
- **Ba chấm** viết `...` (ba dấu chấm), không dùng ký tự `…`.
- **Số:** chữ số Ả Rập trong gốc giữ là chữ số; số viết bằng chữ trong gốc dịch thành chữ Việt
  ("one thousand" → "một nghìn"). Không thêm dấu phân cách nghìn khi gốc không có.
- Không đặt khoảng trắng trước `! ? : ;`. Sau dấu hai chấm viết thường, trừ tên riêng và lời thoại trích nguyên.
- Gốc viết HOA cả câu (bia đá, tiếng thét, lời thực thể) → bản dịch viết HOA tương ứng.

**Định dạng kỹ thuật – giữ chính xác** (rubric "Kỹ thuật"; sai là lỗi `error`)

- **Token** `[q:...]`, `[qb:...]`, `[d:...]`: chép **nguyên từng ký tự**, kể cả tên tiếng Anh bên trong;
  không dịch phần trong token. `build` tự viết lại token theo bảng tên quality. Viết câu sao cho đọc trôi khi
  token được thay bằng tên Việt (hoặc bằng chữ của bậc, với `[q:Addressed as]`, mục 3).
- **Thẻ** `<i>...</i>`, `<major ...>`, `<minor ...>`: giữ đủ số lượng như gốc, kể cả thẻ lẻ hay viết hoa lạ trong gốc
  (không tự "sửa"); `<i>` bọc quanh phần tiếng Việt tương ứng với phần được nhấn ở gốc.
- **Xuống dòng** `\r\n`: giữ đúng số lượng và vị trí (cùng số đoạn, đoạn trống ở cùng chỗ); thơ giữ đúng số dòng.
- **Placeholder** `{...}` nếu có: giữ nguyên.
- Khoảng trắng thừa, ký tự tab ở cuối trường giữ như gốc nếu nằm trong dạng `N|chữ~N|chữ`.

> EN (tự viết): "Not <i>that</i> door, [q:Addressed as]." She hesitates - then laughs...
> VI: "Không phải cánh cửa <i>đó</i>, [q:Addressed as]." Cô ta ngập ngừng - rồi bật cười...

## 8. Chơi chữ, thơ, câu đố

**Quy tắc**

- **Ưu tiên giữ hiệu ứng** (cười, rợn, bất ngờ) hơn giữ nghĩa đen. Tìm cơ chế của câu gốc (đồng âm, hai nghĩa,
  vần, đếm chữ cái, chữ đầu dòng) rồi dựng lại bằng chất liệu tiếng Việt.
- Đổi nghĩa để giữ hiệu ứng thì nghĩa mới phải vẫn khớp cốt truyện và mọi nhánh lựa chọn; ghi `note` (mục 10).
- **Câu đố:** dịch câu đố cùng **mọi** lựa chọn đáp án và kết quả trong một lượt. Đáp án đúng phải còn đúng
  trong tiếng Việt. Câu đố dựa vào chữ cái tiếng Anh (đảo chữ, đếm chữ, chữ đầu dòng) → dựng lại theo chữ Việt;
  không dựng được thì đổi gợi ý cho khớp đáp án đã dịch, không giữ chữ tiếng Anh.
- **Thơ, bài hát:** giữ số dòng và chỗ xuống dòng; có vần (vần chân hoặc vần lưng), nhịp đều. Ưu tiên thơ tự do
  có vần hoặc thơ 7–8 chữ; chỉ dùng lục bát khi bài gốc là bài hát dân gian, vì lục bát kéo giọng về làng quê Việt.
- **Chính tả cổ cố ý** (chỉ bia khắc, văn bản xưa viết kiểu cổ): dùng từ và lối hành văn cổ ("chớ", "bèn",
  "đặng", "vậy thay", "kẻ nào") ở mức vừa đủ nhận ra. Không dùng cho giọng nói của nhân vật đang sống
  (khi đó áp luật cấm chính tả phương ngữ ở mục 1).
- **Tật nói** (nói ngọng, nói lắp, nói líu): chọn một dấu hiệu nhẹ, nhất quán theo nhân vật và ghi `XUNG-HO`.
  Không dùng lỗi chính tả gắn với vùng miền (l/n, s/x, tr/ch). Nói đớt dùng "th" thay "s"/"x"; nói lắp lặp âm đầu.
- Tên riêng chơi chữ → mục 4 (bước 2, 3, 6).

**Ví dụ**

> Hai nghĩa (EN tự viết: "The cook's stew has a certain bite. So, alarmingly, does the cook.")
> VI: "Món hầm của đầu bếp có vị khá gắt. Đáng lo hơn, tính đầu bếp cũng gắt."
> note: `CHOI-CHU: gốc chơi hai nghĩa của 'bite' (vị cay / cắn người) → đổi sang 'gắt' (vị gắt / tính gắt)`

> Câu đố (đáp án: dòng sông; gốc tự đặt chơi chữ "mouth"/"run", tiếng Việt không có "miệng sông")
> VI: "Ta có cửa mà chẳng có tường, / Ta chạy hoài mà chẳng có chân. / Ta là gì?" (thơ tự do, không lục bát)
> note: `CHOI-CHU: đổi gợi ý 'mouth' → 'cửa (sông)', 'run' → 'chạy'; đáp án giữ nguyên`

> Nói đớt: "Sự thay đổi vẫn còn." → "Thự thay đổi vẫn còn."

## 9. Danh sách tránh

Reviewer trừ điểm "Tự nhiên" khi gặp các lỗi sau.

| Tránh | Ví dụ sai | Sửa |
|---|---|---|
| "một cách + tính từ" | Hắn mỉm cười một cách lạnh lùng. | Hắn cười nhạt. |
| Bị động "được/bị" không cần | Con tàu được neo bởi thủy thủ. | Thủy thủ neo tàu lại. |
| Chuỗi "của" lặp | Chìa khoá của cánh cửa của căn hầm của ông ta. | Chìa khoá cửa hầm nhà ông ta. |
| "Anh ấy/Cô ấy" thừa, đại từ lặp | Cô ấy cầm ly. Cô ấy uống. Cô ấy cười. | Cô ta cầm ly, uống cạn, rồi cười. |
| Dịch sát thành ngữ tiếng Anh | Trời mưa như chó với mèo. / Đó là một miếng bánh. | Trời mưa như trút. / Dễ như trở bàn tay. |
| Dấu thời "đã/đang/sẽ" dày đặc | Bạn đã đi đến bến và đã thấy một con tàu đang neo. | Bạn ra bến, thấy một con tàu đang neo. |
| Mệnh đề quan hệ dịch sát "cái mà, người mà" | Con cá mà bạn đã bắt thì đang nhìn bạn. | Con cá bạn vừa bắt đang nhìn bạn. |
| "Có thể" cho mọi "can" | Bạn có thể nghe thấy tiếng hát. | Văng vẳng tiếng hát. |
| Từ hành chính | Bạn tiến hành kiểm tra khoang hàng. | Bạn xuống xem khoang hàng. |
| Thán từ dịch sát | "Ồ, thật vậy sao?" | "Thật thế à?" |
| "Những/các" thừa | Những thủy thủ của bạn mệt mỏi. | Thủy thủ mệt lả. |
| Mở đầu câu bằng "Tuy nhiên", "Ngoài ra" liên tục | Tuy nhiên, biển lặng. Tuy nhiên, có gì đó sai. | Biển lặng. Nhưng có gì đó không ổn. |

## 10. Ghi chú dịch (`note`) và thuật ngữ mới

- Trường `note` ghi bằng tiếng Việt, ngắn; nhiều ý cách nhau bằng `; `. Mỗi ý mở đầu bằng một dấu:
  - `TERM? en => vi` – thuật ngữ chưa có trong glossary `approved`, dùng tạm bản đề xuất (quy-trinh.md mục 1).
    Một thuật ngữ một dấu. Ví dụ: `TERM? Gallows Reef => Rạn Giá Treo`.
  - `CHOI-CHU: ...` – chơi chữ, thơ, câu đố không giữ được nguyên: nêu cơ chế gốc và cách đã xử lý (mục 8).
  - `XUNG-HO: ...` – quyết định xưng hô hoặc tật nói của một nhân vật (mục 3).
  - `GIU-NGUYEN` – cả trường cố ý giống hệt gốc (`check` bỏ qua `UNTRANSLATED`).
- Bản quyền: `note` chỉ được trích **thuật ngữ ngắn**; không chép câu hay đoạn tiếng Anh vào `note`
  (quy-trinh.md mục 6). Mô tả câu gốc bằng lời của mình.
- Không ghi tên công cụ hay AI nào vào `note`.

## 11. Checklist cho reviewer

Dùng kèm rubric quy-trinh.md mục 4.

- [ ] Giọng: không hiện đại hoá, không thổi phồng rùng rợn, câu đùa giữ giọng tỉnh (mục 1).
- [ ] "you" theo phương án đang áp; thuyền trưởng không bị gán giới tính ở đâu (mục 2, 3).
- [ ] Xưng hô đúng bảng cặp vai và đúng `XUNG-HO` đã ghi của nhân vật; token `[q:Addressed as]` chỉ ở vị trí hô gọi (mục 3).
- [ ] Ngôi thứ ba nhất quán trong batch; không "anh ấy/cô ấy" (mục 3, 9).
- [ ] Tên riêng đúng glossary; tên mới theo thủ tục 4.1 và có `TERM?`; viết hoa, sở hữu cách, số nhiều đúng 4.3.
- [ ] Iron/Hearts/Pages/Veils/Mirrors: bản glossary khi là chỉ số, nghĩa thường khi không phải (4.4).
- [ ] zee/zailor/zubmarine theo phương án đang áp (mục 5).
- [ ] Nút lựa chọn mở đầu bằng động từ (trừ ngoại lệ); Teaser ≤ 70; tên quality duy nhất và đúng giới hạn từng nhóm ở mục 6.
- [ ] Nháy thẳng, ` - `, `...`, số như gốc; token, thẻ, `\r\n`, dạng `N|chữ~N|chữ` giữ chính xác (mục 7).
- [ ] Chơi chữ, thơ, câu đố giữ hiệu ứng; câu đố khớp đáp án ở mọi nhánh; đổi nghĩa có `CHOI-CHU` (mục 8).
- [ ] Không lỗi trong danh sách tránh (mục 9).
- [ ] `note` đúng dấu, không chứa câu tiếng Anh dài (mục 10).
