using System;
using System.Collections.Generic;
using System.Globalization;

namespace VietHoa
{
    // Câu thay cho phần bị trống sau "Mở khóa khi ... là:". Chỉ gồm những câu đã được duyệt.
    public static class LevelText
    {
        private const int Sweetheart = 109523, Magician = 109228;

        // Viết như mô tả mức của game: "mức|câu~mức|câu". Mỗi câu dùng từ mức của nó đến trước mức kế tiếp;
        // riêng câu ở mức 0 chỉ dùng khi điều kiện đòi đúng mức 0.
        private static readonly Dictionary<int, string> Levels = new Dictionary<int, string>
        {
            { 102973, "2|Có những câu chuyện đang đợi bạn ở cảng kế tiếp" },
            { 108748, "1|Bạn có một Hòm Của Lạ" },
            { 108750, "9|Bạn có một Khối Khó Coi" },
            { 109124, "0|Bạn chưa biết gì về Tháp Thợ Săn~50|Bạn đã lục lọi đống hoang tàn ở Tháp Thợ Săn" },
            { 109228, "0|Bạn chưa tìm hiểu về Ảo Thuật Gia~1|Ảo Thuật Gia cần một Hình Rắn~10|Ảo Thuật Gia cần người giúp ở Hãn Quốc~20|Ảo Thuật Gia muốn đến Khu Phố Lãng Quên~30|Bạn đã tìm được đường vào Khu Phố Lãng Quên~31|Bạn đã nghe kế hoạch của Ảo Thuật Gia~50|Ảo Thuật Gia đã làm xong kế hoạch của mình" },
            { 109229, "0|Bạn chưa tìm hiểu về Bác Sĩ Bị Ám~2|Bạn đã dùng bữa đôi lần với Bác Sĩ Bị Ám~10|Bác Sĩ Bị Ám đã khác xưa..." },
            { 109471, "1|Bạn biết đôi điều về ba vị thần biển" },
            { 109508, "0|Bạn chưa đón người lạ nào lên tàu" },
            { 109509, "0|Thần Đá chưa để mắt tới bạn" },
            { 109513, "0|Thần Muối chưa để mắt tới bạn~1|Thần Muối đã để mắt tới bạn" },
            { 109552, "0|Thần Bão chưa để mắt tới bạn" },
            { 109672, "0|Bạn chưa nhận lời" },
            { 109755, "0|Bạn chưa nhận Cái Chạm của Phương Nam" },
            { 109759, "0|Chưa có chuyện gì xảy ra~1|Đã có chuyện xảy ra" },
            { 109775, "11|Bạn đã chở nhiều chuyến Đá Nhân Sư~100|Giao Đá Nhân Sư đến Miếu Thờ Thánh Joshua, London~151|Bạn đã giao chuyến Đá Nhân Sư cuối cùng" },
            { 109777, "0|Bạn chưa có con" },
            { 109948, "7|Tình thế trên Đảo Pigmote đã thay đổi" },
            { 109961, "0|Bạn chưa báo cáo về Trạm III" },
            { 110063, "0|Bạn chưa tìm hiểu về Đầu Bếp Cá Quấn Băng" },
            { 110310, "0|Bạn chưa có mối giao hảo với quán cà phê ở Vienna" },
            { 110362, "5|Học Giả Đáng Ngại mời bạn ghé thăm bà ta (ông ta chăng?)" },
            { 110447, "1|Bạn đã chống lại chư thần" },
            { 110461, "0|Bạn chưa khảo sát Chân Trời Khát Khao~1|Bạn đã khảo sát Chân Trời Khát Khao" },
            // Game còn sót điều kiện mức 10 ở các màn thắng trận, trong khi thẻ này chỉ có mức 0 đến 3.
            { 110467, "0|Bạn chưa có phó vương~10|Lựa chọn này không bao giờ mở được" },
            { 111694, "0|Bạn chưa tìm hiểu về Nhà Vận Động Nhanh Nhảu~4|Bạn đã quyết giúp Nhà Vận Động Nhanh Nhảu tìm những thứ bà ta cần" },
            { 112662, "0|Bạn chưa tìm hiểu về Nữ Phiêu Lưu Giáo Quốc~2|Bạn đã dùng bữa đôi lần với Nữ Phiêu Lưu" },
            { 112663, "0|Bạn chưa tìm hiểu về Tay Pháo Bất Trị" },
            { 112664, "0|Bạn chưa tìm hiểu về Con Gái Maybe" },
            { 112665, "0|Bạn chưa tìm hiểu về Kẻ Lạc Loài Xà Cừ" },
            { 112666, "0|Bạn chưa tìm hiểu về Người Thừa Kế Cladery" },
            { 112667, "0|Bạn chưa tìm hiểu về Hoa Tiêu Nhiễm Ấn Chú" },
            { 112668, "0|Bạn chưa tìm hiểu về Kẻ Lưu Vong Carnelian~21|Bạn đã trả lời câu hỏi của Kẻ Lưu Vong" },
            { 112669, "0|Bạn chưa tìm hiểu về Thợ Cơ Khí Không Biết Mệt" },
            { 112677, "0|Bạn không dan díu với ai" },
            { 112704, "6|Nguyên Lý muốn tan biến và xin bạn giúp~20|Bạn đã tìm đủ quân cờ" },
            { 113266, "0|Bạn chưa khảo sát Visage~1|Bạn đã khảo sát Visage" },
            { 114127, "0|Chưa hồi phục" },
            { 114230, "0|Bạn chưa có Hậu Duệ" },
            { 114879, "0|Vua Đáy Biển chưa trao cho bạn thứ gì" },
            { 114892, "0|Vua Đáy Biển không đòi Quả Cây Bất Tử~1|Vua Đáy Biển đòi Quả Cây Bất Tử" },
            { 114893, "0|Vua Đáy Biển không đòi Khách Tự Nguyện~1|Vua Đáy Biển đòi một vị Khách Tự Nguyện" },
            { 114906, "0|Vua Đáy Biển không đòi nghe về cái chết của kẻ già nhất~1|Vua Đáy Biển muốn nghe kể về cái chết của kẻ già nhất" },
            { 114907, "0|Vua Đáy Biển không đòi Kỳ Tích Khoa Học~1|Vua Đáy Biển đòi một Kỳ Tích Khoa Học" },
            { 114908, "0|Vua Đáy Biển không đòi Ánh Trời~1|Vua Đáy Biển đòi Ánh Trời" },
            { 114910, "0|Vua Đáy Biển không đòi Tim Huyền Thoại~1|Vua Đáy Biển đòi một quả Tim Huyền Thoại" },
            { 115590, "1|Bạn đã khảo sát Thành Vua Đáy Biển" },
            { 115729, "1|Con Gái Maybe vẫn chưa tìm mẹ ở Irem" },
            { 115730, "1|Con Gái Maybe vẫn chưa tìm mẹ ở Chelonate" },
            { 115731, "1|Con Gái Maybe vẫn chưa tìm mẹ trên Đảo Mèo" },
            { 115732, "1|Con Gái Maybe vẫn chưa tìm mẹ ở Bóng Khả Hãn" },
            { 115733, "1|Con Gái Maybe vẫn chưa tìm mẹ ở Naples" },
            { 115734, "1|Con Gái Maybe vẫn chưa tìm mẹ ở Whither" },
            { 115735, "1|Con Gái Maybe vẫn chưa tìm mẹ ở Cảng Carnelian" },
            { 115739, "0|Bạn chưa giới thiệu Con Gái Maybe với Bà Áo Tím" },
            { 115957, "0|Bạn chưa cướp phá chốn linh thiêng" },
            { 115959, "0|Thợ Cơ Khí Không Biết Mệt chưa nhờ bạn tìm ông ta" },
            { 115965, "0|Bạn chưa tìm hiểu về Hiền Nhân Gây Bất An" },
            { 115979, "0|Bạn chưa tìm ra Hoài Bão này" },
            { 116074, "0|Chưa có giao hảo nào" },
            { 116078, "0|Bạn chưa hỏi Học Giả về chiếc hòm" },
            { 116379, "0|Vương quốc chưa có tên" },
            { 117205, "0|Bạn chưa xướng cái tên rực cháy" },
            { 118474, "40|Thợ May đã tự nhiên như ở nhà~90|Thợ May đã gặp lại một người bạn cũ" },
            { 118475, "41|Thi Sĩ Hải Tặc rủ bạn xăm hình cho nhau" },
            { 118968, "0|Sử Gia Khắc Xương chưa nhờ gì bạn" },
            { 120961, "0|Chưa có quốc gia nào ra đời~12|Đảo Pigmote sắp đứng trước ngã ba đường" },
            { 123497, "55|Đưa Ngài Bao Tải đến Chân Trời Khát Khao" },
            { 123505, "0|Bạn chưa trò chuyện với Đứa Trẻ Tuyết" },
            { 123507, "0|Chưa có chuyện gì" },
            { 124612, "120|Bạn được mời đến uống rượu với Gã Vui Tính" },
            { 124647, "0|Đảo Thịt Cừu chưa có gì khác lạ" },
            { 126002, "0|Tàu chưa thể lặn như tàu ngầm" },
            { 127498, "10|Báo cho Nhà Từ Thiện Dữ Dằn biết tin về chồng bà ta" },
            { 128424, "0|Bạn chưa nhận lời tìm sự tích anh hùng" },
            { 128513, "1|Tìm Lytton ở Wrack, Thành Phố Lạc Thú" },
            { 128514, "1|Tìm Lytton ở Scrimshander, Thành Phố Tưởng Niệm" },
            { 128515, "1|Tìm Lytton ở Chốn Ẩn Náu, Thành Phố Nương Thân" },
            { 128516, "1|Tìm Lytton ở Anthe, Thành Phố Hoa" },
            { 128517, "1|Tìm Lytton ở Dahut, Thành Phố Bình Yên" },
            { 128518, "1|Tìm Lytton ở Nook, Thành Phố Tự Do" },
            { 128519, "1|Tìm Lytton ở Aigul, Thành Phố Tiếc Nuối" },
            { 128520, "1|Bạn đang tìm Lytton" },
            { 128889, "0|Bạn đã bắt đầu bày mưu đánh bại quân đội của Trưởng Lão~1|Tìm cách đánh bại quân đội của Trưởng Lão" },
            { 128890, "0|Bạn đã bắt đầu bày mưu phá thủng tường thành Nidah~1|Tìm cách phá thủng tường thành Nidah" },
            { 128891, "0|Bạn đã bắt đầu tính kế đến Nidah~1|Tìm cách đến Nidah" },
            { 128924, "0|Batuk không còn thờ ơ~1|Batuk chăm chú lắng nghe bạn nói~3|Batuk làm ra vẻ thờ ơ, nhưng bạn biết ông ta vẫn lắng nghe" },
            { 128942, "10|Bạn đã lặn vào con ngươi~20|Có kẻ trông thấy bạn" },
        };

        // Trả về null nếu không có câu nào được duyệt cho khoảng mức ấy.
        public static string Describe(int quality, int? min, int? max)
        {
            int low = min ?? 0;
            if (quality == Sweetheart) return DescribeSweetheart(low, max);
            // Khoảng này gồm mọi giai đoạn, không riêng chuyện Hình Rắn ở mức 1.
            if (quality == Magician && low == 1 && max >= 100) return "Bạn đã tìm hiểu về Ảo Thuật Gia";
            // Lựa chọn duy nhất đòi khoảng này còn cần thẻ Ảo Thuật Gia Thận Trọng, chỉ có khi ông ta bỏ kế hoạch.
            if (quality == Magician && low <= 0 && max == 40) return "Ảo Thuật Gia đã từ bỏ kế hoạch báo thù";
            string levels;
            if (!Levels.TryGetValue(quality, out levels)) return null;
            bool none = max <= 0;
            // Khoảng gồm cả mức 0 lẫn mức cao hơn thì không câu nào đúng cho cả hai.
            if (!none && low <= 0 && levels.StartsWith("0|", StringComparison.Ordinal)) return null;
            string found = null;
            foreach (var row in levels.Split('~'))
            {
                int bar = row.IndexOf('|');
                int level = Int32.Parse(row.Substring(0, bar), CultureInfo.InvariantCulture);
                if (none ? level == 0 : level > 0 && level <= Math.Max(low, 1)) found = row.Substring(bar + 1);
            }
            return found;
        }

        // Mỗi mốc 0, 1, 100 một dòng, như game liệt kê mô tả của các chỉ số khác.
        private static string DescribeSweetheart(int low, int? max)
        {
            var lines = new List<string>();
            if (low <= 0) lines.Add("Bạn chưa có người thương ở London");
            if (low < 100 && !(max < 1)) lines.Add("Bạn có một người thương ở London");
            if (!(max < 100)) lines.Add("Bạn từng có người thương ở London");
            return String.Join("\n- ", lines.ToArray());
        }
    }
}
