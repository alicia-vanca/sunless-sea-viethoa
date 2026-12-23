using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

namespace VietHoa
{
    // Thay từng câu trong JSON mà game vừa đọc. Một câu được nhận ra bằng Id của đối tượng chứa nó,
    // tên trường và chính câu gốc, nên câu mới hoặc câu game đã sửa thì giữ nguyên.
    public sealed class ContentMap
    {
        private static readonly Regex QualityToken = new Regex(@"\[(qb|q):([^\]]+)\]");
        // Tệp → (mã của câu → câu dịch dạng chuỗi JSON).
        private readonly Dictionary<string, Dictionary<ulong, string>> files =
            new Dictionary<string, Dictionary<ulong, string>>(StringComparer.OrdinalIgnoreCase);
        // Mã của tên quality gốc → tên dịch.
        private readonly Dictionary<ulong, string> names = new Dictionary<ulong, string>();

        public int Count { get { return files.Count; } }

        public ContentMap(string path)
        {
            foreach (var line in File.ReadAllLines(path, new UTF8Encoding(false, true)))
            {
                var part = line.Split('\t');
                ulong key;
                if (part.Length != 3 || part[2].Length < 2 || part[2][0] != '"' || part[2][part[2].Length - 1] != '"'
                    || !UInt64.TryParse(part[1], NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out key))
                    throw new InvalidDataException("Dòng hỏng trong content.tsv.");
                if (part[0] == "quality")
                {
                    names.Add(key, Json.Decode(part[2], 0, part[2].Length));
                    continue;
                }
                Dictionary<ulong, string> rows;
                if (!files.TryGetValue(part[0], out rows)) files.Add(part[0], rows = new Dictionary<ulong, string>());
                rows.Add(key, part[2]);
            }
            if (files.Count == 0) throw new InvalidDataException("content.tsv trống.");
        }

        public string Translate(string relative, string json, Action<string> report)
        {
            Dictionary<ulong, string> rows;
            if (String.IsNullOrEmpty(json) || String.IsNullOrEmpty(relative)
                || !files.TryGetValue(relative.Replace('\\', '/'), out rows)) return json;
            using (var sha = SHA1.Create())
            {
                var found = new HashSet<ulong>();
                var edits = new List<KeyValuePair<Json.Text, string>>();
                foreach (var text in Json.Read(json))
                {
                    if (text.Length == 2) continue;
                    var value = Json.Decode(json, text.Start, text.Length);
                    var key = Hash(sha, text.Holder.Id + "\n" + text.Field + "\n" + value);
                    string result;
                    if (rows.TryGetValue(key, out result)) found.Add(key);
                    else
                    {
                        // Tên quality đã đổi thì phải đổi ở mọi nơi nhắc tới, vì game tra cứu theo tên.
                        var renamed = text.Field == "QualityName" ? Rename(sha, value)
                            : value.Contains("[q") ? QualityToken.Replace(value,
                                m => "[" + m.Groups[1].Value + ":" + Rename(sha, m.Groups[2].Value) + "]")
                            : value;
                        if (renamed == value) continue;
                        result = Json.Encode(renamed);
                    }
                    edits.Add(new KeyValuePair<Json.Text, string>(text, result));
                }
                if (found.Count < rows.Count)
                    report(relative.Replace('\\', '/').ToLowerInvariant() + ": " + (rows.Count - found.Count)
                        + " cau goc da doi, giu nguyen tieng Anh.");
                var output = new StringBuilder(json.Length + json.Length / 8);
                int start = 0;
                foreach (var edit in edits)
                {
                    output.Append(json, start, edit.Key.Start - start).Append(edit.Value);
                    start = edit.Key.Start + edit.Key.Length;
                }
                return output.Append(json, start, json.Length - start).ToString();
            }
        }

        private string Rename(HashAlgorithm sha, string name)
        {
            string result;
            return names.TryGetValue(Hash(sha, name), out result) ? result : name;
        }

        // Giống content_key trong tools/frame.py: 8 byte đầu của SHA-1.
        private static ulong Hash(HashAlgorithm sha, string text)
        {
            var bytes = sha.ComputeHash(Encoding.UTF8.GetBytes(text));
            ulong result = 0;
            for (int i = 0; i < 8; i++) result = result << 8 | bytes[i];
            return result;
        }
    }

    // Chỉ tìm vị trí các chuỗi giá trị. Phần còn lại của tài liệu không bị đụng tới.
    internal sealed class Json
    {
        internal sealed class Holder { public string Id = ""; }

        internal struct Text
        {
            public int Start, Length;   // gồm cả hai dấu nháy
            public string Field;
            public Holder Holder;
        }

        private readonly string source;
        private readonly List<Text> texts = new List<Text>();
        private int at;

        private Json(string source) { this.source = source; }

        // Theo thứ tự xuất hiện. Id thường đứng cuối đối tượng nên chỉ đọc được sau khi quét xong.
        public static List<Text> Read(string source)
        {
            var reader = new Json(source);
            reader.Value(null, new Holder());
            if (reader.Next() != '\0') throw reader.Broken();
            return reader.texts;
        }

        private InvalidDataException Broken()
        {
            return new InvalidDataException("JSON hỏng ở vị trí " + at);
        }

        private char Next()
        {
            while (at < source.Length && (source[at] == ' ' || source[at] == '\t' || source[at] == '\r'
                || source[at] == '\n' || source[at] == '\uFEFF')) at++;
            return at < source.Length ? source[at] : '\0';
        }

        private int Quoted()
        {
            if (Next() != '"') throw Broken();
            int start = at++;
            while (at < source.Length && source[at] != '"') at += source[at] == '\\' ? 2 : 1;
            if (at >= source.Length) throw Broken();
            at++;
            return start;
        }

        private void Value(string field, Holder holder)
        {
            char first = Next();
            if (first == '{') Members();
            else if (first == '[')
            {
                at++;
                if (Next() == ']') { at++; return; }
                while (true)
                {
                    Value(field, holder);
                    if (End(']')) return;
                }
            }
            else if (first == '"')
            {
                int start = Quoted();
                texts.Add(new Text { Start = start, Length = at - start, Field = field, Holder = holder });
            }
            else
            {
                int start = at;
                while (at < source.Length && (Char.IsLetterOrDigit(source[at]) || "+-.".IndexOf(source[at]) >= 0)) at++;
                if (at == start) throw Broken();
            }
        }

        private void Members()
        {
            var holder = new Holder();
            bool hasId = false;
            at++;
            if (Next() == '}') { at++; return; }
            while (true)
            {
                int start = Quoted();
                string field = Decode(source, start, at - start);
                if (Next() != ':') throw Broken();
                at++;
                char first = Next();
                start = at;
                Value(field, holder);
                // Tệp không có Id thì game nhận đối tượng theo Name.
                if (field == "Id" || field == "Name" && !hasId)
                    if (first != '{' && first != '[')
                        holder.Id = first == '"' ? Decode(source, start, at - start) : source.Substring(start, at - start);
                hasId |= field == "Id";
                if (End('}')) return;
            }
        }

        private bool End(char close)
        {
            char next = Next();
            if (next != ',' && next != close) throw Broken();
            at++;
            return next == close;
        }

        public static string Decode(string source, int start, int length)
        {
            int end = start + length - 1;
            if (source.IndexOf('\\', start, length) < 0) return source.Substring(start + 1, length - 2);
            var result = new StringBuilder(length);
            for (int i = start + 1; i < end; i++)
            {
                if (source[i] != '\\') { result.Append(source[i]); continue; }
                char c = source[++i];
                int plain = "\"\\/bfnrt".IndexOf(c);
                if (plain >= 0) result.Append("\"\\/\b\f\n\r\t"[plain]);
                else if (c == 'u' && i + 4 < end)
                {
                    result.Append((char)UInt16.Parse(source.Substring(i + 1, 4), NumberStyles.AllowHexSpecifier,
                        CultureInfo.InvariantCulture));
                    i += 4;
                }
                else throw new InvalidDataException("Ký tự thoát lạ ở vị trí " + i);
            }
            return result.ToString();
        }

        public static string Encode(string text)
        {
            var result = new StringBuilder(text.Length + 2).Append('"');
            foreach (char c in text)
            {
                int plain = "\"\\\b\f\n\r\t".IndexOf(c);
                if (plain >= 0) result.Append('\\').Append("\"\\bfnrt"[plain]);
                else if (c < ' ') result.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                else result.Append(c);
            }
            return result.Append('"').ToString();
        }
    }
}
