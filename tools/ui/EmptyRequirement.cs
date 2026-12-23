using System;
using System.Reflection;
using HarmonyLib;

namespace VietHoa
{
    // Lỗi có sẵn của game: tooltip điều kiện chỉ liệt kê các mô tả bắt đầu trong khoảng mức yêu cầu.
    // Không có mô tả nào như vậy thì sau "Mở khóa khi ... là:" bị trống.
    internal static class EmptyRequirement
    {
        private static MethodInfo min, max, id;
        private static Action<string> warn;

        internal static void Install(Harmony patches, Action<string> report)
        {
            warn = report;
            var format = AccessTools.TypeByName("Sunless.Game.Formatters.QRequirementIconFormatters");
            var list = format == null ? null : AccessTools.DeclaredMethod(format, "QualityRequirementWithoutLevelAsRange");
            var args = list == null ? null : list.GetParameters();
            if (args != null && args.Length == 3 && list.ReturnType == typeof(string))
            {
                var need = args[0].ParameterType;
                min = AccessTools.Method(need, "GetMinLevelForQualityPossessor");
                max = AccessTools.Method(need, "GetMaxLevelForQualityPossessor");
                id = AccessTools.PropertyGetter(need, "AssociatedQualityId");
            }
            if (min == null || max == null || id == null)
            {
                warn("Bo qua dieu kien bi trong: khong thay QRequirementIconFormatters.");
                return;
            }
            patches.Patch(list, postfix: new HarmonyMethod(typeof(EmptyRequirement), "Fill"));
        }

        private static void Fill(object __0, object __2, ref string __result)
        {
            if (!String.IsNullOrEmpty(__result)) return;
            try
            {
                var who = new [] { __2 };
                var text = LevelText.Describe((int)id.Invoke(__0, null), (int?)min.Invoke(__0, who), (int?)max.Invoke(__0, who));
                if (text != null) __result = "- " + text + "\n";
            }
            catch (Exception e) { warn("Bo qua dieu kien bi trong: " + e.Message); }
        }
    }
}
