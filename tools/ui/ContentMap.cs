using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;

namespace VietHoa
{
    // Các vị trí tính bằng byte UTF-8 trên chuỗi File.ReadAllText trả về (không BOM).
    public sealed class ContentMap
    {
        private static readonly Encoding Utf8 = new UTF8Encoding(false, true);
        private readonly Dictionary<string, Document> files =
            new Dictionary<string, Document>(StringComparer.OrdinalIgnoreCase);

        private sealed class Edit
        {
            public int Start;
            public int Length;
            public byte[] Value;
        }

        private sealed class Document
        {
            public byte[] SourceHash;
            public readonly List<Edit> Edits = new List<Edit>();
        }

        public int Count { get { return files.Count; } }

        public ContentMap(string path)
        {
            using (var stream = File.OpenRead(path))
            using (var input = new BinaryReader(stream, Utf8))
            {
                if (Encoding.ASCII.GetString(input.ReadBytes(4)) != "VI01")
                    throw new InvalidDataException("Sai định dạng content.bin.");
                while (stream.Position < stream.Length)
                {
                    string name = Utf8.GetString(ReadBlock(input));
                    if (!System.Text.RegularExpressions.Regex.IsMatch(name,
                        @"\A(entities|encyclopaedia|geography)/[A-Za-z]+\.json\z"))
                        throw new InvalidDataException("Đường dẫn nội dung không hợp lệ.");
                    var doc = new Document { SourceHash = input.ReadBytes(32) };
                    int count = input.ReadInt32();
                    if (count <= 0) throw new InvalidDataException(name);
                    int end = 0;
                    for (int i = 0; i < count; i++)
                    {
                        var edit = new Edit {
                            Start = input.ReadInt32(), Length = input.ReadInt32(), Value = ReadBlock(input)
                        };
                        if (edit.Start < end || edit.Length < 2 || edit.Value.Length < 2
                            || edit.Value[0] != '"' || edit.Value[edit.Value.Length - 1] != '"')
                            throw new InvalidDataException(name);
                        end = checked(edit.Start + edit.Length);
                        doc.Edits.Add(edit);
                    }
                    files.Add(name, doc);
                }
            }
        }

        private static byte[] ReadBlock(BinaryReader input)
        {
            int size = input.ReadInt32();
            if (size <= 0 || size > input.BaseStream.Length - input.BaseStream.Position)
                throw new InvalidDataException("Khối dữ liệu thiếu hoặc sai độ dài.");
            return input.ReadBytes(size);
        }

        private static void Check(string name, Document doc, byte[] bytes)
        {
            using (var sha = SHA256.Create())
                if (!sha.ComputeHash(bytes).SequenceEqual(doc.SourceHash))
                    throw new InvalidDataException("Dữ liệu gốc đã đổi, cần dựng lại mod: " + name);
        }

        // Tên quality và các token tham chiếu phải cùng phiên bản ở tất cả tài liệu.
        public void VerifySources(string root)
        {
            foreach (var item in files)
            {
                string path = Path.Combine(root, item.Key);
                Check(item.Key, item.Value, Utf8.GetBytes(File.ReadAllText(path, Utf8)));
            }
        }

        public string Translate(string relative, string value)
        {
            Document doc;
            if (String.IsNullOrEmpty(value) || String.IsNullOrEmpty(relative)
                || !files.TryGetValue(relative.Replace('\\', '/'), out doc)) return value;
            byte[] source = Utf8.GetBytes(value);
            Check(relative, doc, source);
            int size = source.Length;
            foreach (var edit in doc.Edits) size = checked(size + edit.Value.Length - edit.Length);
            using (var output = new MemoryStream(size))
            {
                int start = 0;
                foreach (var edit in doc.Edits)
                {
                    if (edit.Start + edit.Length > source.Length || source[edit.Start] != '"'
                        || source[edit.Start + edit.Length - 1] != '"') throw new InvalidDataException(relative);
                    output.Write(source, start, edit.Start - start);
                    output.Write(edit.Value, 0, edit.Value.Length);
                    start = edit.Start + edit.Length;
                }
                output.Write(source, start, source.Length - start);
                return Utf8.GetString(output.GetBuffer(), 0, size);
            }
        }
    }
}
