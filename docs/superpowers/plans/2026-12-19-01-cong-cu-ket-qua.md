# Plan 01 – Kết quả và các quyết định khi thực hiện

Nhánh `plan-01-cong-cu`. 6 task xong, review từng task và review toàn nhánh; đợt sửa sau review toàn nhánh đã qua review lại.
Test: 310 passed (kể cả test `game` trên dữ liệu thật). Kết quả thử nghiệm trong game: [khao-sat.md mục 9](../../khao-sat.md).

## Quyết định (ảnh hưởng plan sau)

| # | Quyết định | Nếu sai thì tốn gì |
|---|---|---|
| R1 | Fixture `events_mini`/`qualities_mini` có root 2 dùng `[q:Addressed as]` và quality 900/901 | Task build phải sửa fixture |
| R2 | Cùng khoá mà khác câu gốc → hậu tố `~2`, `~3` theo thứ tự duyệt (thực tế: `Tiles/SpawnPoints:@GenericBats/Description~2`) | Hai chuỗi Tiles có khoá lạ |
| R2b | Chủ khoá: `Id` khác null → `<container>:<Id>`; không thì `Name` → `<container>:@<Name>`; bản sao `MoveToArea` dùng `areas/root:<Id>` | — |
| R3 | `install(build_dir)` nhận thư mục chứa `zz_VietHoa` (mặc định `build/addon`) | Sửa đường dẫn |
| R4 | Nhánh plan tạo trên `main` chưa có commit; không commit gì lên `main` | Người dùng tự merge |
| R5 | Tập mục dịch toàn cục gộp theo khoá, file đầu thắng (areas trước events), câu gốc phải trùng | Sửa test |
| R6 | Các quality trùng tên tiếng Anh phải dịch cùng một tên (lỗi `AMBIGUOUS_QUALITY_NAME`) | Thêm một mã lỗi |
| R7 | Mục `STALE` chỉ báo `STALE` | Lỗi khác bị ẩn tới khi dịch lại |
| R8 | Ghi chú `GIU-NGUYEN` bỏ qua `UNTRANSLATED` | Lạm dụng marker; rubric review bắt |
| R9 | Build đổi `\n` đơn trong bản dịch thành `\r\n` khi câu gốc dùng `\r\n` | Khác xuống dòng |
| R10 | Nhóm quality trùng tên Anh chỉ được đổi tên khi mọi thành viên đủ điều kiện build với cùng tên Việt | Cặp quality đó giữ tiếng Anh lâu hơn |
| R11 | `--include-draft` cũng đổi tên quality nháp; thêm `skipped_group`; cho phép `zz_VietHoa` rỗng | Bản xem thử khác brief |
| R12 | Chỉ bỏ mục dịch khi token sai là token **mới** so với câu gốc (giữ được `[q:Addressed as:]` có sẵn trong game) | Token sai có sẵn giữ nguyên như game gốc |
| R13 | Thử nghiệm trong game chỉ dịch một phần event London | Ít độ phủ trong game |
| R14 | Không dịch `Name` ở mọi cấp trong file NAME_KEYED (bớt 1.019 mục; còn 27.785) | Nhãn nào thật sự hiển thị cần allow-list ở plan 04 |
| R15 | `Tooltip` (Associations), `AvailableAt` (qualities), `MoveMessage` chưa vào `TEXT_KEYS`; quyết ở plan 02/04 | Vài chuỗi tạm giữ tiếng Anh |
| R16 | `QUALITY_NAME_COLLISION` vẫn là lỗi kể cả khi hai quality đổi tên chéo cho nhau | Người dịch không được dùng lại tên Anh của quality khác |

Quy ước rút ra cho plan 02/03: **duyệt tên quality trước khi duyệt event dùng token của nó** (nếu không, `check` cảnh báo `TOKEN_NOT_BUILDABLE` và build bỏ mục đó).

## Việc nhỏ còn để lại

- `install`: nếu bước xoá bản cũ/đổi chỗ lỗi (file bị khoá khi game đang chạy) thì bản cũ có thể mất một phần; thư mục tạm nằm ngoài `addon/` nên game không nạp. Test CLI `test_cli_overlap_exit_1` thoát vì thiếu build chứ không vì chồng thư mục.
- 7 quality có khoảng trắng cuối tên trong bản gốc: giữ nguyên sẽ bị `BAD_QUALITY_NAME`, người dịch phải bỏ khoảng trắng.
- Plan 01 còn vài dòng mô tả cũ: Task 4 bước 2–3 (code nay đổi tên trước rồi mới áp bản dịch, có thêm chặn tên trùng), số khoá ở Task 1, đường dẫn `translations/poc/poc.jsonl` ở Task 6; README nói `survey_*` dùng `SUNLESS_GAME_DIR` (riêng `survey_text` thì không).
- `check` chưa có: TEXT_KEYS chứa list, xoá `work/units` cũ khi extract lại; vài test yếu (glossary, store); `terms_in` chưa khớp cụm từ bị xuống dòng chen giữa và bỏ dòng `en` trùng (làm ở plan 02 Task 1).
- `AMBIGUOUS_QUALITY_NAME` so chuỗi thô (không chuẩn hoá NFC); `INCONSISTENT_TM` báo trùng với nó.
