# Sunless Sea – Việt hoá

Dự án Việt hoá *Sunless Sea: Zubmariner* (bản Steam v3.0.0.31, Unity 6000.3.2, Mono).

## Áp dụng bản Việt hoá

Đóng game, nhấp đúp [CapNhatVietHoa.cmd](CapNhatVietHoa.cmd) ở thư mục dự án, rồi mở game từ Steam
khi thấy **Đã áp dụng và xác minh**. Chạy lại file này mỗi khi cập nhật bản dịch.
Máy phát triển cần môi trường Python ở `.venv`, trình biên dịch C# của .NET Framework và BepInEx 5 x64
đã cài trong thư mục Sunless Sea. Chạy game ít nhất một lần để có dữ liệu gốc.

Một plugin trong `BepInEx/plugins/VietHoa/` xử lý cả nội dung, giao diện và phông chữ.
Nếu cập nhật thất bại, công cụ trả lại đúng các tệp đang cài.
Để tắt bản dịch, đóng game và chuyển thư mục `VietHoa` ra ngoài `BepInEx/plugins`.

## Tài liệu

- [Cơ chế plugin](#cơ-chế-plugin)
- [docs/khao-sat.md](docs/khao-sat.md): kết quả khảo sát kỹ thuật (cấu trúc dữ liệu, cơ chế addon, font, rủi ro).
- [docs/ke-hoach.md](docs/ke-hoach.md): kế hoạch thực hiện theo giai đoạn.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `docs/` | Khảo sát, kế hoạch, sau này là thuật ngữ và văn phong |
| `tools/` | Công cụ dịch, kiểm tra, dựng mod và mã C# của plugin |
| `tests/` | Test pytest của `tools/` (fixture tự viết, không chứa chữ của game) |
| `glossary/` | Bảng thuật ngữ `thuat-ngu.tsv` |
| `translations/` | File dịch (nguồn của bản Việt hoá); `translations/vi/` là kho dịch thật, `translations/poc/` xem bên dưới |
| `build/` | Bản dựng của mod, khung dựng và phông đã Việt hoá. GitHub Actions cần cả ba |

## Đường dẫn liên quan

| | Mặc định | Biến môi trường để đổi |
|---|---|---|
| Thư mục game | `D:\Personal\Steam\steamapps\common\SunlessSea` | `SUNLESS_GAME_DIR` |
| Dữ liệu người dùng | `%USERPROFILE%\AppData\LocalLow\Failbetter Games\Sunless Sea` | `SUNLESS_DATA_DIR` |
| Thư mục mod | `<thư mục game>\BepInEx\plugins\VietHoa\` | |

Dùng dữ liệu của đúng tài khoản Windows chạy game. Plugin đọc JSON từ thư mục dữ liệu của Unity.
Hai biến môi trường dưới đây dùng cho công cụ Python khi dựng và kiểm tra bản sao thử nghiệm.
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

## Quy trình dịch và dựng mod

Chạy từ thư mục gốc repo, sau khi game đã chạy ít nhất một lần (để có JSON ở `SUNLESS_DATA_DIR`).
Thứ tự thực hiện là trích chữ, dịch, kiểm tra rồi cập nhật mod.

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

**4. Cập nhật mod** bằng `CapNhatVietHoa.cmd` hoặc chạy lệnh tương đương sau.

```powershell
.\.venv\Scripts\python tools\mod.py apply
```

Dùng `tools\mod.py build` để chỉ dựng vào `build\BepInEx\plugins\VietHoa\`.
Dùng `tools\mod.py verify` để đối chiếu bản cài với bản dựng và kiểm tra tài nguyên gốc.
Bản dựng dùng các mục nội dung `reviewed` và `final` còn khớp câu gốc. Các mục thử trong
`translations/poc/` nằm ngoài kho dịch chính.

**5. Phát hành.** Mỗi lần push thay đổi lên `main`, GitHub Actions tự ghép bản dịch vào mod, chạy kiểm thử
rồi tạo release `v1.0.N` kèm tệp zip ([phat-hanh.yml](.github/workflows/phat-hanh.yml)). Gói có nội dung giống
bản trước thì không tạo release mới. Có thể chạy tay ở thẻ Actions của repo.

Trên Windows, cả `tools/frame.py` và `tools/mod.py build` đều dùng khung trong `build/frame/` và chạy được
khi chưa cài game. Khi sửa bản dịch hoặc `tools/ui/*.cs`, chỉ cần commit tệp nguồn đã sửa.
Nếu mã C# thay đổi, công cụ tự tải Roslyn, BepInEx và các thư viện tham chiếu Unity bằng `curl.exe`,
kiểm tra SHA-256 rồi lưu vào `work/plugin-packages/` để dùng lại. Gói phát hành chỉ chứa mod và hướng dẫn.

Khi đổi phông, đổi bảng vị trí giao diện, thêm hoặc bớt mục dịch hay cập nhật game, chạy
`tools/mod.py refresh` trên máy có game rồi commit cả `build/` để cập nhật khung.
Vẫn nên chạy `tools/check.py` trước khi commit vì Actions không có câu gốc để soát đủ các lỗi.

Để tự đóng gói trên máy, lệnh sau tạo `dist\SunlessSea-VietHoa-1.0.zip`, kèm hướng dẫn cài đặt
trong [docs/phat-hanh](docs/phat-hanh). Thư mục `dist/` không được commit.

```powershell
.\.venv\Scripts\python tools\release.py 1.0
```

## Cơ chế plugin

| Tệp | Vai trò |
|---|---|
| `VietHoa.dll` | Plugin BepInEx 5 dùng Harmony để can thiệp khi đọc nội dung và hiển thị chữ. |
| `content.tsv` | Bản dịch của từng câu trong dữ liệu game. Mỗi câu được nhận ra bằng mã của `Id` đối tượng, tên trường và câu gốc. |
| `display.tsv` | Quy tắc giao diện theo đường dẫn đối tượng Unity. Chuỗi DLL chưa xác định vị trí được báo riêng khi dựng. |
| `fonts.bundle` | Chín đối tượng phông Unity tạo từ [năm mặt chữ Việt](build/fonts), giữ cỡ và liên kết phông. |
| `VietHoa.json` | Mã băm bốn tệp trên để kiểm tra khi cập nhật. |

`tools/build.py` giữ quy tắc áp bản dịch, gồm xử lý tên quality, token và các bản sao nhúng. Plugin thay chuỗi trong kết quả `FileHelper.ReadTextFile` trước khi game đọc JSON.
Game vẫn nạp addon khác theo thứ tự của nó. Addon thay cùng đối tượng có thể ghi đè bản dịch.
Khi game thêm hoặc sửa câu nào thì câu đó hiện tiếng Anh, các câu còn lại vẫn là tiếng Việt. Số câu gốc đã đổi được ghi
trong `BepInEx/LogOutput.log`. Lúc đó hãy dịch bù rồi dựng lại mod. Công cụ hiện nhắm đến bản Steam Windows 3.0.0.31.

Muốn vẽ lại năm mặt chữ thì cài `requirements-fonts.txt`, chạy `tools\viet_fonts.py` rồi dựng lại mod.
[Xem mẫu phông](build/fonts/font-preview.png).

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
