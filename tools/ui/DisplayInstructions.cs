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
        private static DisplayMap active;

        internal static void Install(Harmony patches, DisplayMap map)
        {
            if (map.Literals.Count == 0) return;
            var loaded = new Dictionary<string, Module>();
            var targets = new List<MethodBase>();
            foreach (string scope in map.Literals.Keys.Union(PluralCalls))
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
                    throw new InvalidDataException("Không xác định được nơi tạo chữ: " + scope);
                targets.Add(method);
            }
            active = map;
            var rewrite = new HarmonyMethod(typeof(DisplayInstructions), "Translate");
            foreach (var target in targets) patches.Patch(target, transpiler: rewrite);
        }

        internal static void Clear() { active = null; }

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
