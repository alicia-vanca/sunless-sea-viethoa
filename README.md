# Sunless Sea – Việt hoá

Dự án Việt hoá *Sunless Sea: Zubmariner* (bản Steam v3.0.0.31, Unity 6000.3.2, Mono).

Bản dịch được phát hành dưới dạng **mod addon** đặt trong thư mục dữ liệu người dùng của game,
kèm bản vá font hỗ trợ tiếng Việt và phần dịch giao diện. Repo **không** chứa dữ liệu gốc của game
hay mã dịch ngược: mọi thứ đó được trích ra máy cục bộ bằng các script trong `tools/`.

## Tài liệu

- [docs/khao-sat.md](docs/khao-sat.md): kết quả khảo sát kỹ thuật (cấu trúc dữ liệu, cơ chế addon, font, rủi ro).
- [docs/ke-hoach.md](docs/ke-hoach.md): kế hoạch thực hiện theo giai đoạn.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `docs/` | Khảo sát, kế hoạch, sau này là thuật ngữ và văn phong |
| `tools/` | Script khảo sát, trích chữ, đóng gói addon, vá font |
| `translations/` | File dịch (nguồn của bản Việt hoá) |
| `build/` | Kết quả build: addon và font đã vá (không commit) |

## Đường dẫn liên quan

| | Mặc định | Biến môi trường để đổi |
|---|---|---|
| Thư mục game | `D:\Personal\Steam\steamapps\common\SunlessSea` | `SUNLESS_GAME_DIR` |
| Dữ liệu người dùng | `%USERPROFILE%\AppData\LocalLow\Failbetter Games\Sunless Sea` | `SUNLESS_DATA_DIR` |
| Thư mục mod | `<dữ liệu người dùng>\addon\zz_VietHoa\` | |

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

## Bản quyền

*Sunless Sea* thuộc về Failbetter Games. Bản Việt hoá là mod phi thương mại của người hâm mộ,
yêu cầu người chơi sở hữu bản game hợp lệ.
