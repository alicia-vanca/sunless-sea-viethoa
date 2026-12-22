using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace VietHoa
{
    // Bảng được biên dịch trên máy cài. Mỗi dòng gồm phạm vi, mẫu nguồn và mẫu đích.
    public sealed class DisplayMap
    {
        private static readonly Regex Marker = new Regex("«([ns][0-9]+)»", RegexOptions.CultureInvariant);
        private static readonly Encoding Utf8 = new UTF8Encoding(false, true);
        private readonly Dictionary<string, Dictionary<string, string>> exact =
            new Dictionary<string, Dictionary<string, string>>(StringComparer.Ordinal);
        private readonly Dictionary<string, List<Pattern>> patterns =
            new Dictionary<string, List<Pattern>>(StringComparer.Ordinal);

        internal readonly Dictionary<string, Dictionary<string, string>> Literals =
            new Dictionary<string, Dictionary<string, string>>(StringComparer.Ordinal);
        // Tên đổi lúc ghép câu hiển thị. Tên gốc vẫn dùng để tra cứu và so với bản lưu.
        internal readonly Dictionary<string, string> Names = new Dictionary<string, string>(StringComparer.Ordinal);
        internal readonly Dictionary<string, string> Places = new Dictionary<string, string>(StringComparer.Ordinal);
        private static readonly Regex MethodScope = new Regex(
            @"\A@il/(?:Sunless\.Game|Failbetter\.Core|Assembly-CSharp)/06(?!000000)[A-F0-9]{6}\z",
            RegexOptions.CultureInvariant);

        private sealed class Pattern
        {
            public readonly Regex Expression;
            public readonly string Target;

            public Pattern(string source, string target)
            {
                var regex = new StringBuilder(@"\A");
                int start = 0;
                foreach (Match field in Marker.Matches(source))
                {
                    regex.Append(Regex.Escape(source.Substring(start, field.Index - start)));
                    var name = field.Groups[1].Value;
                    regex.Append("(?<").Append(name).Append(">");
                    regex.Append(name[0] == 'n' ? @"[+-]?[0-9]+(?:[.,][0-9]+)?" : @"[^\r\n]+?");
                    regex.Append(")");
                    start = field.Index + field.Length;
                }
                regex.Append(Regex.Escape(source.Substring(start))).Append(@"\z");
                Expression = new Regex(regex.ToString(), RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(30));
                Target = target;
            }
        }

        private static string Decode(string value)
        {
            return Utf8.GetString(Convert.FromBase64String(value));
        }

        private static string[] Fields(string text)
        {
            return Marker.Matches(text).Cast<Match>().Select(m => m.Value)
                .OrderBy(s => s, StringComparer.Ordinal).ToArray();
        }

        public DisplayMap(IEnumerable<string> lines)
        {
            var unique = new HashSet<string>(StringComparer.Ordinal);
            foreach (string row in lines)
            {
                string[] parts = row.Split('\t');
                if (parts.Length != 3) throw new InvalidDataException("Sai số cột trong bảng chữ.");
                var path = Decode(parts[0]);
                var source = Decode(parts[1]);
                var target = Decode(parts[2]);
                if (String.IsNullOrWhiteSpace(path) || (path != "@global" && path.Split('/').Any(String.IsNullOrWhiteSpace))
                    || String.IsNullOrWhiteSpace(source) || String.IsNullOrWhiteSpace(target)
                    || path.Contains("\0") || source.Contains("\0") || target.Contains("\0")
                    || !unique.Add(path + "\0" + source))
                    throw new InvalidDataException("Phạm vi hoặc câu hiển thị trống hay trùng.");
                string[] fields = Fields(source);
                if (!fields.SequenceEqual(Fields(target)) || fields.Distinct().Count() != fields.Length
                    || String.IsNullOrWhiteSpace(Marker.Replace(source, "")))
                    throw new InvalidDataException("Tham số động không hợp lệ.");
                // Không cho tên đối tượng trong cảnh trùng với địa chỉ phương thức.
                if (path.StartsWith("@il/", StringComparison.Ordinal))
                {
                    if (!MethodScope.IsMatch(path) || fields.Length != 0)
                        throw new InvalidDataException("Phạm vi phương thức không hợp lệ.");
                    Dictionary<string, string> literals;
                    if (!Literals.TryGetValue(path, out literals))
                        Literals.Add(path, literals = new Dictionary<string, string>(StringComparer.Ordinal));
                    literals.Add(source, target);
                    continue;
                }
                if (path == "@name" || path == "@place")
                {
                    if (fields.Length != 0) throw new InvalidDataException("Tên hiển thị không nhận tham số.");
                    (path == "@name" ? Names : Places).Add(source, target);
                    continue;
                }
                if (fields.Length == 0)
                {
                    Dictionary<string, string> translations;
                    if (!exact.TryGetValue(source, out translations))
                        exact.Add(source, translations = new Dictionary<string, string>(StringComparer.Ordinal));
                    translations.Add(path, target);
                }
                else
                {
                    List<Pattern> rules;
                    if (!patterns.TryGetValue(path, out rules)) patterns.Add(path, rules = new List<Pattern>());
                    rules.Add(new Pattern(source, target));
                }
            }
        }

        public string Render(string path, string value, bool editable)
        {
            if (editable || String.IsNullOrEmpty(value) || String.IsNullOrEmpty(path)) return value;
            Dictionary<string, string> translations;
            exact.TryGetValue(value, out translations);
            if (translations == null && patterns.Count == 0) return value;
            string scope = path.Replace("(Clone)", "");
            for (int start = 0; start >= 0; )
            {
                string suffix = scope.Substring(start);
                string result;
                if (translations != null && translations.TryGetValue(suffix, out result)) return result;
                int next = scope.IndexOf('/', start);
                if (next < 0) break;
                start = next + 1;
            }
            for (int start = 0; patterns.Count > 0 && start >= 0; )
            {
                List<Pattern> rules;
                if (patterns.TryGetValue(scope.Substring(start), out rules))
                {
                    foreach (var rule in rules)
                    {
                        Match match;
                        try { match = rule.Expression.Match(value); }
                        catch (RegexMatchTimeoutException) { return value; }
                        if (match.Success)
                            return Marker.Replace(rule.Target, m => match.Groups[m.Groups[1].Value].Value);
                    }
                }
                int next = scope.IndexOf('/', start);
                if (next < 0) break;
                start = next + 1;
            }
            string global;
            if (translations != null && translations.TryGetValue("@global", out global)) return global;
            List<Pattern> globalRules;
            if (patterns.TryGetValue("@global", out globalRules))
            {
                foreach (var rule in globalRules)
                {
                    Match match;
                    try { match = rule.Expression.Match(value); }
                    catch (RegexMatchTimeoutException) { return value; }
                    if (match.Success)
                        return Marker.Replace(rule.Target, m => match.Groups[m.Groups[1].Value].Value);
                }
            }
            return value;
        }
    }
}
