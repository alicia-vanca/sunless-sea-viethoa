using System;
using HarmonyLib;

namespace VietHoa
{
    // Lỗi có sẵn của game: tooltip ở trang kết quả ghép tên, mô tả và mô tả hiệu ứng, luôn chèn xuống dòng
    // trước phần cuối dù phần đó trống, nên khung thừa một dòng.
    internal static class TooltipEnd
    {
        internal static void Install(Harmony patches, Action<string> warn)
        {
            var tooltip = AccessTools.TypeByName("Sunless.Game.Unity_Extensions.UI.Tooltip");
            var show = tooltip == null ? null : AccessTools.DeclaredMethod(tooltip, "SetText", new [] { typeof(string) });
            if (show == null)
            {
                warn("Bo qua dong thua trong tooltip: khong thay Tooltip.SetText.");
                return;
            }
            patches.Patch(show, prefix: new HarmonyMethod(typeof(TooltipEnd), "Trim"));
        }

        private static void Trim(ref string __0)
        {
            if (__0 != null) __0 = __0.TrimEnd();
        }
    }
}
