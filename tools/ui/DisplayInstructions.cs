using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using HarmonyLib;

namespace VietHoa
{
    // Chỉ dịch tại nơi tạo câu hiển thị. Không ghi thay đổi vào DLL của trò chơi.
    internal static class DisplayInstructions
    {
        private static readonly Dictionary<string, Guid> Modules = new Dictionary<string, Guid> {
            { "Sunless.Game", new Guid("99f2ec07-aa63-4772-9204-1490288a4470") },
            { "Failbetter.Core", new Guid("0fd84850-24ee-417a-9214-1de615009951") },
            { "Assembly-CSharp", new Guid("6cb8cce9-361b-40fe-adba-647c8e59fb59") }
        };

        // Giá tiền, nhãn nhóm sĩ quan và giá bán dự kiến. Mỗi nơi chỉ gọi một lần.
        private static readonly HashSet<string> PluralCalls = new HashSet<string> {
            "@il/Sunless.Game/06000160", "@il/Sunless.Game/0600033E", "@il/Sunless.Game/06000FCD"
        };

        // Nơi ghép tên quality vào thông báo, chú giải và nhãn.
        private static readonly string[] NameReaders = {
            "@il/Failbetter.Core/0600041E", "@il/Failbetter.Core/060005D4", "@il/Failbetter.Core/060005EF",
            "@il/Failbetter.Core/060005F0", "@il/Failbetter.Core/060005F1", "@il/Failbetter.Core/060005F2",
            "@il/Failbetter.Core/060005F8", "@il/Failbetter.Core/060005F9", "@il/Failbetter.Core/060005FA",
            "@il/Failbetter.Core/060006A6", "@il/Failbetter.Core/060006A7", "@il/Sunless.Game/06000133",
            "@il/Sunless.Game/06000A6B", "@il/Sunless.Game/06000A93", "@il/Sunless.Game/06000A97",
            "@il/Sunless.Game/06000A99", "@il/Sunless.Game/06000A9B", "@il/Sunless.Game/06000A9D",
            "@il/Sunless.Game/06000A9E", "@il/Sunless.Game/06000A9F"
        };
        // Nhãn trên biển, nhãn hải đồ, lời dơi biển và thông báo khám phá.
        private static readonly string[] PlaceReaders = {
            "@il/Sunless.Game/060005DC", "@il/Sunless.Game/060006BF", "@il/Sunless.Game/06000C1B",
            "@il/Sunless.Game/0600101C"
        };
        private static readonly HashSet<string> KeyConsumers = new HashSet<string> {
            "op_Equality", "op_Inequality", "Equals", "set_name", "set_Label", "FindDescendant",
            "FindComponentInDescendant"
        };
        private static DisplayMap active;

        // Một nơi tạo chữ không vá được chỉ mất bản dịch ở nơi đó. Trả về số nơi đã vá.
        internal static int Install(Harmony patches, DisplayMap map, Action<string> warn)
        {
            if (map.Literals.Count == 0) return 0;
            active = map;
            return PatchAll(patches, map.Literals.Keys.Union(PluralCalls), "Translate", warn)
                + (map.Names.Count == 0 ? 0 : PatchAll(patches, NameReaders, "ShowNames", warn))
                + (map.Places.Count == 0 ? 0 : PatchAll(patches, PlaceReaders, "ShowPlaces", warn));
        }

        private static int PatchAll(Harmony patches, IEnumerable<string> scopes, string transpiler, Action<string> warn)
        {
            var loaded = new Dictionary<string, Module>();
            var targets = new List<MethodBase>();
            foreach (string scope in scopes)
            {
                string[] parts = scope.Split('/');
                Module module;
                if (!loaded.TryGetValue(parts[1], out module))
                {
                    module = Assembly.Load(parts[1]).ManifestModule;
                    if (module.ModuleVersionId != Modules[parts[1]])
                        throw new InvalidDataException("Sai phiên bản thư viện: " + parts[1]);
                    loaded.Add(parts[1], module);
                }
                MethodBase method = module.ResolveMethod(Int32.Parse(parts[2], NumberStyles.HexNumber,
                                                                     CultureInfo.InvariantCulture));
                if (method == null || method.ContainsGenericParameters || method.IsAbstract ||
                    (method.IsConstructor && method.IsStatic) || method.GetMethodBody() == null)
                {
                    warn("Bo qua noi tao chu khong va duoc: " + scope);
                    continue;
                }
                targets.Add(method);
            }
            var rewrite = new HarmonyMethod(typeof(DisplayInstructions), transpiler);
            int done = 0;
            foreach (var target in targets)
            {
                try
                {
                    patches.Patch(target, transpiler: rewrite);
                    ++done;
                }
                catch (Exception e)
                {
                    warn("Bo qua " + target.DeclaringType.FullName + "." + target.Name + ": " + e);
                }
            }
            return done;
        }

        internal static void Clear() { active = null; }

        private static string Name(string value)
        {
            string shown;
            return value != null && active != null && active.Names.TryGetValue(value, out shown) ? shown : value;
        }

        private static string Place(string value)
        {
            string shown;
            return value != null && active != null && active.Places.TryGetValue(value, out shown) ? shown : value;
        }

        private static IEnumerable<CodeInstruction> ShowNames(IEnumerable<CodeInstruction> instructions)
        {
            return InsertAfter(instructions.ToList(), "Name", ins =>
            {
                var call = ins.operand as MethodInfo;
                return call != null && call.Name == "get_Name" && call.DeclaringType.Name == "EntityWithName";
            });
        }

        private static IEnumerable<CodeInstruction> ShowPlaces(IEnumerable<CodeInstruction> instructions)
        {
            return InsertAfter(instructions.ToList(), "Place", ins =>
            {
                var field = ins.operand as FieldInfo;
                return ins.opcode == OpCodes.Ldfld && field.Name == "Label" && field.FieldType == typeof(string)
                    && field.DeclaringType.Name == "TileLabel";
            });
        }

        // Bỏ qua giá trị được dùng làm khoá ở ngay lệnh sau hoặc sau một hằng chuỗi.
        private static IEnumerable<CodeInstruction> InsertAfter(IList<CodeInstruction> code, string method,
                                                                Func<CodeInstruction, bool> reads)
        {
            var show = AccessTools.Method(typeof(DisplayInstructions), method);
            var result = new List<CodeInstruction>();
            int count = 0;
            for (int i = 0; i < code.Count; ++i)
            {
                result.Add(code[i]);
                if (!reads(code[i])) continue;
                int next = i + 1;
                while (next < code.Count && code[next].opcode == OpCodes.Ldstr) ++next;
                var consumer = next < code.Count ? code[next].operand as MethodInfo : null;
                if (consumer != null && KeyConsumers.Contains(consumer.Name)) continue;
                result.Add(new CodeInstruction(OpCodes.Call, show));
                ++count;
            }
            if (count == 0) throw new InvalidDataException("Khong thay noi doc ten.");
            return result;
        }

        private static IEnumerable<CodeInstruction> Translate(IEnumerable<CodeInstruction> instructions,
                                                               MethodBase original)
        {
            string scope = "@il/" + original.Module.Assembly.GetName().Name + "/" +
                           original.MetadataToken.ToString("X8", CultureInfo.InvariantCulture);
            Dictionary<string, string> terms;
            if (!active.Literals.TryGetValue(scope, out terms))
                terms = new Dictionary<string, string>(StringComparer.Ordinal);
            return Rewrite(instructions.ToList(), terms, scope, PluralCalls.Contains(scope));
        }

        internal static IList<CodeInstruction> Rewrite(IList<CodeInstruction> code,
            IDictionary<string, string> terms, string scope, bool plural)
        {
            var applied = new HashSet<string>(StringComparer.Ordinal);
            int skipped = 0;
            for (int i = 0; i < code.Count; ++i)
            {
                var ins = code[i];
                var call = ins.operand as MethodInfo;
                if (plural && ins.opcode == OpCodes.Call && call != null && call.IsStatic &&
                    call.DeclaringType.FullName == "Sunless.Game.ExtensionMethods.StringExtensionMethods" &&
                    call.Name == "Pluralise" && call.ReturnType == typeof(string) &&
                    call.GetParameters().Length == 1 && call.GetParameters()[0].ParameterType == typeof(string))
                {
                    // Chuỗi đầu vào đã đúng. Giữ nguyên nhãn nhảy và khối ngoại lệ của lệnh gọi.
                    ins.opcode = OpCodes.Nop;
                    ins.operand = null;
                    ++skipped;
                    continue;
                }
                string source = null;
                if (ins.opcode == OpCodes.Ldstr)
                {
                    // "a" cũng được dùng trong phép so chữ cái đầu. Chỉ đổi giá trị trả về.
                    if (scope == "@il/Failbetter.Core/0600056C" &&
                        (i + 1 >= code.Count || code[i + 1].opcode != OpCodes.Ret)) continue;
                    source = ins.operand as string;
                }
                else if (ins.opcode == OpCodes.Ldsfld)
                {
                    // Đọc nhãn tĩnh trên màn hình Di Sản, không sửa trường dùng chung.
                    var field = ins.operand as FieldInfo;
                    if (field != null && field.FieldType == typeof(string) &&
                        field.DeclaringType.FullName == "Sunless.Game.UI.Legacy.LegacyPanel+COPY")
                        source = (string)field.GetValue(null);
                }
                string translated;
                if (source == null || !terms.TryGetValue(source, out translated)) continue;
                applied.Add(source);
                ins.opcode = OpCodes.Ldstr;
                ins.operand = translated;
            }
            if (applied.Count != terms.Count || skipped != (plural ? 1 : 0))
                throw new InvalidDataException("Câu không khớp nơi sử dụng: " + scope);
            return code;
        }
    }
}
