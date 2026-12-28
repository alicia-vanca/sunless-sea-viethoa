using System;
using System.IO;
using System.Collections.Generic;
using System.Reflection.Emit;
using System.Text;
using BepInEx;
using HarmonyLib;
using UnityEngine;
using UnityEngine.UI;

namespace VietHoa
{
    [BepInPlugin("vi.sunlesssea.display", "Viet Hoa Sunless Sea", "2.0.0")]
    public sealed class VietHoaPlugin : BaseUnityPlugin
    {
        private static DisplayMap catalog;
        private static ContentMap content;
        private static readonly Dictionary<string, Font> faces = new Dictionary<string, Font>();
        private AssetBundle fonts;
        private static StreamWriter trace;
        private static readonly HashSet<string> seen = new HashSet<string>();
        private static BepInEx.Logging.ManualLogSource log;
        private Harmony patches;

        private void Awake()
        {
            log = Logger;
            var assets = Path.GetDirectoryName(Info.Location);
            try
            {
                var table = Path.Combine(assets, "display.tsv");
                var rows = File.ReadAllLines(table, new UTF8Encoding(false, true));
                catalog = new DisplayMap(rows);
                content = new ContentMap(Path.Combine(assets, "content.tsv"));
                fonts = AssetBundle.LoadFromFile(Path.Combine(assets, "fonts.bundle"));
                if (fonts == null) throw new InvalidDataException("Không nạp được fonts.bundle.");
                foreach (var face in fonts.LoadAllAssets<Font>())
                {
                    foreach (char c in "AĐệỠưỳ")
                        if (!face.HasCharacter(c)) throw new InvalidDataException("Thiếu ký tự ở " + face.name);
                    faces.Add(face.name, face);
                }
                if (faces.Count != 9) throw new InvalidDataException("Cần đủ chín phông.");
                // Chỉ ghi đường dẫn điều khiển và mã nhận dạng khi kiểm thử cục bộ.
                if (File.Exists(Path.Combine(assets, "trace.enabled")))
                {
                    trace = new StreamWriter(Path.Combine(assets, "display.log"), false, new UTF8Encoding(false));
                    trace.AutoFlush = true;
                }
                patches = new Harmony("vi.sunlesssea.display");
                int methods = DisplayInstructions.Install(patches, catalog, text => log.LogWarning(text));
                var reader = AccessTools.Method("Sunless.Game.Utilities.FileHelper:ReadTextFile",
                    new [] { typeof(string) });
                if (reader == null || reader.ReturnType != typeof(string))
                    throw new MissingMethodException("FileHelper.ReadTextFile");
                patches.Patch(reader, postfix: new HarmonyMethod(typeof(VietHoaPlugin), "ReadContent"));
                patches.Patch(AccessTools.DeclaredMethod(typeof(Text), "OnEnable"),
                    prefix: new HarmonyMethod(typeof(VietHoaPlugin), "ApplyFont"));
                patches.Patch(AccessTools.PropertySetter(typeof(Text), "font"),
                    prefix: new HarmonyMethod(typeof(VietHoaPlugin), "SelectFont"));
                var label = AccessTools.TypeByName("DiscoverableLabel");
                if (label != null)
                    patches.Patch(AccessTools.DeclaredMethod(label, "Init"),
                        postfix: new HarmonyMethod(typeof(VietHoaPlugin), "ApplySeaFont"));
                PrintedText.Install(patches, faces, text => log.LogWarning(text));
                EmptyShop.Install(patches, text => log.LogWarning(text));
                TooltipEnd.Install(patches, text => log.LogWarning(text));
                EmptyRequirement.Install(patches, text => log.LogWarning(text));
                MenuCredit.Install(patches, text => log.LogWarning(text));
                var replace = new HarmonyMethod(typeof(VietHoaPlugin), "ReadForDisplay");
                patches.Patch(AccessTools.DeclaredMethod(typeof(Text), "OnPopulateMesh", new [] { typeof(VertexHelper) }),
                    prefix: new HarmonyMethod(typeof(VietHoaPlugin), "KeepLastLine"),
                    postfix: new HarmonyMethod(typeof(VietHoaPlugin), "RestoreOverflow"));
                foreach (var name in new [] { "OnPopulateMesh", "get_preferredWidth", "get_preferredHeight" })
                {
                    var method = name == "OnPopulateMesh"
                        ? AccessTools.DeclaredMethod(typeof(Text), name, new [] { typeof(VertexHelper) })
                        : AccessTools.DeclaredMethod(typeof(Text), name);
                    if (method == null) throw new MissingMethodException(name);
                    patches.Patch(method, transpiler: replace);
                }
                foreach (Text item in Resources.FindObjectsOfTypeAll<Text>())
                {
                    if (item == null || !item.isActiveAndEnabled) continue;
                    ApplyFont(item);
                    item.SetAllDirty();
                }
                log.LogInfo("Da nap " + content.Count + " tep noi dung, " + rows.Length + " quy tac UI, "
                    + methods + " noi tao chu, "
                    + faces.Count + " phong.");
            }
            catch (Exception e)
            {
                OnDestroy();
                log.LogError(e);
            }
        }

        private static void ReadContent(string __0, ref string __result)
        {
            try
            {
                __result = content.Translate(__0, __result, Changed);
            }
            catch (Exception e)
            {
                log.LogError(e);
            }
        }

        // Game đọc một tệp nhiều lần, chỉ báo lần đầu.
        private static void Changed(string text)
        {
            if (seen.Add(text)) log.LogWarning(text);
        }

        private static void SelectFont(ref Font __0)
        {
            Font face;
            if (__0 != null && faces.TryGetValue(__0.name, out face)) __0 = face;
        }

        private static void ApplyFont(Text __instance)
        {
            Font face = __instance.font;
            SelectFont(ref face);
            if (face != __instance.font) __instance.font = face;
        }

        private struct OverflowState { public bool vertical; public bool horizontal; }

        // Phông mới có dòng cao hơn một chút. Khung thiếu vài điểm ảnh thì Unity bỏ cả dòng cuối.
        // Cho chữ tràn đúng lần vẽ đó. Ghi vào FontData vì thuộc tính của Text đòi dựng lại khi đang dựng.
        private static void KeepLastLine(Text __instance, FontData ___m_FontData, out OverflowState __state)
        {
            __state = default(OverflowState);
            var face = __instance.font;
            if (face == null || face.fontSize <= 0 || __instance.resizeTextForBestFit) return;
            if (___m_FontData.verticalOverflow == VerticalWrapMode.Truncate)
            {
                float room = __instance.rectTransform.rect.height;
                float line = (float)face.lineHeight * __instance.fontSize / face.fontSize;
                if (!(room < line * 0.75f || __instance.preferredHeight - room > line * 0.5f))
                {
                    ___m_FontData.verticalOverflow = VerticalWrapMode.Overflow;
                    __state.vertical = true;
                }
            }
            // Nhãn Hàng (JettisonButton/Label) là một dòng "Hàng: n/n"; phông rộng hơn làm nó
            // xuống dòng. Cho tràn ngang để giữ một dòng thay vì ngắt số đếm.
            if (___m_FontData.horizontalOverflow == HorizontalWrapMode.Wrap && IsCargoLabel(__instance))
            {
                ___m_FontData.horizontalOverflow = HorizontalWrapMode.Overflow;
                __state.horizontal = true;
            }
        }

        private static void RestoreOverflow(FontData ___m_FontData, OverflowState __state)
        {
            if (__state.vertical) ___m_FontData.verticalOverflow = VerticalWrapMode.Truncate;
            if (__state.horizontal) ___m_FontData.horizontalOverflow = HorizontalWrapMode.Wrap;
        }

        private static bool IsCargoLabel(Text text)
        {
            var parent = text.transform.parent;
            return text.name == "Label" && parent != null && parent.name == "JettisonButton";
        }

        // Nhãn đảo trên biển dùng TextMesh. Đổi phông phải đổi cả vật liệu chứa ảnh chữ.
        private static void ApplySeaFont(Component __instance)
        {
            var text = __instance.GetComponent<TextMesh>();
            var draw = __instance.GetComponent<MeshRenderer>();
            Font face;
            if (text == null || draw == null || text.font == null || !faces.TryGetValue(text.font.name, out face)
                || text.font == face) return;
            text.font = face;
            var color = draw.material.color;
            draw.material = face.material;
            draw.material.color = color;
        }

        // Thay đúng phép đọc trên đường vẽ và đo. Không ghi vào m_Text hoặc Text.text.
        private static IEnumerable<CodeInstruction> ReadForDisplay(IEnumerable<CodeInstruction> instructions)
        {
            var field = AccessTools.Field(typeof(Text), "m_Text");
            var getter = AccessTools.PropertyGetter(typeof(Text), "text");
            var renderer = AccessTools.Method(typeof(VietHoaPlugin), "VisibleText");
            int count = 0;
            foreach (var item in instructions)
            {
                if ((item.opcode == OpCodes.Ldfld && field.Equals(item.operand))
                    || ((item.opcode == OpCodes.Callvirt || item.opcode == OpCodes.Call) && getter.Equals(item.operand)))
                {
                    item.opcode = OpCodes.Call;
                    item.operand = renderer;
                    count++;
                }
                yield return item;
            }
            if (count != 1) throw new InvalidDataException("Khong nhan dien duong ve chu: " + count);
        }

        private static string VisibleText(Text control)
        {
            string value = control.text;
            if (catalog == null || String.IsNullOrEmpty(value)) return value;
            try
            {
                var input = control.GetComponentInParent<InputField>();
                if (input != null && input.placeholder != control) return value;
                var path = control.name;
                for (var p = control.transform.parent; p != null; p = p.parent)
                    path = p.name + "/" + path;
                var result = catalog.Render(path, value, false);
                if (trace != null)
                {
                    // Không lưu chữ nguồn hoặc dữ liệu tên người chơi. Mã băm UTF-8 khớp kho.
                    var digest = Digest(value);
                    if (seen.Add(digest + "\t" + path))
                        trace.WriteLine(digest + "\t" + (value == result ? "=" : "+") + "\t" +
                            (control.font == null ? "" : control.font.name) + "\t" + path);
                }
                return result;
            }
            catch (Exception e)
            {
                if (seen.Add(e.GetType().FullName)) log.LogWarning(e);
                return value;
            }
        }

        private static string Digest(string text)
        {
            using (var sha = System.Security.Cryptography.SHA1.Create())
                return BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(text)), 0, 6)
                    .Replace("-", "").ToLowerInvariant();
        }

        private void OnDestroy()
        {
            if (patches != null) patches.UnpatchSelf();
            DisplayInstructions.Clear();
            PrintedText.Clear();
            patches = null;
            catalog = null;
            content = null;
            faces.Clear();
            if (fonts != null) fonts.Unload(false);
            fonts = null;
            if (trace != null) { trace.Dispose(); trace = null; }
        }
    }
}
