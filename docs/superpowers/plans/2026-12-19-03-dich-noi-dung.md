# Plan 03 – Dịch nội dung theo batch

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dịch toàn bộ ~460.000 từ nội dung theo từng batch có ngữ cảnh, mỗi batch qua kiểm tra cơ học, review độc lập và cổng nhất quán.

**Architecture:** `batches.py` chia mục dịch thành batch ~5.000–6.000 từ, không cắt đôi một event gốc; `pack.py` dựng gói ngữ cảnh cho người dịch (chữ gốc theo thứ tự truyện, thuật ngữ liên quan, bản dịch đã có của câu trùng). Mỗi batch đi qua vòng dịch → check → review → sửa → chốt theo [quy-trinh.md](../../quy-trinh.md).

**Tech Stack:** Python 3.14, pytest; module plan 01 (`units`, `store`, `glossary`, `check`, `build`, `install`).

**Spec:** [docs/quy-trinh.md](../../quy-trinh.md), [docs/van-phong.md](../../van-phong.md) (sau G2), [glossary/thuat-ngu.tsv](../../../glossary/thuat-ngu.tsv). Phụ thuộc: plan 01 qua G1, plan 02 qua G2.

## Global Constraints

- Không dùng dịch máy hàng loạt; mỗi batch do agent dịch đọc toàn bộ gói ngữ cảnh.
- Một event gốc (kèm mọi nhánh, event con) luôn nằm trọn trong một batch.
- Tối đa 3 batch dịch song song; mỗi agent chỉ ghi file `translations/vi/<batch-id>.jsonl` của mình.
- Chỉ điều phối được sửa glossary và van-phong.md.
- Model: Task 1–2 Sonnet; vòng batch: dịch Opus, review Sonnet, check/pack/báo cáo Haiku, rà mẫu Opus.
- Không ghi người hay công cụ nào làm "người dịch"/"người review" trong file trạng thái.

## Review Focus

- Event gốc lớn hơn trần batch (lớn nhất ~5.200 từ): phải thành batch riêng, không bị cắt. (test ở Task 1)
- Câu nguồn đã dịch ở batch trước: gói ngữ cảnh phải đưa bản dịch đó vào để giữ nhất quán. (test ở Task 2)
- Game cập nhật làm đổi câu gốc: mục cũ bị đánh `STALE`, batch chứa nó được mở lại. (thủ tục ở Task 4)
- Mạch truyện trải qua nhiều event gốc gắn cùng quality: phải rơi vào cùng batch hoặc batch liền kề. (test ở Task 1)
- Batch có thuật ngữ mới (`TERM?`): không được chốt `final` khi thuật ngữ chưa được duyệt. (thủ tục ở Task 3)

---

### Task 1: Chia batch (`batches.py`)

**Files:**
- Create: `tools/batches.py`, `tests/test_batches.py`, `translations/batches.tsv`

**Interfaces:**
- Consumes: `iter_units`, `Unit.context` (plan 01); `load_store` (plan 01).
- Produces:
  - `@dataclass class Batch: id: str; nhom: str; words: int; contexts: list[str]; keys: list[str]`
  - `group_of(root: dict, qualities: dict[int, dict], overrides: dict[str, str] | None = None) -> str` – nhóm của một event gốc; `overrides` khoá theo context `events/root:<Id>`.
  - `make_batches(units: list[Unit], data: dict[str, list], max_words: int = 6000, overrides: dict[str, str] | None = None) -> list[Batch]`
  - CLI `python tools/batches.py` → `work/batches/index.json` và `work/batches/<id>.src.jsonl` (`key`, `src`, `context`, `field`, thứ tự theo truyện); tạo/cập nhật `translations/batches.tsv` (cột `id	nhom	words	trang_thai	diem	ghi_chu`, giữ nguyên `trang_thai` của batch đã có).

Quy tắc nhóm:
- File không phải events: mỗi file một nhóm (`qualities` tách theo `Category` của quality).
- Event gốc: `Tag` xuất hiện nhiều nhất trong các quality ở `QualitiesRequired`; không có thì `id-<Id // 1000>` (event tạo cùng đợt); `overrides` (đọc từ `work/batches/overrides.tsv`: `context	nhom`) đè lên tất cả.
- Trong một nhóm: sắp context theo `Id`, xếp tham lam vào batch đến khi vượt `max_words`; context lớn hơn `max_words` đứng riêng.
- `id = f"{thu_tu_uu_tien:02d}-{slug(nhom)}-{so:02d}"`; thứ tự ưu tiên: `Tutorials`, quality chỉ số/tài nguyên, `CombatAttacks`/`CombatItems`, `areas`, `exchanges`, `personas`, rồi các nhóm event theo tổng số từ giảm dần.
- Số từ tính trên câu chưa có bản dịch trong store.

- [ ] **Step 1: Test thất bại**

```python
def test_root_event_never_split():
    big = fake_event(1, words=7000)
    batches = make_batches(units_of([big, fake_event(2, words=100)]), data_of([big]), max_words=6000)
    assert any(b.contexts == ["events/root:1"] for b in batches)

def test_same_tag_grouped_together():
    a, b = fake_event(1, tag="Plot - X"), fake_event(500000, tag="Plot - X")
    batches = make_batches(units_of([a, b]), data_of([a, b]))
    assert len({bt.id for bt in batches if "events/root:1" in bt.contexts or "events/root:500000" in bt.contexts}) == 1

def test_override_wins():
    e = fake_event(1, tag="Plot - X")
    assert group_of(e, fake_qualities(), {"events/root:1": "cang-a"}) == "cang-a"

def test_batch_ids_stable_across_runs(): ...
```

- [ ] **Step 2: Chạy, xác nhận thất bại** – `.venv\Scripts\python -m pytest tests/test_batches.py -v` · FAIL.
- [ ] **Step 3: Viết `tools/batches.py`.**
- [ ] **Step 4: Chạy lại** – PASS.
- [ ] **Step 5: Chạy trên dữ liệu thật**, kiểm: tổng số từ các batch ≈ số từ chưa dịch; không batch nào > 6.000 từ trừ batch một event gốc; khoảng 75–90 batch.
- [ ] **Step 6: Commit** – `git commit -m "Them chia batch dich"`

### Task 2: Gói ngữ cảnh (`pack.py`)

**Files:**
- Create: `tools/pack.py`, `tests/test_pack.py`

**Interfaces:**
- Consumes: `Batch` (Task 1), `load_store`, `load_glossary`, `terms_in` (plan 01/02).
- Produces:
  - `build_pack(batch: Batch, units: dict[str, Unit], store: dict[str, Entry], terms: list[Term]) -> str` – Markdown.
  - CLI `python tools/pack.py <batch-id>` → `work/packs/<batch-id>.md`.

Nội dung gói, theo thứ tự:
1. Đường dẫn van-phong.md và lời nhắc quy tắc dịch (quy-trinh.md mục 1).
2. Bảng thuật ngữ: mọi `Term` khớp trong batch (`en`, `vi`, `ghi_chu`).
3. Bản dịch có sẵn: câu nguồn trùng với mục đã `reviewed`/`final` ở batch khác (`key`, bản dịch).
4. Chữ gốc theo từng event gốc, giữ cấu trúc truyện: tiêu đề event, rồi từng lựa chọn (`ChildBranches[].Name` ghi là "Lựa chọn", `Description` của branch là "Mô tả lựa chọn") và kết quả (`DefaultEvent` = "Kết quả thường", `SuccessEvent` = "Thành công", `RareSuccessEvent`/`RareDefaultEvent` = "Hiếm"), mỗi câu kèm `key`.
5. Mẫu đầu ra: một dòng JSONL mỗi `key`: `{"key","hash","vi","status":"draft","note"}`.

- [ ] **Step 1: Test thất bại**

```python
def test_pack_includes_existing_translation_of_same_source():
    store = {"events/root:9/Name": Entry("events/root:9/Name", unit_hash("Hello"), "Xin chào", "final")}
    pack = build_pack(batch_with_src("events/root:1/Name", "Hello"), units_with_both(), store, [])
    assert "Xin chào" in pack

def test_pack_labels_choice_and_results(): ...
def test_pack_lists_only_matched_terms(): ...
```

- [ ] **Step 2–4:** chạy thất bại → viết `tools/pack.py` → chạy PASS (`.venv\Scripts\python -m pytest tests/test_pack.py -v`).
- [ ] **Step 5: Commit** – `git commit -m "Them goi ngu canh cho batch"`

### Task 3: Vòng dịch một batch (lặp cho mọi batch, theo thứ tự `batches.tsv`)

Điều phối chạy vòng này cho từng batch; tối đa 3 batch cùng lúc.

- [ ] **Step 1: Pack** (Haiku): `python tools/pack.py <id>`; đặt `trang_thai = dang-dich` trong `batches.tsv`.
- [ ] **Step 2: Dịch** (Opus): đọc trọn gói, dịch theo van-phong.md và glossary, ghi `translations/vi/<id>.jsonl` (`status = draft`); thuật ngữ mới ghi `TERM? en => vi` trong `note`; chơi chữ đã đổi ghi lý do trong `note`.
- [ ] **Step 3: Check** (Haiku): `python tools/check.py --batch translations/vi/<id>.jsonl --json`; tự sửa `TAG_MISMATCH`, `TOKEN_MISMATCH`, `NEWLINE_MISMATCH`, `PLACEHOLDER_MISMATCH`; các lỗi khác chuyển lại cho người dịch.
- [ ] **Step 4: Review** (Sonnet, agent mới chỉ nhận gói + file dịch): chấm rubric, trả JSON issue theo quy-trinh.md mục 4.
- [ ] **Step 5: Sửa** (Opus, cùng agent dịch nếu còn, không thì agent Opus mới kèm gói): xử lý từng issue (sửa hoặc ghi lý do giữ), `status = reviewed`.
- [ ] **Step 6: Thuật ngữ** (điều phối): duyệt mọi `TERM?`; thêm vào glossary hoặc yêu cầu sửa. Batch còn `TERM?` chưa duyệt thì dừng ở đây.
- [ ] **Step 7: Rà mẫu** (Opus điều phối): đọc ngẫu nhiên 10% mục và toàn bộ lựa chọn (`ChildBranches[].Name`); đạt thì `status = final`, không đạt quay lại Step 5.
- [ ] **Step 8: Chốt**: `check.py --batch` không có `error`; ghi `trang_thai = xong`, `diem` (rubric) vào `batches.tsv`; commit `dich: <id>`.

### Task 4: Cổng nhất quán G4 (sau mỗi 10 batch) và cập nhật game

- [ ] **Step 1: Báo cáo** (Haiku): `python tools/check.py --json` toàn bộ; tóm tắt `INCONSISTENT_TM`, `GLOSSARY_MISS`, `STALE`, `TEASER_LONG` theo batch.
- [ ] **Step 2: Xử lý** (Opus điều phối): chọn bản dịch chuẩn cho câu trùng, sửa lệch thuật ngữ (giao Haiku sửa hàng loạt các thay thế thuần cơ học, đã duyệt danh sách), cập nhật glossary nếu cần.
- [ ] **Step 3: Kiểm thử trong game** (G5, khi xong một nhóm/vùng biển): `build.py` → `install.py install`; chơi đến các event của nhóm, chụp màn hình các đoạn dài và lựa chọn; ghi lỗi tràn chữ, token, câu đọc không tự nhiên vào `ghi_chu` của batch và sửa.
- [ ] **Step 4: Khi game cập nhật**: chạy game một lần (JSON gốc được chép lại), `extract.py`, `check.py`; mục `STALE` về `draft`; mở lại batch chứa chúng; `batches.py` sinh batch cho nội dung mới.
- [ ] **Step 5: Commit** – `git commit -m "Ra soat nhat quan sau <id cuoi>"`
