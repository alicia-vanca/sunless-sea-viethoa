# Kết quả Plan 03 – Dịch nội dung

## Phạm vi

Bản Steam 3.0.0.31 có 27.785 mục. Sau 391 mục đã chốt tại G2, còn 27.394 mục thuộc 1.963 ngữ cảnh, tổng cộng 493.576 từ nguồn. Mỗi mục được nhận diện bằng khóa và mã băm của câu gốc.

Bộ chia giữ nguyên cây truyện, tách từng nhóm và giới hạn mỗi lô ở 6.000 từ. Dữ liệu thực tế có 136 nhóm nên cần 180 lô. Lô lớn nhất có 5.997 từ. [Bảng tiến độ](../../../translations/batches.tsv) ghi điểm từng lô theo [quy trình](../../quy-trinh.md).

## Kiểm tra nhất quán

Số mục và từ dưới đây tính lũy kế từ sau G2. Cột câu trùng ghi số nhóm còn bản dịch khác nhau ngoài chủ ý sau khi rà.

| Mốc G4 | Mục chốt | Từ nguồn | Câu trùng | Kết quả |
| --- | ---: | ---: | ---: | --- |
| 10 | 1.296 | 14.730 | 0 | Đã đồng bộ Phụ Tá Rattus Faber trong mô tả máy phóng chuột và hai bậc kết quả đấu tay đôi. |

### Mốc 10

- Khớp toàn bộ khóa và mã băm. Không có lỗi, câu lỗi thời hoặc dòng mồi quá dài.
- Trước khi hiệu đính, có 115 cảnh báo thuật ngữ trên 97 khóa, trong đó 32 cảnh báo thuộc lô thử. Đã sửa cụm tên phụ tá ở mục 110531 cho khớp với mục 110532. Những trường hợp còn lại dùng nghĩa thường, tên rút gọn đã ghi trong bảng thuật ngữ hoặc cách diễn đạt phù hợp với câu.
- Đối chiếu riêng từng bậc trong trường nhiều giá trị đã tìm ra hai chỗ lệch mà phép so cả trường không phát hiện. Mục 118495 và 118737 nay khớp ở bậc 25 và 30. Các bậc khác giữ nghĩa riêng của từng câu.
