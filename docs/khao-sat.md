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
`Name`, `Description`, `LevelDescriptionText`, `ChangeDescriptionText` (qualities).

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

`AvailableStorylet` hiển thị `theEvent.TeaserMax(70)`: dùng trường `Teaser` có sẵn, cắt còn 70 ký tự.
Dịch thẳng trường `Teaser`. (`TeaserMax` nằm trong `Failbetter.Core.dll`, chưa đọc code.)

## 5. Font

- Giao diện dùng uGUI `Text` với font kiểu cũ (`Font`), không dùng TextMeshPro, không nạp font lúc chạy.
- Font gắn sẵn trong prefab ở `resources.assets`:
  - Droid Serif (thường, đậm, nghiêng, đậm nghiêng): ~207 glyph, **thiếu 58/77** ký tự tiếng Việt thử nghiệm.
  - Trajan Pro (5 biến thể: native, small, large, MapSmall, MapLarge): 416 glyph, **thiếu 54/77**.
- Hướng xử lý: thay `m_FontData` bằng font có tiếng Việt (ví dụ Noto Serif thay Droid Serif), vá lại sau mỗi bản cập nhật game.

## 6. Chữ giao diện

- Chữ tĩnh trong prefab: 143 chuỗi, ~344 từ.
- Chữ viết cứng trong code: game không có hệ thống bản địa hoá. Khoảng 62 chỗ gán chữ trực tiếp,
  cộng chuỗi ghép như `"Hold" + giá trị`, `"Detailed Information"`, các thông báo lỗi.
- Hướng xử lý: BepInEx 5 + XUnity.AutoTranslator (có dịch theo regex), hoặc plugin Harmony riêng.

## 7. Lưu ý khác

- `FileHelper.FormatFilename` chỉ giữ `[a-zA-Z0-9]` khi tạo tên file save, nên tên thuyền trưởng có dấu bị lược dấu trong tên file.
- Chưa có bản Việt hoá nào trước đây (tìm kiếm không thấy).

## 8. Chưa kiểm chứng

- `Failbetter.Core.dll` chưa dịch ngược: cách tra `[q:Tên]` theo tên, `TeaserMax`, `FormatStoryletText` mới chỉ suy ra từ chuỗi và tên hàm.
- BepInEx 5 trên Unity 6000.3.
- Unity có tự lấy font hệ thống khi font thiếu ký tự hay không.

## Nguồn tham khảo

- Failbetter: [Modding Sunless Sea – a demo](https://www.failbettergames.com/news/modding-sunless-sea-a-demo)
- Failbetter forum: [Some modding-related questions](https://community.failbettergames.com/t/some-modding-related-questions/17411)
- SDLS wiki: [Reference](https://gh.r-mj.com/MagicJinn/SDLS/wiki/Reference)
