# Sunless Sea – Việt hoá

Dự án Việt hoá *Sunless Sea: Zubmariner* (bản Steam v3.0.0.31, Unity 6000.3.2, Mono).

Bản dịch được phát hành dưới dạng **mod addon** đặt trong thư mục dữ liệu người dùng của game,
kèm bản vá font hỗ trợ tiếng Việt và phần dịch giao diện. Repo **không** chứa dữ liệu gốc của game
hay mã dịch ngược: mọi thứ đó được trích ra máy cục bộ bằng các script trong `tools/`.

## Tài liệu

- [Cài phông trên máy mới](#cài-phông-trên-máy-mới)
- [docs/khao-sat.md](docs/khao-sat.md): kết quả khảo sát kỹ thuật (cấu trúc dữ liệu, cơ chế addon, font, rủi ro).
- [docs/ke-hoach.md](docs/ke-hoach.md): kế hoạch thực hiện theo giai đoạn.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `docs/` | Khảo sát, kế hoạch, sau này là thuật ngữ và văn phong |
| `tools/` | Script khảo sát, trích chữ, kiểm tra, đóng gói và cài addon, vá font |
| `tests/` | Test pytest của `tools/` (fixture tự viết, không chứa chữ của game) |
| `glossary/` | Bảng thuật ngữ `thuat-ngu.tsv` |
| `translations/` | File dịch (nguồn của bản Việt hoá); `translations/vi/` là kho dịch thật, `translations/poc/` xem bên dưới |
| `build/` | Phông đã Việt hoá trong Git và kết quả build cục bộ |

## Đường dẫn liên quan

| | Mặc định | Biến môi trường để đổi |
|---|---|---|
| Thư mục game | `D:\Personal\Steam\steamapps\common\SunlessSea` | `SUNLESS_GAME_DIR` |
| Dữ liệu người dùng | `%USERPROFILE%\AppData\LocalLow\Failbetter Games\Sunless Sea` | `SUNLESS_DATA_DIR` |
| Thư mục mod | `<dữ liệu người dùng>\addon\zz_VietHoa\` | |

`SUNLESS_DATA_DIR` là nơi `extract`, `check`, `build` đọc JSON gốc và `install` ghi mod.
`SUNLESS_GAME_DIR` dùng cho khảo sát, vá phông và cài giao diện.
Đổi trong phiên PowerShell hiện tại:

```powershell
$env:SUNLESS_DATA_DIR = "D:\duong-dan\Sunless Sea"
$env:SUNLESS_GAME_DIR = "D:\duong-dan\SunlessSea"
```

## Bắt đầu

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

Chạy game ít nhất một lần để game giải nén JSON ra thư mục dữ liệu người dùng, rồi chạy khảo sát:

```powershell
.\.venv\Scripts\python tools\survey_text.py
```

```powershell
.\.venv\Scripts\python tools\survey_fonts.py
```

```powershell
.\.venv\Scripts\python tools\survey_ui.py
```

```powershell
.\.venv\Scripts\python tools\dump_user_strings.py
```

## Quy trình dịch và đóng gói

Chạy từ thư mục gốc repo, sau khi game đã chạy ít nhất một lần (để có JSON ở `SUNLESS_DATA_DIR`).
Thứ tự: trích → viết bản dịch → kiểm tra → build → cài (hoặc gỡ).

**1. Trích mục dịch** ra `work\units\<tên file>.jsonl`. Mỗi dòng có `key`, `src` (chữ gốc), `hash`, `context`.
Thư mục `work/` không được commit: chữ gốc chỉ nằm ở máy cục bộ.

```powershell
.\.venv\Scripts\python tools\extract.py
```

**2. Viết bản dịch** vào `translations\vi\<tên batch>.jsonl`, mỗi dòng một mục
`{"key", "hash", "vi", "status", "note"}`: `key` và `hash` chép từ dòng trích, `status` là
`draft`, `reviewed` hoặc `final`. File dịch **không** chứa chữ gốc. Dịch tay theo ngữ cảnh và theo
glossary, không dùng dịch máy hàng loạt (xem [docs/quy-trinh.md](docs/quy-trinh.md)). Giữ nguyên token
`[q:…]`/`[qb:…]`/`[d:…]`, thẻ `<…>`, `{x}` và số lần xuống dòng.

**3. Kiểm tra** toàn bộ kho dịch, hoặc chỉ một file batch (kiểm tra toàn cục vẫn tính trên cả kho).
Thoát mã 1 nếu có lỗi (`error`); cảnh báo (`warn`) không chặn.

```powershell
.\.venv\Scripts\python tools\check.py
```

```powershell
.\.venv\Scripts\python tools\check.py --batch translations\vi\ten-batch.jsonl --json
```

**4. Build** ra `build\addon\zz_VietHoa\` (không commit). Mặc định chỉ áp mục `reviewed` và `final`;
`--include-draft` áp cả nháp, chỉ để xem thử. Mục có hash cũ (`STALE`) không bao giờ được áp.

```powershell
.\.venv\Scripts\python tools\build.py
```

**5. Cài hoặc gỡ** mod. Lệnh chỉ ghi/xoá `<dữ liệu người dùng>\addon\zz_VietHoa\` (chép vào thư mục tạm rồi
đổi chỗ, nên chép hỏng không làm mất bản đang cài); `--build-dir` và `--data-dir` đổi nguồn/đích.

```powershell
.\.venv\Scripts\python tools\install.py install
```

```powershell
.\.venv\Scripts\python tools\install.py uninstall
```

`translations/poc/` chứa các mục dịch thử nghiệm dùng một lần (proof-of-concept) để thử trong game;
`check` và `build` chỉ đọc `translations/vi/`, nên các mục này không đi vào bản build.

## Cài phông trên máy mới

[Thư mục phông](build/fonts) có sẵn bốn mặt Droid Serif và Trajan Pro Bold đã Việt hoá.
[Xem mẫu chữ](build/fonts/font-preview.png). Đóng game, dùng Python đã cài các gói ở mục Bắt đầu
và trỏ `SUNLESS_GAME_DIR` đến bản Steam Windows 3.0.0.31.

```powershell
.\.venv\Scripts\python tools\patch_fonts.py install
.\.venv\Scripts\python tools\patch_fonts.py verify
```

Trình cài lấy năm phông từ Git và ghép vào chín vị trí trong tài nguyên của game.
Bản sao gốc nằm tại `<thư mục game>\zz_VietHoa.resources.original`.
Chạy `.\.venv\Scripts\python tools\patch_fonts.py restore` để khôi phục.
Nếu máy đang dùng plugin giao diện cũ ép phông Windows, cần cập nhật plugin hoặc gỡ bằng
`.\.venv\Scripts\python tools\ui_install.py uninstall`.

Chỉ cần Việt Font Kit khi chỉnh thiết kế dấu. Cài `requirements-fonts.txt`, chạy
`tools\patch_fonts.py build --kit D:\Tools\viet-font-kit` rồi dùng `install --from-build` để thử bản tự dựng.

## Kiểm thử

```powershell
.\.venv\Scripts\python -m pytest
```

`pytest.ini` đặt `pythonpath = tools`. Test đánh dấu `game` chạy trên dữ liệu thật ở `SUNLESS_DATA_DIR`
và tự bỏ qua nếu không có `entities\events.json`. Chạy riêng hoặc bỏ qua chúng:

```powershell
.\.venv\Scripts\python -m pytest -m game
```

```powershell
.\.venv\Scripts\python -m pytest -m "not game"
```

Test cài/gỡ chỉ dùng thư mục tạm, không đụng thư mục dữ liệu thật của game.

## Bản quyền

*Sunless Sea* thuộc về Failbetter Games. Bản Việt hoá là mod phi thương mại của người hâm mộ,
yêu cầu người chơi sở hữu bản game hợp lệ.
