# Kế hoạch Việt hoá

Xem bằng chứng kỹ thuật ở [khao-sat.md](khao-sat.md). Vai trò, chọn model, cổng kiểm soát và rubric QA ở [quy-trinh.md](quy-trinh.md).

## Plan chi tiết

| Plan | Nội dung | Cổng |
|---|---|---|
| [01 – Công cụ](superpowers/plans/2026-12-19-01-cong-cu.md) | Trích, kiểm tra, đóng gói, cài addon; thử nghiệm trong game | G1 |
| [02 – Thuật ngữ và văn phong](superpowers/plans/2026-12-19-02-thuat-ngu-van-phong.md) | Glossary, van-phong.md, batch thử | G2 (người dùng duyệt) |
| [03 – Dịch nội dung](superpowers/plans/2026-12-19-03-dich-noi-dung.md) | Chia batch, gói ngữ cảnh, vòng dịch–review–chốt | G3, G4, G5 |
| [04 – Phông chữ và giao diện](superpowers/plans/2026-12-20-04-font-giao-dien.md) | Dịch nhãn, thông báo và kiểm tra kiểu chữ trong game | G5 |

Thứ tự: 01 → 02 → 03; plan 04 chạy song song với 03 sau khi có kết quả G1.

## Quyết định kiến trúc

Dự án dùng một [plugin BepInEx 5](../README.md#cơ-chế-plugin) cho cả ba phần của bản dịch.

1. **Truyện và dữ liệu** được thay trong bộ nhớ khi game đọc JSON. Plugin tìm từng câu
   theo `Id` đối tượng, tên trường và câu gốc rồi thay bằng câu trong `content.tsv`. Câu không khớp giữ nguyên tiếng Anh.
2. **Tên quality** đi kèm bảng ánh xạ Anh → Việt. Bộ dựng viết lại token `[q:…]` và `[qb:…]`
   trong cả trường logic lẫn trường chữ, giữ tên dùng để tra cứu và kiểm tra trùng tên.
3. **Repo S3** giữ nguyên `Name` làm định danh, trừ Tutorials.
4. **Phông chữ** được nạp từ `fonts.bundle` rồi gán cho các đối tượng uGUI Text khi kích hoạt hoặc đổi phông.
5. **Giao diện** dùng Harmony để dịch theo đường dẫn đối tượng lúc đo và vẽ chữ. Giá trị gốc của `Text.text` được giữ nguyên.

## Giai đoạn 0: thử nghiệm trong game (1–2 ngày)

- [x] Addon với 1 event đã dịch: hiện trong game, các nhánh và event con chạy bình thường. (khao-sat.md mục 9)
- [ ] Đã kiểm tra tên quality theo Id trong game. Cần quan sát một câu có token `[q:…]` sau khi đổi tên. Lô thử không chứa token này.
- [x] Đã xem tiêu đề và nội dung tiếng Việt của hai hướng dẫn Nhật ký hành trình và Sĩ quan trên tàu trong game.
- [x] Chữ tiếng Việt khi **chưa** thay font: Unity có lấy font hệ thống không. (Có; đọc được, nét chữ có dấu hơi khác.)
- [ ] Kiểm tra trực tiếp trong game các dấu chồng, tiêu đề, nội dung và bản đồ khi nạp phông từ AssetBundle.
- [x] BepInEx 5.4.23.4 nạp được plugin trên Unity 6000.3.2f1. Xem [kiểm tra trong Unity](khao-sat.md#11-kiểm-tra-plugin-bepinex).

## Giai đoạn 1: công cụ (3–5 ngày)

- [x] `extract`: JSON gốc → `work/units/*.jsonl` (khoá, câu gốc, hash, context).
- [x] `build`: file dịch + JSON gốc → `build\addon\zz_VietHoa\…` (nguyên object, thay trường chữ, viết lại token).
- [x] `check`: `<i>`, token `[q:]`/`[d:]`, `\r\n`, tên quality trùng, kiểm tra định dạng `N|chữ~N|chữ` và bảo toàn định danh nội bộ của repo S3.
- [ ] `diff`: khi game cập nhật, so hash câu gốc để biết câu nào mới hoặc đã đổi.
- [x] `tools/mod.py apply` dựng, chuyển từ bản cài cũ và xác minh plugin. Thư mục plugin có thể được di chuyển để tắt mod.

## Giai đoạn 2: thuật ngữ và văn phong

- [x] Đã duyệt [bảng thuật ngữ](../glossary/thuat-ngu.tsv) với 505 mục ở mốc G2.
- [x] Đã chốt [văn phong](van-phong.md), ngôi kể, cách xưng hô và cách giữ chơi chữ.
- [x] Đã chốt 391 mục trong [bản dịch thử](../translations/vi/thu-01.jsonl) và [kiểm tra trong game](khao-sat.md#10-kiểm-tra-bản-dịch-đã-duyệt).

## Giai đoạn 3: dịch

Thứ tự ưu tiên:

1. Giao diện, Tutorials, qualities, trang bị.
2. Các cảng chính và cốt truyện chính.
3. Truyện phụ.
4. DLC Zubmariner.

Ước lượng (phỏng đoán): dịch máy có thuật ngữ rồi người hiệu đính khoảng 45–60 ngày công;
dịch tay toàn bộ khoảng 230 ngày công (2.000 từ/ngày).

## Giai đoạn 4: font và giao diện

- [x] Bổ sung chữ Việt vào bốn mặt Droid Serif và Trajan Pro Bold gốc. Kiểm tra đủ 134 chữ Việt trong cả chín đối tượng font.
- [x] Dịch chuỗi prefab và chữ viết cứng trong code (1.173 quy tắc hiển thị).
- [x] Kiểm tra tràn chữ ở các thẻ cảng và năm truyện tại London. Màn hình chiến đấu chưa xem trực tiếp.

## Giai đoạn 5: kiểm thử và phát hành

- [ ] Chơi thử theo từng vùng biển.
- [x] Đóng gói phát hành bằng `tools/release.py`.
- [x] GitHub Actions tự dựng từ `build/frame/` và tạo release khi push lên `main`.
- [x] Kiểm tra chuyển bản cài cũ, sao lưu và hoàn tác khi xác minh thất bại.
- [ ] Sau mỗi bản cập nhật game, đối chiếu dữ liệu và điểm can thiệp, dịch phần mới rồi dựng lại plugin.

## Rủi ro

| Rủi ro | Hệ quả | Giảm thiểu |
|---|---|---|
| Game cập nhật | Mã băm nguồn hoặc phương thức game thay đổi | Kiểm tra tương thích và dựng lại plugin từ bản mới |
| Đổi tên quality | Token `[q:]` trong logic không tìm thấy quality | Viết lại token tự động, kiểm tra bằng `check`, thử nghiệm ở giai đoạn 0 |
| Xung đột với mod khác | Addon thay cả đối tượng đã dịch | Thử lại sự kiện và token liên quan khi kết hợp mod |
| Bản quyền | Phát hành toàn bộ chữ truyện là vùng xám | Phát hành dạng mod, yêu cầu sở hữu game |
