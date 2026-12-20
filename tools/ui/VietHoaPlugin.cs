using System;
using System.IO;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using System.Text;
using BepInEx;
using HarmonyLib;
using UnityEngine;
using UnityEngine.UI;

namespace VietHoa
{
    [BepInPlugin("vi.sunlesssea.display", "Viet Hoa Sunless Sea", "1.0.0")]
    public sealed class VietHoaPlugin : BaseUnityPlugin
    {
        private static DisplayMap catalog;
        private static readonly Dictionary<string, Font> faces = new Dictionary<string, Font>();
        private static string assets;
        private static StreamWriter trace;
        private static readonly HashSet<string> seen = new HashSet<string>();
        private static BepInEx.Logging.ManualLogSource log;
        private Harmony patches;

        private void Awake()
        {
            log = Logger;
            assets = Path.GetDirectoryName(Info.Location);
            try
            {
                var table = Path.Combine(assets, "display.tsv");
                var rows = File.ReadAllLines(table, new UTF8Encoding(false, true));
                catalog = new DisplayMap(rows);
                try
                {
                    LoadFont("DroidSerif_native", "Text-Regular.ttf");
                    LoadFont("DroidSerif-Bold", "Text-Bold.ttf");
                    LoadFont("DroidSerif-Italic", "Text-Italic.ttf");
                    LoadFont("DroidSerif-BoldItalic", "Text-BoldItalic.ttf");
                    LoadFont("TrajanPro_native", "Title-Regular.ttf");
                    LoadFont("TrajanPro-Bold", "Title-Bold.ttf");
                }
                catch (Exception ex)
                {
                    // Có thể dùng lớp dịch với bộ chữ gốc nếu không nạp được cả họ phông.
                    foreach (var font in faces.Values) Destroy(font);
                    faces.Clear();
                    log.LogWarning("Dung phong cua tro choi. " + ex.Message);
                }
                // Chỉ ghi đường dẫn điều khiển và mã nhận dạng khi kiểm thử cục bộ.
                if (File.Exists(Path.Combine(assets, "trace.enabled")))
                {
                    trace = new StreamWriter(Path.Combine(assets, "display.log"), false, new UTF8Encoding(false));
                    trace.AutoFlush = true;
                }
                patches = new Harmony("vi.sunlesssea.display");
                var replace = new HarmonyMethod(typeof(VietHoaPlugin), "ReadForDisplay");
                foreach (var name in new [] { "OnPopulateMesh", "get_preferredWidth", "get_preferredHeight" })
                {
                    var method = name == "OnPopulateMesh"
                        ? AccessTools.DeclaredMethod(typeof(Text), name, new [] { typeof(VertexHelper) })
                        : AccessTools.DeclaredMethod(typeof(Text), name);
                    if (method == null) throw new MissingMethodException(name);
                    patches.Patch(method, transpiler: replace);
                }
                patches.Patch(AccessTools.DeclaredMethod(typeof(Text), "OnEnable"),
                    postfix: new HarmonyMethod(typeof(VietHoaPlugin), "SetFace"));
                foreach (Text item in Resources.FindObjectsOfTypeAll<Text>())
                    if (item != null && item.isActiveAndEnabled) { SetFace(item); item.SetAllDirty(); }
                log.LogInfo("Da nap " + rows.Length + " quy tac va " + faces.Count + " phong.");
            }
            catch (Exception e)
            {
                if (patches != null) patches.UnpatchSelf();
                catalog = null;
                log.LogError(e);
            }
        }

        private static void LoadFont(string name, string file)
        {
            string path = Path.Combine(assets, file);
            const string probe = "AĐệỠưỳ";
            Font face = null;
            string failure = null;
            try
            {
                if (!File.Exists(path)) throw new FileNotFoundException(file);
                face = new Font(path.Replace('\\', '/'));
                if (face.dynamic) face.RequestCharactersInTexture(probe, 18, FontStyle.Normal);
                foreach (char letter in probe)
                    if (!face.HasCharacter(letter))
                        throw new InvalidDataException("thieu U+" + ((int)letter).ToString("X4"));
            }
            catch (Exception ex)
            {
                failure = ex.Message;
                if (face != null) Destroy(face);
                face = CreateDynamicFace(file, probe);
                if (face == null) throw new InvalidDataException(file + " khong co du dau tieng Viet: " + failure);
                log.LogWarning("Dung font Windows cho " + file + ": " + failure);
            }
            face.name = "VietHoa-" + file;
            face.hideFlags = HideFlags.HideAndDontSave;
            faces.Add(name, face);
        }

        private static Font CreateDynamicFace(string file, string probe)
        {
            string[][] choices;
            if (file.IndexOf("BoldItalic", StringComparison.OrdinalIgnoreCase) >= 0)
                choices = new [] { new [] { "Cambria Bold Italic", "Times New Roman Bold Italic", "Arial Bold Italic" } };
            else if (file.IndexOf("Bold", StringComparison.OrdinalIgnoreCase) >= 0)
                choices = new [] { new [] { "Cambria Bold", "Times New Roman Bold", "Arial Bold" } };
            else if (file.IndexOf("Italic", StringComparison.OrdinalIgnoreCase) >= 0)
                choices = new [] { new [] { "Cambria Italic", "Times New Roman Italic", "Arial Italic" } };
            else
                choices = new [] { new [] { "Cambria", "Times New Roman", "Arial" } };
            foreach (string[] names in choices)
            {
                Font face = null;
                try
                {
                    face = Font.CreateDynamicFontFromOSFont(names, 18);
                    if (face == null) continue;
                    face.RequestCharactersInTexture(probe, 18, FontStyle.Normal);
                    foreach (char letter in probe)
                        if (!face.HasCharacter(letter)) throw new InvalidDataException("thieu ky tu");
                    return face;
                }
                catch
                {
                    if (face != null) Destroy(face);
                }
            }
            return null;
        }

        private static void SetFace(Text __instance)
        {
            if (__instance == null || __instance.font == null) return;
            var name = __instance.font.name;
            if (name.StartsWith("TrajanPro-Bold_", StringComparison.Ordinal)) name = "TrajanPro-Bold";
            Font face;
            if (faces.TryGetValue(name, out face) && face != null) __instance.font = face;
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
            if (trace != null) { trace.Dispose(); trace = null; }
        }
    }
}
