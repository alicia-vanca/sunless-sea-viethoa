# Quy trình điều phối, kiểm thử và QA

Tài liệu này là luật chung cho mọi plan trong `docs/superpowers/plans/`. Plan nào cũng ngầm áp dụng các mục dưới đây.

## 1. Nguyên tắc dịch

- **Không dùng công cụ dịch máy hàng loạt.** Không gọi Google Translate, DeepL hay bất kỳ API dịch máy nào;
  không viết script gửi chữ đi dịch tự động theo lô. Mỗi batch do một agent dịch **đọc toàn bộ ngữ cảnh truyện**
  (thứ tự event, nhánh lựa chọn, kết quả), theo [van-phong.md](van-phong.md) và [glossary/thuat-ngu.tsv](../glossary/thuat-ngu.tsv),
  rồi qua review độc lập trước khi được dùng.
- Ưu tiên **tiếng Việt tự nhiên** hơn bám chữ: đổi cấu trúc câu khi cần, giữ nghĩa, giọng và nhịp.
- Giữ **chất game**: giọng gothic thời Victoria, hài hước khô, rùng rợn tiết chế, chơi chữ.
  Khi không giữ được chơi chữ, ghi lại trong `note` cách đã xử lý.
- Thuật ngữ chỉ lấy từ glossary đã duyệt (`trang_thai = approved`). Thuật ngữ mới: dùng tạm bản đề xuất,
  ghi vào `note` dạng `TERM? en => vi`, người điều phối quyết định ở lượt rà thuật ngữ.

## 2. Vai trò và model

Chọn model rẻ nhất làm được việc; việc cần phán đoán văn chương hay kiến trúc mới dùng model mạnh.

| Vai trò | Model | Việc |
|---|---|---|
| Điều phối | Opus (phiên chính) | Chia việc, soạn brief, quyết định thuật ngữ/văn phong, rà mẫu, gộp kết quả, commit |
| Dịch | Opus | Dịch batch truyện, sửa theo review, dịch chuỗi giao diện |
| Review bản dịch | Sonnet (agent mới, không thấy lượt dịch) | Chấm theo rubric mục 4, liệt kê lỗi cụ thể |
| Lập trình công cụ | Sonnet | Làm task code theo TDD trong plan |
| Review code | Sonnet (agent mới) | Rà từng task code; Opus rà toàn nhánh cuối mỗi plan |
| Việc cơ học | Haiku | Chạy `check`/`build`/test và tóm tắt kết quả, sửa lỗi tag/token/xuống dòng, sinh gói ngữ cảnh, báo cáo nhất quán |

Mỗi agent nhận brief gồm: mục tiêu, file được sửa, file chỉ đọc, lệnh kiểm tra và tiêu chí xong.
Agent không sửa file ngoài phạm vi brief. Hai agent không bao giờ cùng sửa một file.

Khi các nhóm làm song song, dùng `pack.py <id> --closed-context` và
`check.py --batch translations/vi/<id>.jsonl --closed-context --json`.
Hai lệnh vẫn đọc lô hiện tại, các lô đã chốt và kho thử G2. Bản nháp của lô khác
trong bảng tiến độ có thể đang ghi dở nên được tách khỏi lượt này.
Lúc gộp, chạy kiểm tra nhất quán trên bản chụp các lô đã chốt.
Lần kiểm toàn kho trước phát hành vẫn đọc mọi tệp.

## 3. Cổng kiểm soát (gate)

| Cổng | Khi nào | Ai duyệt | Điều kiện qua |
|---|---|---|---|
| G1 Công cụ | Hết plan 01 | Opus review toàn nhánh | `pytest` xanh, kiểm thử trong game đạt checklist |
| G2 Văn phong | Hết plan 02 | **Người dùng** | Duyệt van-phong.md, glossary và batch thử |
| G3 Batch | Mỗi batch | Reviewer + điều phối | `check` không có lỗi, rubric ≥ 4 ở mọi tiêu chí |
| G4 Nhất quán | Mỗi 10 batch | Điều phối | Không còn câu nguồn trùng mà dịch khác nhau ngoài chủ ý |
| G5 Trong game | Mỗi vùng biển xong | Điều phối, người dùng chơi thử | Không tràn chữ, không lỗi token, đọc tự nhiên |

Không batch nào được dịch hàng loạt trước khi qua G2.

## 4. Rubric review bản dịch

Mỗi tiêu chí chấm 1–5; batch qua khi mọi tiêu chí ≥ 4 và không còn lỗi mức `error`.

| Tiêu chí | 5 điểm nghĩa là |
|---|---|
| Chính xác | Không sai, thiếu, thêm nghĩa; giữ đúng điều kiện và hệ quả trong lựa chọn |
| Tự nhiên | Đọc như văn viết tiếng Việt, không dấu vết câu dịch (bị động thừa, "một cách", sở hữu "của" lặp) |
| Văn phong | Đúng giọng van-phong.md; xưng hô nhất quán theo nhân vật |
| Thuật ngữ | Đúng glossary; tên riêng đúng quy tắc |
| Kỹ thuật | Giữ tag, token, xuống dòng, placeholder; Teaser gọn (≤ 70 ký tự là tốt nhất) |

Reviewer trả về JSON: `{"batch": id, "scores": {...}, "issues": [{"key", "level", "loai", "goc_y"}]}`,
mỗi issue chỉ ra câu cụ thể và đề xuất sửa.

## 5. Vòng đời một mục dịch

`draft` (agent dịch) → `reviewed` (đã sửa theo review, qua `check`) → `final` (điều phối rà mẫu, hoặc đã chơi thử).
Chỉ mục `reviewed`/`final` được đưa vào bản build. Khi game cập nhật làm câu gốc đổi, `check` báo `STALE`
và mục đó quay về `draft`.

## 6. Bản quyền trong repo

Repo không chứa chữ gốc tiếng Anh của game (trừ thuật ngữ ngắn trong glossary).
File dịch chỉ lưu `key`, `hash` câu gốc, bản dịch, trạng thái, ghi chú. Chữ gốc được trích ra `work/` (bị gitignore) khi cần.

## 7. Commit

- Mỗi task code: một commit. Mỗi batch dịch qua G3: một commit `dich: <batch-id>`.
- Không ghi tên công cụ hay AI nào vào commit, tài liệu, ghi chú dịch.
