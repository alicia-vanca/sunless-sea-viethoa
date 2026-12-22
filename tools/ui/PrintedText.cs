using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace VietHoa
{
    // Vài ảnh của game in liền chữ: tên ô trên ảnh thân tàu, tiêu đề trang di sản, câu trích mở đầu.
    // Xoá chữ trên bản sao trong bộ nhớ rồi đặt nhãn thường lên trên.
    // Ảnh gốc của game không bị sửa và không đi kèm bản vá.
    internal static class PrintedText
    {
        private struct Label
        {
            public string Key, Font;
            public int X, Y, Width, Height, Size;
            public FontStyle Style;

            // Tâm, bề rộng và bề cao vùng chữ, tính từ góc trên bên trái ảnh.
            public Label(string key, int x, int y, int width, int height, string font, int size, FontStyle style)
            {
                Key = key; X = x; Y = y; Width = width; Height = height;
                Font = font; Size = size; Style = style;
            }
        }

        private sealed class Copy
        {
            public Texture2D Image;
            public Color32[] Inks;
            public Sprite Sprite;
        }

        private const string Serif = "DroidSerif_native", Capitals = "TrajanPro_native";

        private static Label Slot(string key, int x, int y)
        {
            return new Label(key, x, y, x < 180 ? 68 : 62, 14, Serif, 11, FontStyle.Bold);
        }

        private static Label Header(string key)
        {
            return new Label(key, 265, 17, 300, 16, Capitals, 16, FontStyle.Bold);
        }

        private static Label Quote(string key, int y)
        {
            return new Label(key, 512, y, 1024, 26, Capitals, 28, FontStyle.Normal);
        }

        private static Label Advice(string key, int y)
        {
            return new Label(key, 525, y, 700, 26, Serif, 22, FontStyle.Italic);
        }

        private static readonly Label[] ship =
        {
            Slot("DECK", 69, 256), Slot("AUXILIARY", 69, 346), Slot("AFT", 69, 436),
            Slot("FORWARD", 289, 256), Slot("BRIDGE", 289, 346), Slot("ENGINES", 289, 436)
        };

        private static readonly Dictionary<string, Label[]> pictures = new Dictionary<string, Label[]>
        {
            { "legacy_header_joy", new [] { Header("legacy_header_joy") } },
            { "legacy_header_memoriam", new [] { Header("legacy_header_memoriam") } },
            { "legacy_header_redemption", new [] { Header("legacy_header_redemption") } },
            { "splash-screen", new []
                {
                    Quote("splash-quote-1", 112), Quote("splash-quote-2", 146),
                    Advice("splash-advice-1", 431), Advice("splash-advice-2", 467), Advice("splash-advice-3", 504)
                } }
        };

        private static readonly Dictionary<Texture, Copy> copies = new Dictionary<Texture, Copy>();
        private static IDictionary<string, Font> faces;
        private static Action<string> warn;

        internal static void Install(Harmony patches, IDictionary<string, Font> fonts, Action<string> report)
        {
            faces = fonts;
            warn = report;
            Attach(patches, "Sunless.Game.UI.Hold.ShipLayoutPanel", "RelabelShip");
            Attach(patches, "Sunless.Game.UI.Legacy.LegacyPanel", "RelabelScene");
            SceneManager.sceneLoaded += OnScene;
            RelabelScene();
        }

        private static void Attach(Harmony patches, string type, string handler)
        {
            var panel = AccessTools.TypeByName(type);
            var build = panel == null ? null : AccessTools.GetDeclaredConstructors(panel, false);
            if (build == null || build.Count != 1) { warn("Bo qua chu in trong anh: khong thay " + type); return; }
            patches.Patch(build[0], postfix: new HarmonyMethod(typeof(PrintedText), handler));
        }

        private static void OnScene(Scene scene, LoadSceneMode mode)
        {
            RelabelScene();
        }

        // Ảnh thân tàu có chín mẫu, cùng cỡ và cùng chỗ đặt nhãn.
        private static void RelabelShip(RawImage ____shipImage)
        {
            try
            {
                var source = ____shipImage == null ? null : ____shipImage.texture;
                if (source == null || source.width != 360 || source.height != 522) return;
                var copy = Clean(source, ship);
                Place(____shipImage.transform, copy, ship);
                ____shipImage.texture = copy.Image;
            }
            catch (Exception e) { warn("Bo qua chu in trong anh: " + e.Message); }
        }

        private static void RelabelScene()
        {
            try
            {
                foreach (var item in Resources.FindObjectsOfTypeAll<Image>())
                {
                    Label[] labels;
                    var old = item == null ? null : item.sprite;
                    if (old == null || !item.gameObject.scene.IsValid() || old.texture == null
                        || !pictures.TryGetValue(old.name, out labels)
                        || old.rect.size != new Vector2(old.texture.width, old.texture.height)
                        || copies.Values.Any(c => c.Sprite == old)) continue;
                    var copy = Clean(old.texture, labels);
                    if (copy.Sprite == null)
                    {
                        copy.Sprite = Sprite.Create(copy.Image, new Rect(0, 0, copy.Image.width, copy.Image.height),
                            new Vector2(0.5f, 0.5f), old.pixelsPerUnit, 0, SpriteMeshType.FullRect, old.border);
                        copy.Sprite.name = old.name;
                    }
                    Place(item.transform, copy, labels);
                    item.sprite = copy.Sprite;
                }
            }
            catch (Exception e) { warn("Bo qua chu in trong anh: " + e.Message); }
        }

        private static Copy Clean(Texture source, Label[] labels)
        {
            Copy copy;
            if (copies.TryGetValue(source, out copy) && copy.Image != null) return copy;
            int width = source.width, height = source.height;
            var buffer = RenderTexture.GetTemporary(width, height, 0, RenderTextureFormat.ARGB32);
            var active = RenderTexture.active;
            var image = new Texture2D(width, height, TextureFormat.RGBA32, false);
            try
            {
                Graphics.Blit(source, buffer);
                RenderTexture.active = buffer;
                image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            }
            finally
            {
                RenderTexture.active = active;
                RenderTexture.ReleaseTemporary(buffer);
            }
            var pixels = image.GetPixels32();
            var inks = labels.Select(label => Erase(pixels, width, height, label)).ToArray();
            image.SetPixels32(pixels);
            image.wrapMode = TextureWrapMode.Clamp;
            image.name = source.name;
            image.Apply(false, false);
            return copies[source] = new Copy { Image = image, Inks = inks };
        }

        // Nối hàng ngay trên và ngay dưới vùng chữ. Trả về màu khác nền nhất,
        // nhờ đó nhãn của ô bị khoá vẫn nhạt như ảnh gốc.
        private static Color32 Erase(Color32[] pixels, int width, int height, Label label)
        {
            var ink = new Color32(0, 0, 0, 255);
            int most = -1;
            int top = height - 1 - (label.Y - label.Height / 2), bottom = height - 1 - (label.Y + label.Height / 2);
            int left = Math.Max(0, label.X - label.Width / 2), right = Math.Min(width, label.X + label.Width / 2);
            for (int x = left; x < right; x++)
            {
                Color32 above = pixels[(top + 1) * width + x], below = pixels[(bottom - 1) * width + x];
                for (int y = bottom; y <= top; y++)
                {
                    int at = y * width + x;
                    var old = pixels[at];
                    int far = Math.Abs(old.r - above.r) + Math.Abs(old.g - above.g) + Math.Abs(old.b - above.b)
                        + 3 * Math.Abs(old.a - above.a);
                    if (far > most) { most = far; ink = old; }
                    pixels[at] = Color32.Lerp(below, above, (y - bottom + 1f) / (top - bottom + 2f));
                }
            }
            return ink;
        }

        private static void Place(Transform parent, Copy copy, Label[] labels)
        {
            for (int i = 0; i < labels.Length; i++)
            {
                var label = labels[i];
                var item = new GameObject("PrintedText", typeof(RectTransform));
                var place = (RectTransform)item.transform;
                place.SetParent(parent, false);
                place.anchorMin = place.anchorMax = new Vector2((float)label.X / copy.Image.width,
                    1 - (float)label.Y / copy.Image.height);
                place.pivot = new Vector2(0.5f, 0.5f);
                place.sizeDelta = new Vector2(label.Width, label.Height);
                place.anchoredPosition = Vector2.zero;
                var text = item.AddComponent<Text>();
                text.font = faces[label.Font];
                text.fontSize = label.Size;
                text.fontStyle = label.Style;
                text.alignment = TextAnchor.MiddleCenter;
                text.horizontalOverflow = HorizontalWrapMode.Overflow;
                text.verticalOverflow = VerticalWrapMode.Overflow;
                text.raycastTarget = false;
                text.color = copy.Inks[i];
                text.text = label.Key;
            }
        }

        internal static void Clear()
        {
            SceneManager.sceneLoaded -= OnScene;
            foreach (var copy in copies.Values)
            {
                if (copy.Sprite != null) UnityEngine.Object.Destroy(copy.Sprite);
                if (copy.Image != null) UnityEngine.Object.Destroy(copy.Image);
            }
            copies.Clear();
            faces = null;
        }
    }
}
