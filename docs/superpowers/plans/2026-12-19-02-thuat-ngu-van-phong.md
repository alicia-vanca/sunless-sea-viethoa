# Plan 02 – Thuật ngữ, văn phong và batch thử

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Có glossary và hướng dẫn văn phong đúng chất *Sunless Sea*, được người dùng duyệt qua một batch thử, trước khi dịch hàng loạt.

**Architecture:** Script `terms.py` gom ứng viên thuật ngữ từ dữ liệu; agent Opus soạn glossary và `docs/van-phong.md` có lý do cho từng quyết định; batch thử được dịch, review theo rubric, rồi trình người dùng ở cổng G2.

**Tech Stack:** Python 3.14, pytest; các module của plan 01 (`units`, `store`, `glossary`, `check`).

**Spec:** [docs/quy-trinh.md](../../quy-trinh.md), [docs/ke-hoach.md](../../ke-hoach.md); phụ thuộc plan 01 đã qua G1.

## Global Constraints

- Không dùng dịch máy hàng loạt (quy-trinh.md mục 1). Agent dịch đọc ngữ cảnh đầy đủ.
- Tra cứu bối cảnh thế giới (ý nghĩa thuật ngữ, quan hệ phe phái) được phép từ wiki công khai của cộng đồng; chỉ ghi tóm tắt ý nghĩa bằng lời của mình vào `ghi_chu`, không chép đoạn văn.
- Glossary: `glossary/thuat-ngu.tsv`, cột `en	vi	loai	ghi_chu	trang_thai	cam`; `loai ∈ {co-che, chi-so, dia-danh, nhan-vat, phe, vat-pham, sinh-vat, khai-niem, chuc-danh, giao-dien}`; `trang_thai ∈ {proposed, approved}`.
- Chữ gốc tiếng Anh dài (câu, đoạn) chỉ nằm trong `work/`, không commit.
- Model: Task 1 Sonnet; Task 2–3 Opus; Task 4 dịch Opus, review Sonnet, chạy `check` Haiku.

## Review Focus

- Tên riêng xuất hiện cả dạng sở hữu/số nhiều (`Hunter's Keep`, `Snuffers`): `terms_in` vẫn phải nhận ra. (test ở Task 1)
- Từ cố ý viết lệch kiểu `zee`, `zailor`, `zubmarine`: phải được gom thành nhóm ứng viên riêng. (test ở Task 1)
- Thuật ngữ trùng với từ thường (`Iron`, `Hearts`, `Pages`, `Veils`, `Mirrors` là chỉ số): glossary ghi rõ chỉ áp khi là tên chỉ số, `check` không báo nhầm ở câu thường – ghi chú ở cột `ghi_chu`, và `GLOSSARY_MISS` chỉ là warn.
- Cùng một nhân vật xưng hô khác nhau giữa các batch: van-phong.md phải có bảng xưng hô theo cặp vai.
- Tên quality dịch dài làm tràn thanh bên: van-phong.md đặt giới hạn độ dài cho `Name` của quality hiện ở thanh bên.

---

### Task 1: Gom ứng viên thuật ngữ (`terms.py`)

**Files:**
- Create: `tools/terms.py`, `tests/test_terms.py`
- Modify: `tools/glossary.py` (khớp cả dạng `'s` và số nhiều `-s`)

**Interfaces:**
- Consumes: `iter_units` (plan 01 Task 1), `load_json`, `iter_content_files` (`common.py`).
- Produces:
  - `@dataclass class Candidate: en: str; freq: int; nguon: str; vi_du: str` (`nguon ∈ {quality, area, persona, exchange, ten-rieng, tu-z, gach-noi}`, `vi_du` là khoá của một mục chứa nó).
  - `collect_candidates(units: list[Unit], data: dict[str, list]) -> list[Candidate]`
  - CLI `python tools/terms.py` → `work/terms/candidates.tsv`, sắp theo `freq` giảm dần.

Nguồn ứng viên:
- Tên của mọi quality hiện thấy (`Visible` true, không bắt đầu `_`), area, persona, shop trong exchanges.
- Cụm từ viết hoa liên tiếp (1–4 từ) **không** đứng đầu câu, `freq ≥ 5`, trong `Description`/`Teaser`/`Name` của events.
- Từ bắt đầu bằng `z` khớp `\b[Zz](ee|ail|ub)\w*` (zee, zailor, zubmarine…).
- Từ ghép gạch nối viết hoa (`Snuffer-mask`…), `freq ≥ 3`.

- [ ] **Step 1: Test thất bại**

```python
def test_capitalised_phrase_not_sentence_initial():
    units = fake_units(["The ship left Fallen London. You reach Fallen London again."] * 5)
    assert "Fallen London" in {c.en for c in collect_candidates(units, {})}
    assert "The" not in {c.en for c in collect_candidates(units, {})}

def test_z_words_grouped():
    cands = collect_candidates(fake_units(["A zailor on the zee."] * 2), {})
    assert {("zailor", "tu-z"), ("zee", "tu-z")} <= {(c.en, c.nguon) for c in cands}

def test_glossary_matches_possessive_and_plural():
    t = Term("Snuffer", "Kẻ Dập Lửa", "sinh-vat", "", "approved", ())
    assert terms_in("Two Snuffers and a Snuffer's mask.", [t]) == [t]
```

- [ ] **Step 2: Chạy, xác nhận thất bại** – `.venv\Scripts\python -m pytest tests/test_terms.py -v` · FAIL.
- [ ] **Step 3: Viết `tools/terms.py`, sửa `terms_in` trong `tools/glossary.py`.**
- [ ] **Step 4: Chạy lại** – PASS; chạy thêm `tests/test_glossary.py` vẫn PASS.
- [ ] **Step 5: Chạy CLI trên dữ liệu thật**, xác nhận `work/terms/candidates.tsv` có ≥ 300 dòng.
- [ ] **Step 6: Commit** – `git commit -m "Them gom ung vien thuat ngu"`

### Task 2: Soạn glossary (Opus)

**Files:**
- Modify: `glossary/thuat-ngu.tsv`

- [ ] **Step 1: Chọn phạm vi** – từ `candidates.tsv`, lấy: toàn bộ chỉ số và tài nguyên (65 quality trong `WellKnownQualityProvider`), chức danh sĩ quan, mọi area (cảng), persona, phe phái, sinh vật, mọi `tu-z`, và các tên riêng `freq ≥ 10`. Mục tiêu khoảng 300–450 dòng.
- [ ] **Step 2: Tra ý nghĩa** từng thuật ngữ chưa rõ (bối cảnh, ai/cái gì, giọng điệu), ghi tóm tắt vào `ghi_chu`.
- [ ] **Step 3: Quyết định cách dịch** theo quy tắc trong `docs/van-phong.md` mục "Tên riêng" (Task 3 viết cùng lúc): giữ nguyên, dịch nghĩa, hay dịch nghĩa kèm giữ chơi chữ. Mỗi dòng có `vi` và lý do ngắn trong `ghi_chu`; ghi các cách dịch đã loại vào `cam` khi có khả năng người dịch sau dùng nhầm.
- [ ] **Step 4: Đánh dấu tranh cãi** – thuật ngữ có từ hai phương án tốt trở lên giữ `trang_thai = proposed` và ghi `PA1 … / PA2 …` trong `ghi_chu` để đưa lên G2. Còn lại `approved`.
- [ ] **Step 5: Kiểm tra** – `.venv\Scripts\python -m pytest tests/test_glossary.py -v` PASS; script nhỏ xác nhận không có hai dòng trùng `en`, không có hai thuật ngữ `approved` cùng `vi` mà khác nghĩa.
- [ ] **Step 6: Commit** – `git commit -m "Soan glossary ban dau"`

### Task 3: Hướng dẫn văn phong (Opus)

**Files:**
- Create: `docs/van-phong.md`

Nội dung bắt buộc (mỗi mục có quy tắc + 1–2 ví dụ tự viết, không chép câu game):
1. **Giọng chung:** gothic thời Victoria, hài hước khô, rùng rợn tiết chế; từ Hán Việt vừa phải, tránh văn hiện đại, tiếng lóng mạng.
2. **Ngôi kể:** cách dịch "you" của người kể chuyện (phương án đưa lên G2: "bạn" hay lược chủ ngữ, hay "ngài").
3. **Bảng xưng hô theo cặp vai:** người kể → thuyền trưởng; thủy thủ → thuyền trưởng; quý tộc/quan chức → thuyền trưởng; kẻ thù → thuyền trưởng; thuyền trưởng → từng nhóm trên; sinh vật/thực thể siêu nhiên.
4. **Tên riêng:** quy tắc giữ nguyên/dịch nghĩa; viết hoa (tên dịch nghĩa viết hoa chữ cái đầu mỗi từ chính); tên người giữ nguyên.
5. **Từ cố ý viết lệch** (`zee`, `zailor`, `zubmarine`): phương án giữ chất lạ (đưa lên G2).
6. **Chữ giao diện và lựa chọn:** `Name` của branch là nút lựa chọn: câu ngắn, mở đầu bằng động từ; `Teaser` ≤ 70 ký tự; `Name` quality ở thanh bên ≤ 24 ký tự.
7. **Dấu câu:** giữ dấu nháy thẳng như bản gốc (font có sẵn), gạch ngang, dấu ba chấm `...`; số dùng chữ số Ả Rập như bản gốc.
8. **Chơi chữ, thơ, câu đố:** ưu tiên giữ hiệu ứng; nếu phải đổi nghĩa, ghi `note`.
9. **Danh sách tránh:** "một cách + tính từ", bị động "được/bị" không cần, chuỗi "của" lặp, "Anh ấy/Cô ấy" thừa, dịch sát thành ngữ tiếng Anh.

- [ ] **Step 1: Viết `docs/van-phong.md` đủ 9 mục**, các điểm chưa chốt ghi rõ `PA1 / PA2` kèm ví dụ cho từng phương án.
- [ ] **Step 2: Đối chiếu glossary** – mọi quyết định tên riêng trong glossary khớp quy tắc mục 4–5.
- [ ] **Step 3: Commit** – `git commit -m "Them huong dan van phong"`

### Task 4: Batch thử

**Files:**
- Create: `translations/vi/thu-01.jsonl`, `work/g2/mau-thu.md` (không commit)

Phạm vi batch thử (khoảng 6.000 từ):
- Toàn bộ `Tutorials.json`.
- 65 quality trong `WellKnownQualityProvider` (Name, Description, LevelDescriptionText, ChangeDescriptionText).
- Một mạch truyện trọn vẹn ở cảng xuất phát, khoảng 4.000–5.000 từ.
- 3 đoạn tranh cãi (ngôi kể, `zee`/`zailor`, xưng hô với quý tộc): mỗi đoạn dịch theo cả PA1 và PA2.

- [ ] **Step 1: Dịch** (Opus) theo van-phong.md và glossary, `status = draft`, ghi `TERM?` cho thuật ngữ mới.
- [ ] **Step 2: Kiểm tra cơ học** (Haiku): `.venv\Scripts\python tools/check.py --batch translations/vi/thu-01.jsonl`, sửa lỗi `error` về tag/token/xuống dòng; không sửa câu chữ.
- [ ] **Step 3: Review** (Sonnet, agent mới): chấm rubric quy-trinh.md mục 4, trả JSON issue.
- [ ] **Step 4: Sửa theo review** (Opus), `status = reviewed`; chạy lại `check` không có `error`.
- [ ] **Step 5: Soạn `work/g2/mau-thu.md`**: bảng song ngữ cho mạch truyện và tutorial, các cặp PA1/PA2, danh sách thuật ngữ `proposed`, điểm rubric. Gửi cho người dùng.

### Task 5: Cổng G2 – người dùng duyệt

- [ ] **Step 1:** Người dùng chọn phương án cho từng mục `PA1/PA2` và góp ý câu chữ.
- [ ] **Step 2:** Cập nhật `docs/van-phong.md` (bỏ phương án không chọn, thêm ví dụ đã duyệt), glossary (`proposed` → `approved` hoặc sửa), sửa `thu-01.jsonl`, đặt `status = final` cho phần đã duyệt.
- [ ] **Step 3:** Chạy `check.py` không có `error`; `build.py` + `install.py install`; xem trong game tutorial và mạch truyện thử.
- [ ] **Step 4: Commit** – `git commit -m "Chot van phong va glossary sau batch thu"`
