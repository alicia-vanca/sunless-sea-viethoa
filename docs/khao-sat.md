# Khảo sát kỹ thuật

Ngày khảo sát: 2026-12-19. Phiên bản game: *Sunless Sea: Zubmariner* v3.0.0.31, Unity 6000.3.2f1, scripting backend Mono.

Nguồn bằng chứng: file JSON game giải nén ra, file Unity (`resources.assets`, `level*`),
chuỗi trong `Sunless.Game.dll` và `Failbetter.Core.dll`, và mã dịch ngược của `Sunless.Game.dll`
(chỉ lưu cục bộ, không đưa vào repo).

## 1. Dữ liệu nội dung

Nội dung truyện được nhúng trong game dưới dạng TextAsset `Resources/SunlessSetupData/...`.
Lúc chạy, game chép ra `%USERPROFILE%\AppData\LocalLow\Failbetter Games\Sunless Sea\`:

| Thư mục | File |
|---|---|
| `entities/` | `events.json` (~19 MB), `qualities.json`, `areas.json`, `personas.json`, `exchanges.json` |
| `encyclopaedia/` | `Tutorials.json`, `CombatAttacks.json`, `CombatItems.json`, `SpawnedEntities.json`, `Associations.json`, `Flavours.json` |
| `geography/` | `Tiles.json`, `TileRules.json`, `TileSets.json` |
| `constants/` | không có chữ cần dịch |

### Khối lượng chữ (đã bỏ chuỗi trùng)

| File | Số từ | Số chuỗi |
|---|---|---|
| `events.json` | ~428.000 | 21.117 |
| `qualities.json` | ~28.000 | 2.312 |
| Các file còn lại | ~4.500 | ~1.350 |
| **Tổng** | **~460.000** | **~24.800** |

Trường chữ chính: `Name`, `Description`, `Teaser` (events);
`Name`, `Description`, `LevelDescriptionText`, `ChangeDescriptionText`, `AvailableAt` (qualities).
`AvailableAt` là dòng chú thích nghiêng ở cuối tooltip điều kiện.
`HumanName` (SpawnedEntities, Tiles) là tên tàu, quái và vùng biển, hiện khi phát hiện và khi giao chiến.
`MoveMessage` (areas) hiện ở trang kết quả khi đổi vùng. `Tooltip` (Associations) là gợi ý di sản và lời hành khách không vứt được.

### Định dạng phải giữ nguyên

- Thẻ `<i>…</i>` (~600 chỗ), một ít `<major>`/`<minor>`.
- Xuống dòng `\r\n`.
- Token `[q:Tên quality]`, `[qb:Tên quality]`, `[d:…]`. Regex trong `Failbetter.Core.dll`: `\[(qb?):([^\]]+)\]`.

## 2. Cơ chế nạp dữ liệu và addon (đã xác nhận bằng mã dịch ngược)

- `BaseRepository.EnsureCopiedFromDll`: chỉ chép JSON gốc ra `LocalLow` **khi file chưa tồn tại**.
- `ConfigurationHelper.CheckVersionAndGetConfig`: khi `VersionNumber` trong `config.json` khác phiên bản game
  (tức là sau khi game cập nhật), game gọi `ForceRepositoryDLLCopy` và **ghi đè toàn bộ** JSON gốc.
  Thư mục `addon/` không bị đụng tới.
- `BaseCollectionRepository.Load`: với mỗi thư mục con trong `addon/`, đọc `addon/<tên>/<thư mục>/<file>.json`
  rồi đặt danh sách của addon **lên trước** danh sách hiện có (`first.Union(list)`).
- `Populate` giữ bản **đầu tiên** gặp theo khoá, nên **addon thắng** và **thay cả object**, không gộp theo từng trường.
  - Repo kiểu SN (events, qualities, areas, personas, exchanges): khoá là `Id`.
  - Repo kiểu S3 (Tiles, TileRules, TileSets, CombatAttacks, CombatItems, SpawnedEntities, Flavours, Associations, Tutorials): khoá là `Name`.
- `EventRepository.Load`: chỉ event gốc (root) nằm trong danh sách; event con được thêm từ `ChildBranches` của root đã giữ lại.
  Vì vậy file addon phải chứa **nguyên event gốc**, kể cả mọi nhánh và event con.
- Nhiều thư mục addon: thư mục được đọc sau thắng (thứ tự `DirectoryInfo.GetDirectories`, thường theo chữ cái).
  Đặt tên `zz_VietHoa` để bản dịch thắng; đổi lại, bản dịch sẽ đè thay đổi của mod khác ở cùng event.

## 3. Tra cứu theo tên

- 65 quality mà code dùng trực tiếp (`WellKnownQualityProvider`: Fuel, Hull, Terror, Supplies, Crew…) được gọi **theo Id**: dịch tên an toàn.
- Tra theo tên trong `Sunless.Game.dll`: `QEffectOnEnter/OnExit/OverTime` (trường `QualityName` trong dữ liệu vùng biển),
  và vài chỗ chỉ chạy ở chế độ editor (`NavigationProvider`).
- `GetByName` dùng `SingleOrDefault`: tên quality phải **duy nhất**, nếu trùng sẽ lỗi. Bản tiếng Anh đã có 1 tên trùng: `Gant Pole: The Fading Haruspex` (2 quality).
- Token `[q:Tên]`, `[qb:Tên]` xuất hiện trong:
  - trường logic `ChangeByAdvanced`, `SetToExactlyAdvanced`, `MinAdvanced`, `MaxAdvanced`, `DifficultyAdvanced`: ~394 chỗ;
  - trường chữ `Description`, `Teaser`, `Name`: ~240 chỗ.
- Repo S3: `Name` phần lớn là mã nội bộ (`ForwardSalvo`, `CivilisedMenace`), **không được dịch**.
  Ngoại lệ: `TutorialRepository.GetById` lấy bản đầu tiên theo Id, mà bản addon nằm đầu, nên dịch tiêu đề tutorial vẫn chạy.

## 4. Teaser

`AvailableStorylet` hiển thị `theEvent.TeaserMax(70)`. Quan sát trong game bản 3.0.0.31: dòng này lấy từ đầu
`Description`, dừng ở dấu chấm đầu tiên hoặc ở 70 ký tự rồi thêm `...`; trường `Teaser` không hiện ở đây.
Vì vậy `Description` không nên mở đầu bằng chữ viết tắt có dấu chấm: câu mở "M. Demeaux…" chỉ còn "M...".
Trường `Teaser` vẫn được dịch cho khớp. (`TeaserMax` nằm trong `Failbetter.Core.dll`, chưa đọc code.)

**Tiêu đề sót ở thẻ Cửa Hàng.** Lỗi có sẵn của game: khi cảng không có cửa hàng, `ExchangeProvider.DisplayExchange`
chỉ đổi tiêu đề trang phải, nên tiêu đề trang trái của thẻ vừa xem còn lại. Plugin ẩn tiêu đề đó ở `tools/ui/EmptyShop.cs`.

**Dòng thừa cuối tooltip.** Lỗi có sẵn của game: ở trang kết quả, `CoreMessage.StoreQualityInfo` ghép
`Name + "\n" + Description + "\n" + EnhancementsDescription`. Phần cuối thường trống nên khung thừa một dòng.
Plugin cắt khoảng trắng ở cuối chuỗi trong `tools/ui/TooltipEnd.cs`.

**Điều kiện bị trống sau "là:".** Lỗi có sẵn của game: `QualityRequirementWithoutLevelAsRange` chỉ liệt kê các mục
`LevelDescriptionText` bắt đầu trong khoảng mức yêu cầu, không có mục nào thì để trống. Dữ liệu 3.0.0.31 có 453 điều kiện
như vậy, thuộc 88 quality. `tools/ui/EmptyRequirement.cs` chỉ điền những câu đã duyệt trong `tools/ui/LevelText.cs`
(đủ cả 453 điều kiện).

## 5. Font

- Giao diện dùng uGUI `Text` với font kiểu cũ (`Font`), không dùng TextMeshPro, không nạp font lúc chạy.
- Font gắn sẵn trong prefab ở `resources.assets`:
  - Droid Serif (thường, đậm, nghiêng, đậm nghiêng): ~207 glyph, **thiếu 58/77** ký tự tiếng Việt thử nghiệm.
  - Trajan Pro (5 biến thể: native, small, large, MapSmall, MapLarge): 416 glyph, **thiếu 54/77**.
- Bản vá dùng Việt Font Kit bổ sung chữ vào bốn mặt Droid Serif và một mặt Trajan Pro Bold. Cả năm mục Trajan Pro dùng cùng dữ liệu gốc. Chỉ cập nhật `m_FontData` của chín đối tượng, giữ thông số từng cỡ chữ và phông liên kết.

## 6. Chữ giao diện

- Chữ tĩnh trong prefab: 143 chuỗi, ~344 từ.
- Chữ viết cứng trong code: game không có hệ thống bản địa hoá. Khoảng 62 chỗ gán chữ trực tiếp,
  cộng chuỗi ghép như `"Hold" + giá trị`, `"Detailed Information"`, các thông báo lỗi.
- Plugin Harmony dùng bảng dịch theo đường dẫn đối tượng khi uGUI đo và vẽ chữ. Xem mục 11.

## 7. Lưu ý khác

- `FileHelper.FormatFilename` chỉ giữ `[a-zA-Z0-9]` khi tạo tên file save, nên tên thuyền trưởng có dấu bị lược dấu trong tên file.
- Chưa có bản Việt hoá nào trước đây (tìm kiếm không thấy).

## 8. Chưa kiểm chứng

- `Failbetter.Core.dll` chưa dịch ngược: cách tra `[q:Tên]` theo tên, `TeaserMax`, `FormatStoryletText` mới chỉ suy ra từ chuỗi và tên hàm.
- Đã kiểm tra BepInEx 5 trên Unity 6000.3 ở mục 11.
- ~~Unity có tự lấy font hệ thống khi font thiếu ký tự hay không.~~ Có (xem mục 9).

## 9. Kết quả thử nghiệm trong game (2026-12-19)

Addon thử gồm 46 mục (`translations/poc/poc.jsonl`, ghi chú `POC`, sẽ dịch lại sau G2):
tutorial 1, quality Terror (102025) và Addressed as (102969), area Fallen London và Hunter's Keep,
event cảng Hunter's Keep (143373) và một phần event cảng London (141880).
Build ra 77 object; cài vào thư mục `addon`; chơi trên save có sẵn (đã sao lưu và khôi phục nguyên trạng sau thử).

| Câu hỏi | Kết quả |
|---|---|
| (a) Event đã dịch hiện đúng, lựa chọn chạy | **Đạt.** Bảng cảng Hunter's Keep hiện tiêu đề, mô tả, các lựa chọn tiếng Việt; bấm lựa chọn chạy bình thường, phần kết quả chưa dịch vẫn hiện tiếng Anh (event dịch dở không lỗi). |
| (b) Chữ có dấu khi chưa thay font | **Đọc được.** Unity tự lấy font hệ thống cho ký tự Droid Serif/Trajan Pro thiếu, nên dấu hiển thị đủ nhưng nét chữ có dấu hơi khác phần còn lại. Thay font vẫn nên làm để chữ đồng đều (plan 04), không còn là việc chặn. |
| (b) Tên quality đổi theo Id | **Đạt.** Thông báo thay đổi chỉ số hiện "… x Kinh Hãi". |
| (b) Thanh Terror bên trái | Tooltip "Terror: 0." là chữ viết cứng trong code, không lấy từ tên quality → thuộc plan 04. Khung câu "You now have … x …" cũng viết cứng. |
| (c) Token `[q:Danh xưng]` trong logic | **Chưa quan sát được trong game** (không gặp event dùng token trong lúc thử). Game nạp dữ liệu có 153 event đã viết lại token mà không lỗi; tính đúng của việc viết lại có test trên dữ liệu thật. Kiểm lại ở batch thử của plan 02. |
| (d) Tên area hiện ở đâu | Tên area **không** dùng cho nhãn hải đồ: hải đồ vẫn ghi "FALLEN LONDON", nhãn trên biển "Hunter's Keep", "Wolfstack Docks", "Low Barnet" vẫn tiếng Anh. Tiêu đề bảng cảng lấy từ `Name` của event cảng. Nhãn bản đồ đến từ dữ liệu khác (nhiều khả năng `Tiles.json`) → cần xác định ở plan 04 trước khi dịch nhóm geography. |
| (e) Save cũ | **Đạt.** Save tạo trước khi cài nạp bình thường. |
| (f) Gỡ addon | **Đạt.** Gỡ xong, game về tiếng Anh. |

Quyết định rút ra:
- Giữ hướng đổi tên quality kèm viết lại token (R6, R10, R12); xác nhận lại token trong game ở batch thử.
- Font: chuyển từ "bắt buộc trước khi phát hành thử" sang "cải thiện chất lượng" trong plan 04.
- Chưa dịch chuỗi `Name` lồng trong `Tiles.json` cho đến khi plan 04 xác định nhãn nào hiển thị.
- Bổ sung kiểm tra định dạng `LevelDescriptionText`/`ChangeDescriptionText` (`N|chữ~N|chữ`) vào `check` trước plan 03.
- Câu hỏi mở: save có lưu sẵn chữ (tên quality, event đang mở) hay không; nếu có, gỡ addon có thể để lại chữ Việt trong save. Kiểm ở G5.

## 10. Kiểm tra bản dịch đã duyệt

Bản thử gồm 34 hướng dẫn, 63 quality và hai cây sự kiện ở London. Công cụ đã áp dụng và đọc lại
đủ 391 mục trong 99 đối tượng. Đã đối chiếu 26 cảnh báo khớp thuật ngữ với ngữ cảnh, không có lỗi chặn.

| Hạng mục | Kết quả trên bản Steam v3.0.0.31 ở 1536 × 960 |
|---|---|
| Thẻ sĩ quan | Thuyền Phó, Pháo Thủ và Bác Sĩ đều nằm gọn một dòng dưới chân dung. |
| Hướng dẫn | Nhật ký hành trình và Sĩ quan trên tàu hiện đủ tiêu đề, nội dung và dấu tiếng Việt. Nhật ký và sổ hải trình nằm ở hai vị trí riêng. |
| Truyện | Đã mở cảng London, chọn vào Khu Phố Lãng Quên và xem kết quả Khu vườn nhung. |
| Dữ liệu người chơi | Chạy trên bản sao ở London. Sau khi thoát, cả năm tệp lưu và thiết lập gốc đều khớp SHA-256 với bản sao lưu. |

Cột sĩ quan dự bị còn hiện “Máy Trưởngs”. Khi dịch giao diện, cần kiểm tra hậu tố số nhiều
ở tiêu đề nhóm, các nút và thông báo ghép câu còn tiếng Anh. Lô thử không có câu dùng token
`[q:…]` hoặc `[qb:…]`. Cần xác nhận cách thay token trong game ở lô có các câu đó.

Cả ba lượt đã tải được nhân vật. Ở lượt cuối, trò chơi ghi nhận sự cố sau khi hệ thống nhập liệu
đã tắt. Dấu vết đầu tiên nằm trong `UIAutomationCore`. Chưa xác định nguyên nhân.

## 11. Kiểm tra plugin BepInEx

Trên bản sao Steam Windows 3.0.0.31, Unity 6000.3.2f1 chạy với `-batchmode -nographics`.
BepInEx 5.4.23.4 nạp VietHoa 2.0.0 với `resources.assets` nguyên gốc và thư mục addon trống.
Công cụ thử gọi bộ đọc và các repository của game trên bản sao dữ liệu, trước khi vào màn hình chơi.

| Phần kiểm tra | Kết quả |
|---|---|
| Nội dung | 22.684 mục được áp dụng. Đọc lại 14 tệp qua `FileHelper.ReadTextFile`. Các đối tượng thay đổi trong 10 tệp khớp addon cũ, 4 tệp khác giữ nguyên. |
| Dữ liệu sau khi nạp | Cả 10 repository đọc thành công. Game nhận 6.242 sự kiện tính cả nhánh con và 957 quality. |
| Giao diện | 200 quy tắc đang dùng. Nhãn lưu game hiện “Đang lưu” khi đo, cùng chiều rộng với chuỗi tiếng Việt nhập trực tiếp. Giá trị dưới `Text.text` vẫn là tiếng Anh. |
| Phông chữ | Nạp trực tiếp TTF theo đường dẫn thất bại. AssetBundle cung cấp đủ 9 phông có material và texture. Mỗi phông nhận đủ 134 ký tự tiếng Việt qua `HasCharacter`. |

Cần kiểm tra bằng mắt bố cục, dấu chồng và chữ trên bản đồ khi chơi. Còn 451 khoá giao diện
trong DLL chưa có phạm vi hiển thị xác định ở lần dựng này.

## Nguồn tham khảo

- Failbetter: [Modding Sunless Sea – a demo](https://www.failbettergames.com/news/modding-sunless-sea-a-demo)
- Failbetter forum: [Some modding-related questions](https://community.failbettergames.com/t/some-modding-related-questions/17411)
- SDLS wiki: [Reference](https://gh.r-mj.com/MagicJinn/SDLS/wiki/Reference)
