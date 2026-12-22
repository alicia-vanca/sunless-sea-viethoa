# Kết quả Plan 03 – Dịch nội dung

## Phạm vi

Bản Steam 3.0.0.31 có 27.785 mục. Sau 391 mục đã chốt tại G2, còn 27.394 mục thuộc 1.963 ngữ cảnh, tổng cộng 493.576 từ nguồn. Mỗi mục được nhận diện bằng khóa và mã băm của câu gốc.

Bộ chia giữ nguyên cây truyện, tách từng nhóm và giới hạn mỗi lô ở 6.000 từ. Dữ liệu thực tế có 136 nhóm nên cần 180 lô. Lô lớn nhất có 5.997 từ. [Bảng tiến độ](../../../translations/batches.tsv) ghi điểm từng lô theo [quy trình](../../quy-trinh.md).

## Kiểm tra nhất quán

Số mục và từ dưới đây tính lũy kế từ sau G2. Cột câu trùng ghi số nhóm còn bản dịch khác nhau ngoài chủ ý sau khi rà.

| Mốc G4 | Mục chốt | Từ nguồn | Câu trùng | Kết quả |
| --- | ---: | ---: | ---: | --- |
| 10 | 1.296 | 14.730 | 0 | Đã đồng bộ Phụ Tá Rattus Faber trong mô tả máy phóng chuột và hai bậc kết quả đấu tay đôi. |
| 20 | 2.596 | 28.755 | 0 | Đã đồng bộ bốn câu ở các bậc riêng, tên phu trạm ở Nuncio và bọn Phá Tàu ở Wrack. |
| 30 | 4.705 | 69.031 | 0 | Đã sửa năm dòng mồi và tên Người Bạn Vắng Mặt ở hai bậc kết quả trong cả hai trường. |
| 40 | 6.999 | 114.820 | 0 ở các lô đã chốt | Đã đối chiếu 330 khóa và 408 lượt cảnh báo. Các cảnh báo kỹ thuật và 16 nhóm câu trùng còn lại đều nằm ở lô đang mở. |

### Mốc 10

- Khớp toàn bộ khóa và mã băm. Không có lỗi, câu lỗi thời hoặc dòng mồi quá dài.
- Trước khi hiệu đính, có 115 cảnh báo thuật ngữ trên 97 khóa, trong đó 32 cảnh báo thuộc lô thử. Đã sửa cụm tên phụ tá ở mục 110531 cho khớp với mục 110532. Những trường hợp còn lại dùng nghĩa thường, tên rút gọn đã ghi trong bảng thuật ngữ hoặc cách diễn đạt phù hợp với câu.
- Đối chiếu riêng từng bậc trong trường nhiều giá trị đã tìm ra hai chỗ lệch mà phép so cả trường không phát hiện. Mục 118495 và 118737 nay khớp ở bậc 25 và 30. Các bậc khác giữ nghĩa riêng của từng câu.

### Mốc 20

- Khớp toàn bộ khóa và mã băm. Không có lỗi, câu lỗi thời, dòng mồi quá dài hay câu trùng lệch bản dịch khi so cả trường. Đã rà 255 cảnh báo thuật ngữ, trong đó 146 lượt thuộc các mục mới hoặc đã thay đổi từ mốc 10.
- Đã thống nhất hai kết quả trên Đảo Pigmote ở 109947 và 109948, tình trạng thư bị bóc ở 127591 và bóng chập chờn ở 127661. Sau khi sửa, đối chiếu riêng từng bậc không còn câu trùng dịch khác nhau.
- Cấu hình bản 3.0.0.31 dùng tên `PlayerInit` để tìm persona 3950 khi tạo nhân vật. Cần giữ nguyên trường tên và chỉ dịch mô tả. Bước kiểm tra và đóng gói đều chặn việc đổi tên này hoặc dùng nó cho persona khác. Ba mục liên kết 5239, 5254 và 5275 lấy tên Việt theo vật phẩm mà chúng cấp.

### Mốc 30

- Toàn bộ khóa và mã băm khớp với mốc gốc. Không có lỗi, câu lỗi thời, dòng mồi quá dài hoặc câu trùng lệch bản dịch khi so cả trường. 743 cảnh báo thuật ngữ gồm 54 ở lô thử, 640 ở các lô đã chốt và 49 ở các bản nháp.
- Đã đọc 451 lượt mới hoặc thay đổi trên 351 khóa thuộc phần đã duyệt. Các dòng mồi 143360, 154733, 154822, 182215 và 154841 nay giữ đủ danh hiệu, địa danh hoặc tên danh sách được nhắc đến trong truyện. Cả năm dòng đều dài tối đa 70 ký tự.
- Đối chiếu hai nhánh 139907 và 141590 cho thấy người bạn được đưa về Venderbight chính là Người Bạn Vắng Mặt. Đã thống nhất danh hiệu trong lời báo thay đổi và mô tả bậc 150, 160 của mục 109635.

### Mốc 40

- Đối chiếu 40 lô gồm các lô 1–39 và lô 43 theo thứ tự bảng, tổng cộng 6.999 khóa và 114.820 từ nguồn. Tất cả mã băm khớp mốc ban đầu. Lúc kiểm tra đã có 42 lô chốt. Trạng thái hai lô 46 và 47 được tạm đưa về nhóm mở rồi phục hồi để giới hạn phạm vi đối chiếu ở 40 lô. Hai lô này vẫn có trong ảnh chụp kho dịch.
- Lượt rà bổ sung ngày 20/12 đã đọc đủ 408 cảnh báo thuật ngữ trên 330 khóa. Mục 180458 nói về người em gái nhờ tìm nỗi ân hận của anh mình. Mục 240996 cấp đúng vật phẩm 105976 nên lời kể và dòng mồi cùng dùng Rương Dài. Các dòng mồi 176028, 179008, 239728, 239755, 239988, 245698 và 256266 đã được chỉnh để giữ tên riêng, thế bài và chi tiết nhận diện. Những trường hợp còn lại dùng nghĩa thường, cách gọi rút gọn hoặc cách diễn đạt phù hợp với ngữ cảnh.
- 16 nhóm `INCONSISTENT_TM`, bốn lỗi xuống dòng, một lỗi thẻ, một dòng mồi quá dài và một chuỗi chưa dịch đều thuộc các lô đang mở. Đã ghi nhận để rà ở G3 của từng lô, chưa sửa chéo tệp đang do nhóm khác sở hữu.

### Mốc 50

- Đã đối chiếu 50 lô gồm các lô 1–40 và 42–51. Cả 9.919 khóa và 167.610 từ nguồn đều khớp mốc ban đầu. Cộng thêm 391 khóa đã duyệt ở G2, kho dịch có 10.310 khóa đã chốt.
- Trong 2.441 cảnh báo thuật ngữ, 618 lượt thuộc nháp. Với phần đã duyệt, 1.003 lượt khớp cả mã băm, bản dịch và danh sách từ đã rà ở mốc trước. Đã đọc 820 lượt còn lại trên 629 khóa. Đối thoại 230619 xác nhận Góa Phụ là cách gọi tắt của Góa Phụ Nhã Nhặn. Tại Hãn Quốc, tên gọi tắt của Thị Tộc Báo chỉ một phe. Lựa chọn 183787 nhắc tới Sợi Thần Kinh có thể đem bán.
- Đã hiệu đính 19 mục trong tám lô, gồm cả sáu lần chọn bộc lộ thân phận và hai kết quả trở lại buồng Thợ Cơ Khí. Sau sửa, các mục này đều khớp những câu gốc trùng trong phần đã chốt và không có lỗi kỹ thuật.
- Trong 15 nhóm câu trùng dịch khác nhau, bốn nhóm chỉ gồm mục đã chốt. Mục 150943 dùng chữ cái đầu trong dòng mồi của danh sách 16 tên. Hai mục 131645 và 131788 giữ nguyên lệnh đổi địa hình ở phần mô tả, dòng mồi diễn đạt ngắn bằng lời. Mục 138796 gọi tên Phương Bắc, còn 176755 và 178365 chỉ hướng đi trong rừng. Các nhóm còn lại có bản nháp, được chuyển về từng lô để đối chiếu trước khi duyệt. Hai cảnh báo sót tiếng Anh và ba dòng mồi dài đều thuộc lô đang mở.

### Mốc 60

- Đã đối chiếu đủ 12.137 khóa, tương ứng 211.965 từ nguồn trong 60 lô. Các lô bổ sung sau mốc 50 là 41, 52, 54, 56–59, 63, 65 và 73. Mã băm nguồn đều khớp. Cộng cả G2 có 12.528 khóa đã chốt.
- Có 3.380 cảnh báo thuật ngữ, gồm 804 lượt ở nháp, 1.657 lượt đã đối chiếu trước đó và 919 lượt mới trên 635 khóa. Đã phân biệt nghĩa thường của những từ chỉ ánh sáng, đôi mắt, nhóm nghệ sĩ, chức vụ và địa danh. Tên hãng trên nhãn rương ở 152840 dùng cùng dạng rút gọn như vật phẩm 105976 để vừa khung.
- Trong 26 nhóm câu trùng, bốn nhóm chỉ có mục đã chốt, vẫn là bốn trường hợp có chủ ý ở mốc 50. Đã đối chiếu các lô mở theo từng nhóm. Câu ở 187341 khớp với 185944, tên ở 189569 khớp với 128730. Mục 131657 chỉ người biến mất, còn 181960 nói về người tắt thở.
- Đã sửa 17 mục trong chín lô và kiểm lại các lô này. Thống nhất Vùng Rìa, cảnh binh và các câu mồi, sửa hai lần chạm trán dưới tàu Nocturne ở 167750 và 167763. Cả hai cảnh báo sót tiếng Anh đều trỏ vào từ “to” trong phép so sánh kích thước. Sáu câu mồi dài thuộc nháp các lô 75, 76 và 85.

### Mốc 70

- 70 lô gồm 14.608 khóa, ứng với 259.560 từ nguồn. Các lô mới là 53, 55, 60–62, 64, 67, 68, 71 và 74. Từ mốc này, bản chụp chỉ gồm những lô đã chốt và 391 khóa G2. Không có lỗi kỹ thuật, khóa lỗi thời hay câu mồi dài.
- Trong 3.746 cảnh báo thuật ngữ, 2.282 lượt khớp cả mã băm nguồn, bản dịch lẫn danh sách từ đã đối chiếu. Với 1.464 lượt mới trên 975 khóa, đã tách 288 lượt “before” chỉ thời gian, 1.005 lượt từ viết thường và 171 lượt cần xét riêng. Đối chiếu tên hiện trên giao diện xác nhận mục 109635 dùng Đích thay cho Mục Tiêu để vừa khung, vật phẩm 113966 dùng Đầy Nắng.
- Đã sửa 12 mục trong sáu lô, gồm tên dụng cụ nhà bếp, đá carnelian, ảo ảnh từ rong tơ duyên, người trông nom nhà thờ ở Low Barnet và các nhãn Quá Khứ, Đội Vệ Binh, Bưu Vụ. Kiểm lại từng lô không có lỗi.
- Sáu nhóm dịch khác nhau đều có chủ ý. Ngoài bốn trường hợp đã ghi ở mốc 50, “Biến mất” ở nút 131657 khác “Tắt thở” ở kết quả 181960. Ở 177175, người mua Ánh Mặt Trời đáp “Vâng” thay vì “Phải”. Hai cảnh báo sót tiếng Anh ở 155184 và 152314 đều là chữ “to” trong câu so sánh của tiếng Việt.

### Mốc 80

- Bản chụp 80 lô có 16.587 khóa, tương ứng 296.048 từ nguồn. Mười lô mới là 66, 72, 75–77, 79–82 và 85. Cả sáu nhóm câu trùng và hai cảnh báo sót tiếng Anh vẫn là các trường hợp đã xác minh ở mốc 70. Không có lỗi kỹ thuật, khóa lỗi thời hay câu mồi dài.
- Trong 4.285 cảnh báo thuật ngữ, 3.722 lượt đã đối chiếu. Có 563 lượt mới ở 421 khóa, gồm 51 lượt “before” chỉ thời gian, 398 lượt từ viết thường và 114 lượt xét riêng. Trò chơi ở Nook và Cuộc Chơi Sự Thật đều khác Ván Cờ trong lời kể của Cô Con Gái. Người Dẫn Vũ ở Chốn Ẩn Náu được gọi tắt theo vai trò.
- Đã sửa 14 mục trong bốn lô. Ba nhánh nhận diện Thuyền Trưởng của Bộ Bảy qua pho tượng của Mariam đều đã trả lại tên Arik. Đoạn đọc thư của Lorenzo giữ tên đầy đủ của Người Mơ Mộng Hoạt Bát. Câu mồi của Lính Đánh Thuê Tận Tâm tả đúng cử chỉ ôm má. Đã phân biệt ánh đèn glim với ánh sáng mờ, sửa tên Scintillack Xanh Lam và cách diễn đạt nỗi buồn của Bác Sĩ. Kiểm lại từng lô đạt.

### Mốc 90

- Đã đối chiếu 18.903 khóa, tương ứng 336.631 từ nguồn. Mười lô mới là 69, 70, 78, 83, 84, 86, 92, 93, 97 và 99. Không có lỗi kỹ thuật, khóa lỗi thời hay câu mồi dài.
- Trong 5.021 cảnh báo thuật ngữ, 4.186 lượt khớp các quyết định trước. 835 lượt mới ở 619 khóa gồm 52 liên từ chỉ thời gian, 527 trường hợp nghĩa thường và 256 lượt xét riêng. Phần lớn từ chỉ kho báu ở đảo và chiến lợi phẩm trên biển khác với Báu Vật dâng cho Thất Xà. Hai cảnh báo tiếng Anh vẫn là chữ “to” ở 155184 và 152314.
- Đã sửa 140 mục trong 12 lô, gồm 118 mục có dấu nháy cong. Đối chiếu các tên Cá Mập Bị Trói, Con Kênh, Nghệ Thuật Đổi Hình, Quán Cà Phê Ferstel và hai câu mồi chỉ đường đến chỗ Người Thừa Kế Cladery. Kiểm riêng các khóa sửa không có lỗi.
- Trong 12 nhóm câu trùng, đã thống nhất hai cặp dấu nháy, đoạn tả máu ánh lân tinh và câu mồi ở 153584. Ngoài sáu nhóm khác nhau có chủ ý ở mốc 70, lựa chọn 140724 nói về con tàu còn 137100 nói về một người. Dòng mồi 144201 rút gọn mô tả của chính kết quả đó.

### Mốc 100

- Đối chiếu bản lưu ở `ab9e6e2` với mốc G2, đủ 19.893 khóa và 354.336 từ nguồn. Không có lỗi kỹ thuật, khóa lỗi thời hay câu mồi dài. Hai cảnh báo tiếng Anh vẫn là chữ “to” ở 155184 và 152314.
- Trong 5.328 lượt cảnh báo thuật ngữ, 4.911 lượt khớp các quyết định trước. Xét thêm 417 lượt trên 285 khóa, gồm 37 liên từ chỉ thời gian, 287 lượt nghĩa thường và 93 lượt cần xem riêng. Đã sửa tên kho cất hàng, Con Kênh, loại tàu chở thuê, bánh nướng xốp, nấm bolet, thợ nấm và tên Người Học Việc Bền Bỉ. Thi Hào trong giấc mơ là Thi Hào Một Thuở.
- Trong 11 nhóm câu trùng, đã thống nhất tiêu đề hai kết quả 167911 và 167913. Giữ khác biệt giữa việc tìm thú tiêu khiển ở 180643 và cố tình đánh lạc hướng ở 259032. Câu mồi 187748 rút gọn động tác với tay về phía hộp. Tám nhóm còn lại giữ cách xử lý đã ghi ở các mốc trước.

### Mốc 110

- Bản lưu có 22.297 khóa và 397.928 từ nguồn. Không có lỗi kỹ thuật, mục lỗi thời hay câu mồi quá dài. Đã đọc thêm 1190 lượt cảnh báo thuật ngữ trên 787 trường có nội dung hoặc cách đối chiếu mới.
- Sửa công suất máy, Báo Cáo Cảng Tường Tận, quan khỉ, nghề thợ lặn Nook, tên Lorenzo và hai nút thả Blemmigan vào Undercrow. Giữ tên Con Gái Maybe. “Yên Bình” tả cảnh trên vách đá ở Đảo Thịt Cừu, không chỉ địa danh trên hải đồ. Các nhánh có cùng yêu cầu mười điều quan sát được xử lý chung ở mốc 130. Đã sửa 18 trường trong 12 lô và kiểm lại từng lô.

### Mốc 120

- Bản lưu có 23.805 khóa và 425.763 từ nguồn. Không có lỗi kỹ thuật, mục lỗi thời hay câu mồi quá dài. Đã đọc thêm 539 lượt cảnh báo thuật ngữ trên 374 trường có nội dung hoặc cách đối chiếu mới.
- Đối chiếu người của Nhà Ngoại Giao với tên Đặc Vụ, câu nói về cơ hội thoát thân, cách gọi Đế chế của những Bàn tay và hai trường lèn băng quanh giường đứa trẻ tuyết. Giữ chữ thường khi nhắc chung đến hai đế quốc đối địch. Đã sửa 7 trường trong 4 lô và kiểm lại từng lô.

### Mốc 130

- Bản lưu có 25.132 khóa và 452.575 từ nguồn. Không có lỗi kỹ thuật, mục lỗi thời hay câu mồi quá dài. Đã đọc thêm 656 lượt cảnh báo thuật ngữ trên 416 trường có nội dung hoặc cách đối chiếu mới.
- Kiểm các biển chỉ đường, Năm Ngọn Tháp, Gương Chính, ngày về thăm con, lời Tay Đấm Mù và các nhánh thu thập điều quan sát. Đối chiếu các bản trùng khi đi lên khỏi Hàm Ngoác. Giữ hai cách diễn đạt ở 139575 do hai nhánh lần lượt nhắc tới tiền xu và cuộn giấy. Đã sửa 36 trường trong 15 lô và kiểm lại từng lô.

### Mốc 140

- Bản lưu có 25.830 khóa và 465.090 từ nguồn. Không có lỗi kỹ thuật, mục lỗi thời hay câu mồi quá dài. Đã đọc thêm 582 lượt cảnh báo thuật ngữ trên 337 trường có nội dung hoặc cách đối chiếu mới.
- Khôi phục hai câu bị lược ở 159503 về lũ cá sấu hai đầu rút lui và việc không ai bị thương. Sửa lời xác nhận tên, cách gặng hỏi, lớp lót trong ổ và lời kể về đám rước. Giữ “Zhuyện Biển” theo cách chơi chữ đã duyệt. Cảnh bị ong đốt đã được sửa riêng cùng Dơi Biển. Đã sửa 19 trường trong 14 lô và kiểm lại từng lô.

### Mốc 150

- Bản lưu có 26.349 khóa và 474.253 từ nguồn. Không có lỗi kỹ thuật, mục lỗi thời hay câu mồi quá dài. Đã đọc thêm 177 lượt cảnh báo thuật ngữ trên 126 trường có nội dung hoặc cách đối chiếu mới.
- Rà động tác cúi chào của Sư Tử và lời thì thầm bên lễ vật. Đối chiếu ba nhánh Low Barnet, giữ lời ngập ngừng về tư cách giáo sĩ và chi tiết bộ âu phục được cắt may khéo. Đã sửa 8 trường trong 3 lô và kiểm lại từng lô.

### Mốc 160

- Bản lưu có 26.479 khóa và 476.317 từ nguồn. Không có lỗi kỹ thuật, mục lỗi thời hay câu mồi quá dài. Đã đọc thêm 172 lượt cảnh báo thuật ngữ trên 102 trường có nội dung hoặc cách đối chiếu mới.
- Thống nhất chức danh Tư Tế ở các nghi lễ Nhà Nguyện Ánh Sáng. Giữ tên riêng Thầy Tu Tươi Cười khi xác định rõ nhân vật. So các nhánh lặp của Chủ Tiệm Thuốc Lá Cau Có, Arik, bác sĩ, Kẻ Tắt Nến và Máy Trưởng. Những câu ngắn như “Kia kìa!” được xét theo từng tình huống. Đã sửa 35 trường trong 14 lô và kiểm lại từng lô.

### Mốc 170

- Bản lưu có 26.922 khóa và 484.310 từ nguồn. Không có lỗi kỹ thuật, mục lỗi thời hay câu mồi quá dài. Đã đọc thêm 126 lượt cảnh báo thuật ngữ trên 89 trường có nội dung hoặc cách đối chiếu mới.
- Đối chiếu bốn nhánh ngọn lửa trong đèn tàu và tiếng kêu của thủy thủ với tên lửa Thánh Brendan. Sửa lời kể về nhà thờ Low Barnet, bệnh cháy hồn, mẩu tin của Vị Khách Đeo Kính và những mảnh xương được trưng bày. Giữ chi tiết đánh vào đầu Nhà Sư trong câu mồi ngắn. Đã sửa 11 trường trong 5 lô và kiểm lại từng lô.

### Mốc 180 và bản cài bàn giao

Đã chốt đủ 180 lô trên nhánh kế hoạch. Cả 27.785 mục trong kho đều ở trạng thái `final`, không còn đề xuất thuật ngữ chờ duyệt. Kết quả kiểm tra toàn kho ở mốc 180 không có lỗi kỹ thuật, mục lỗi thời hay câu mồi quá dài. Lượt biên tập cuối chưa khép lại. Đã có nhận xét về 26 nhóm câu trùng và 95 trong 186 trường cần đối chiếu thuật ngữ ở mốc này. Các đề xuất chưa duyệt được giữ ngoài bản cài.

Bản bàn giao dùng nội dung đến `776c93f` và giữ nguyên plugin, phông chữ cùng bảng giao diện đã cài. Công cụ áp dụng 27.775 mục và giữ 10 tên gốc để trò chơi tra cứu, gồm các mã 432, 102025, 102029, 102904, 102964–102968 và 111067. Không bỏ mục nào vì trạng thái, nhóm tên, mã băm cũ hoặc token. Dựng lại riêng tệp nội dung cho kết quả trùng từng byte với bản cài Steam. Mã SHA-256 của `content.bin` là `0e30bb402729bb974c9ff31b0ad4c4e76dd78182bfb3c7e56bbc55df21c2a046`.

Đã kiểm sáu trường trong gói cho Dơi Biển, hai nhánh lời người cha và Gã Rách Rưới. Lời người cha giữ nhịp đứt quãng, chỉ đổi “Phải biết” thành “Muốn biết”. Mã băm của 16 tệp trong thư mục lưu không đổi sau khi cài.

Bản thử giao diện mở rộng của Plan 04 đã phân loại 2.325 vị trí trong mã. Phiên thử bằng hồ sơ riêng ghi nhận 0 phương thức được vá nên chưa đưa phần này vào gói. Một số nhãn và thông báo vẫn có thể hiện tiếng Anh. Chưa chạy lại các cảnh trong game với bản nội dung cuối.

## Kiểm tra trong game

Ở bản thử đến lô 12, đã đối chiếu 1.734 mục đã duyệt với bản cài và mở bản lưu ở Tháp Thợ Săn. Ở độ phân giải 1920 × 1080, sáu chức vụ, tiêu đề nhóm trong nhật ký, mô tả Hoài Bão và Dặn Dò Thuyền Trưởng đều hiện đủ dấu, không tràn khung. Một số nhãn cố định như tên thẻ vẫn còn tiếng Anh. Bốn tệp lưu và thiết lập giữ nguyên mã băm sau lần thử này.

### Tạo thuyền trưởng ở lô 22

Cảnh mở đầu vẫn hiện khi game không tìm được thuộc tính để áp hiệu ứng vào vùng biển. Nhật ký lần thử đầu có lỗi `NullReferenceException` tại `QEffectOnEnter.ApplyQEffects` ngay sau khi vào Southern Archipelago. Cùng thao tác tạo ván mới trên dữ liệu gốc và bản đã sửa đều đi qua vùng này mà không báo lỗi. Cả ba lần chạy trực tiếp đều có cảnh báo khởi tạo dịch vụ Steam.

| Mã | Tên tra cứu | Bản dịch trong kho | Nơi sử dụng ở bản 3.0.0.31 |
| ---: | --- | --- | --- |
| 102029 | Hull | Thân Tàu | Đối tượng 30414, 30452, 32322 trong `resources.assets` và mã thiết lập Witherweed |
| 102025 | Terror | Kinh Hãi | Đối tượng 30316, 32272, 32491 |
| 111067 | Almost Safe | Gần Như An Toàn | Đối tượng 30283, 30442 |
| 432 | Luck | Vận May | Biểu tượng thử thách và cả hai thông báo kết quả may rủi |

Addon giữ tên tra cứu khi khớp cả mã lẫn tên gốc, kể cả trong tham chiếu. Mô tả và các bậc vẫn được dịch. Bản lô 22 có 3.062 mục đã duyệt, gồm 3.058 mục được áp dụng và bốn tên trên chờ lớp giao diện. Đối chiếu 1.291 đối tượng xuất ra và mã băm của cả mười tệp cài đều khớp. Có 59 mục không làm đổi nội dung gốc, trong đó tám mục thuộc đối tượng không cần xuất.

### Nhà Nguyện Ánh Sáng ở lô 29

Đã tải bản lưu thử tại cảng, chọn hưởng lộc Nhà Nguyện và đọc kết quả trên màn hình 1920 × 1080. Lựa chọn, lời thoại và mô tả hiện đủ dấu. Câu báo thay đổi chỉ số vẫn xen tiếng Anh, cần xử lý ở lớp giao diện. Bản cài có 4.773 mục đủ điều kiện trên 1.309 đối tượng. Đã đối chiếu 4.824 vị trí hiển thị của 4.765 khóa và 75 ngoại lệ.

Khi đóng bằng Alt+F4 trong trình đơn tạm dừng, nhật ký ghi một lỗi ở `HotkeyBar.Update` lúc hủy trình đơn. Lần đối chứng với cùng bản lưu trên dữ liệu gốc trả về một kết quả truyện khác và không có lỗi lúc đóng. Cần kiểm thêm trước khi kết luận nguyên nhân. Sau lần thử đã phục hồi bản lưu tự động và kiểm lại mã băm của cả bốn tệp gốc.
