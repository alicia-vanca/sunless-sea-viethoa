using System;
using System.Reflection;
using HarmonyLib;

namespace VietHoa
{
    // Lỗi có sẵn của game: khi cảng không có cửa hàng, thẻ Cửa Hàng dọn nội dung và đổi tiêu đề
    // trang phải nhưng quên tiêu đề trang trái, nên tiêu đề của thẻ vừa xem còn sót lại.
    internal static class EmptyShop
    {
        private static MethodInfo book, title;
        private static Action<string> warn;

        internal static void Install(Harmony patches, Action<string> report)
        {
            warn = report;
            var provider = AccessTools.TypeByName("Sunless.Game.ApplicationProviders.ExchangeProvider");
            var show = provider == null ? null : AccessTools.DeclaredMethod(provider, "DisplayExchange");
            book = provider == null ? null : AccessTools.PropertyGetter(provider, "TheGazetteer");
            title = book == null ? null : AccessTools.Method(book.ReturnType, "SetLeftTitle", new [] { typeof(string) });
            if (show == null || title == null || AccessTools.Field(provider, "_exchange") == null)
            {
                warn("Bo qua tieu de cua hang trong: khong thay ExchangeProvider.");
                return;
            }
            patches.Patch(show, postfix: new HarmonyMethod(typeof(EmptyShop), "HideOldTitle"));
        }

        // Tiêu đề rỗng thì game tự ẩn. Thẻ mở sau vẫn đặt lại tiêu đề của mình như thường.
        private static void HideOldTitle(object __instance, object ____exchange)
        {
            if (____exchange != null) return;
            try { title.Invoke(book.Invoke(__instance, null), new object[] { null }); }
            catch (Exception e) { warn("Bo qua tieu de cua hang trong: " + e.Message); }
        }
    }
}
