# Plan 04 – Phông chữ và giao diện

Thực hiện song song với [Plan 03](2026-12-19-03-dich-noi-dung.md) theo [quy trình chung](../../quy-trinh.md). Dữ liệu thử là bản Windows 64 bit 3.0.0.31. Mục tiêu là dùng được cả trình đơn, các trang sổ, ô chú giải, thông báo trên biển và phần tạo nhân vật bằng tiếng Việt.

## 1. Trích và kiểm

- Lưu từng vị trí có chữ trong tài nguyên theo tên tệp và mã đối tượng. Giữ cả vị trí lặp. Với văn bản tạo từ mã, ghi nơi sử dụng và nhận diện chuỗi bằng mã băm. Chữ gốc chỉ ở trong `work/`.
- Rà riêng chữ mẫu, đường dẫn, tên đối tượng, phím, số và lời người chơi thực sự thấy. Mỗi ngoại lệ cần có lý do. Đối chiếu mốc gốc khi cập nhật trò chơi.
- Dịch tay theo màn hình và vai trò. Rà độc lập trước khi đóng gói. Kiểm mã băm, thẻ, đối số, dòng trống, trạng thái, tên trùng và chuỗi chưa phân loại.

## 2. Lớp hiển thị

- Thử bộ nạp phiên bản 5 trên bản game dùng Mono. Dùng phần mở rộng riêng cho chữ được vẽ và phép đo kích thước. Cần phân biệt nhãn, tên tra cứu và dữ liệu do người chơi nhập. Mọi bản dịch đều lấy từ từ điển cục bộ đã duyệt.
- Giữ tên nội bộ cho bốn thuộc tính ở [kết quả Plan 03](2026-12-19-03-dich-noi-dung-ket-qua.md). Áp dụng cách gọi trong kho dịch lên nhãn, chú giải và thông báo. Kiểm số ít, số nhiều, phím thay thế, giá tiền, màu, dấu và ngắt dòng.
- Chỉ thay chữ của thành phần được nhận diện. Không thay đổi tên trong bản lưu, phép thử điều kiện, tên tài nguyên hay thông tin người chơi nhập.

## 3. Phông chữ

- Thử Noto Serif cho thân bài và một họ chữ hoa nhỏ có đủ dấu cho tiêu đề, bản đồ. Kiểm toàn bộ chữ Việt hoa và thường, các ký hiệu đặc thù và các kiểu nghiêng, đậm. So độ rộng, đường cơ sở và cỡ chữ thật trong game.
- Ưu tiên nạp phông lúc hiển thị nếu giữ được các kiểu chữ. Nếu phải thay dữ liệu phông trong tài nguyên, sao lưu bản gốc, kiểm mã băm và thử khôi phục trước khi dùng.

## 4. Cài đặt và nghiệm thu

- Đóng gói kèm giấy phép, hướng dẫn cài, gỡ và phục hồi. Xác minh phiên bản, tránh ghi đè tệp của phần mở rộng khác, dừng khi game đang chạy. Kiểm trên thư mục tạm trước khi thử trên bản Steam.
- Chạy qua trình đơn, tùy chọn, tạo nhân vật, tải lại, khoang hàng, nhật ký, sĩ quan, cửa hàng, xưởng tàu, rời cảng, cập cảng và chiến đấu. So nhật ký lỗi với bản gốc. Chụp lại cảnh có lựa chọn dài và văn bản trộn định dạng.
- Kiểm lại sau khi gỡ và cài lại. Xác nhận dữ liệu người chơi có thể phục hồi. Ghi màn hình và độ phân giải đã thử, những vị trí còn sót và giới hạn của bản phát hành.
