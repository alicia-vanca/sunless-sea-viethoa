using System;
using HarmonyLib;
using UnityEngine;
using UnityEngine.UI;

namespace VietHoa
{
    internal static class MenuCredit
    {
        private const string Url = "https://linktr.ee/vancasdream";
        private static Action<string> warn;

        internal static void Install(Harmony patches, Action<string> report)
        {
            warn = report;
            var title = AccessTools.TypeByName("Sunless.Game.Scripts.Menus.TitleScreenInit");
            var start = title == null ? null : AccessTools.DeclaredMethod(title, "Start");
            if (start == null)
            {
                warn("Khong tim thay TitleScreenInit.Start de hien thi ten nguoi dich.");
                return;
            }
            patches.Patch(start, postfix: new HarmonyMethod(typeof(MenuCredit), "Show"));
        }

        private static void Show()
        {
            try
            {
                var obj = GameObject.Find("Version");
                var version = obj == null ? null : obj.GetComponent<Text>();
                if (version == null) return;
                var parent = version.transform.parent;
                if (parent == null || parent.Find("VietHoaCredit") != null) return;

                // Giữ nguyên Version vì SeaSpeed cũng dùng nhãn này làm mốc.
                float step = Mathf.Max(version.rectTransform.rect.height, version.preferredHeight,
                    version.fontSize * 1.2f);
                AddLine(version, "VietHoaCredit", "Việt hóa bởi Vân Ca", step * 2);
                var link = AddLine(version, "VietHoaSupport", "Ủng hộ mình: " + Url, step);
                link.color = new Color(0.58f, 0.81f, 0.78f, version.color.a);
                link.raycastTarget = true;
                var button = link.gameObject.AddComponent<Button>();
                button.targetGraphic = link;
                button.navigation = new Navigation { mode = Navigation.Mode.None };
                button.onClick.AddListener(() => Application.OpenURL(Url));
            }
            catch (Exception e) { warn("Khong hien duoc thong tin Viet hoa: " + e.Message); }
        }

        private static Text AddLine(Text version, string name, string value, float offset)
        {
            var line = UnityEngine.Object.Instantiate(version, version.transform.parent, false);
            line.name = name;
            line.text = value;
            line.raycastTarget = false;
            line.horizontalOverflow = HorizontalWrapMode.Overflow;
            line.verticalOverflow = VerticalWrapMode.Overflow;
            var rect = line.rectTransform;
            rect.anchoredPosition += Vector2.up * offset;
            // Giới hạn vùng bấm theo chiều dài chữ, giữ nguyên mép trái.
            float width = Mathf.Ceil(line.preferredWidth);
            rect.anchoredPosition += Vector2.right * ((width - rect.rect.width) * rect.pivot.x);
            rect.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, width);
            return line;
        }
    }
}
