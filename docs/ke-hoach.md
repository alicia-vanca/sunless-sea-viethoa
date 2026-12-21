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

1. **Truyện và dữ liệu:** mod `addon\zz_VietHoa\` chứa **nguyên object** gốc, chỉ thay các trường chữ.
   Không sửa JSON gốc trong `LocalLow`.
2. **Tên quality:** dịch kèm bảng ánh xạ Anh → Việt, và viết lại mọi token `[q:…]`/`[qb:…]`
   trong event xuất ra (cả trường logic lẫn trường chữ). Tên đã dịch phải duy nhất.
3. **Repo S3:** không dịch `Name` (trừ Tutorials), chỉ dịch `Description`.
4. **Font:** bổ sung chữ Việt vào từng font gốc bằng Việt Font Kit, sao lưu rồi vá `m_FontData` trong `resources.assets`.
5. **Chữ giao diện:** BepInEx 5 + XUnity.AutoTranslator với từ điển dịch tay; dự phòng là plugin Harmony riêng.

## Giai đoạn 0: thử nghiệm trong game (1–2 ngày)

- [x] Addon với 1 event đã dịch: hiện trong game, các nhánh và event con chạy bình thường. (khao-sat.md mục 9)
- [ ] Đã kiểm tra tên quality theo Id trong game. Cần quan sát một câu có token `[q:…]` sau khi đổi tên. Lô thử không chứa token này.
- [x] Đã xem tiêu đề và nội dung tiếng Việt của hai hướng dẫn Nhật ký hành trình và Sĩ quan trên tàu trong game.
- [x] Chữ tiếng Việt khi **chưa** thay font: Unity có lấy font hệ thống không. (Có; đọc được, nét chữ có dấu hơi khác.)
- [ ] Kiểm tra trực tiếp trong game các dấu chồng, tiêu đề, nội dung và bản đồ sau khi vá font.
- [ ] BepInEx 5 chạy được trên Unity 6000.3.

## Giai đoạn 1: công cụ (3–5 ngày)

- [x] `extract`: JSON gốc → `work/units/*.jsonl` (khoá, câu gốc, hash, context).
- [x] `build`: file dịch + JSON gốc → `build\addon\zz_VietHoa\…` (nguyên object, thay trường chữ, viết lại token).
- [x] `check`: `<i>`, token `[q:]`/`[d:]`, `\r\n`, tên quality trùng, kiểm tra định dạng `N|chữ~N|chữ` và bảo toàn định danh nội bộ của repo S3.
- [ ] `diff`: khi game cập nhật, so hash câu gốc để biết câu nào mới hoặc đã đổi.
- [x] `install`/`uninstall`: chép và gỡ addon (vá font thuộc plan 04).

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
- [ ] Dịch 143 chuỗi prefab và chữ viết cứng trong code.
- [ ] Kiểm tra tràn chữ (tiếng Việt dài hơn tiếng Anh khoảng 20–30%).

## Giai đoạn 5: kiểm thử và phát hành

- [ ] Chơi thử theo từng vùng biển.
- [ ] Script cài đặt kèm sao lưu và khôi phục.
- [ ] Quy trình sau mỗi bản cập nhật game: chạy `diff`, dịch phần mới, `build` lại addon, vá lại font.

## Rủi ro

| Rủi ro | Hệ quả | Giảm thiểu |
|---|---|---|
| Game cập nhật | Font đã vá bị ghi đè; addon che bản sửa lỗi chính thức | Build lại từ JSON gốc mới sau mỗi bản cập nhật |
| Đổi tên quality | Token `[q:]` trong logic không tìm thấy quality | Viết lại token tự động, kiểm tra bằng `check`, thử nghiệm ở giai đoạn 0 |
| Xung đột với mod khác | Bản dịch đè thay đổi của mod | Ghi rõ trong hướng dẫn cài đặt |
| Bản quyền | Phát hành toàn bộ chữ truyện là vùng xám | Phát hành dạng mod, yêu cầu sở hữu game |
