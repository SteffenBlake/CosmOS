using System.Text.RegularExpressions;

public sealed record KeyboardLayout(string Layout, string Variant, string Label);

public static class KeyboardLayouts
{
    public static IReadOnlyList<KeyboardLayout> ReadInstalledAndCurrentLayouts()
    {
        var choices = new List<KeyboardLayout>
        {
            new("cosmos", "jp", "Japanese (Cosmo keyboard, Latin)"),
            new("cosmos", "jp_kana", "Japanese (Cosmo keyboard, Kana)")
        };
        var section = "";
        foreach (var line in File.ReadLines("/usr/share/X11/xkb/rules/base.lst"))
        {
            if (line.StartsWith('!'))
            {
                section = line[1..].Trim();
                continue;
            }
            var fields = line.Trim().Split((char[]?)null, 2, StringSplitOptions.RemoveEmptyEntries);
            if (fields.Length != 2)
            {
                continue;
            }
            if (section == "layout")
            {
                choices.Add(new(fields[0], "", fields[1]));
            }
            else if (section == "variant")
            {
                AddVariantChoice(choices, fields[0], fields[1]);
            }
        }
        var current = ReadSystemLayout();
        if (!choices.Any(choice => choice.Layout == current.Layout && choice.Variant == current.Variant))
        {
            var label = current.Variant.Length == 0 ? current.Layout : $"{current.Layout} ({current.Variant})";
            choices.Add(new(current.Layout, current.Variant, label));
        }
        return choices;
    }

    private static void AddVariantChoice(List<KeyboardLayout> choices, string variantName, string description)
    {
        var variant = Regex.Match(description, @"^(\S+):\s*(.+)$");
        if (!variant.Success)
        {
            return;
        }
        choices.Add(new(variant.Groups[1].Value, variantName, variant.Groups[2].Value));
    }

    public static (string Layout, string Variant) ReadSystemLayout()
    {
        var settings = new Dictionary<string, string>();
        foreach (var line in File.ReadLines("/etc/default/keyboard"))
        {
            var fields = line.Trim().Split('=', 2);
            if (fields.Length == 2)
            {
                settings[fields[0].Trim()] = fields[1].Trim().Trim('"', '\'');
            }
        }
        if (!settings.TryGetValue("XKBLAYOUT", out var layout) || string.IsNullOrWhiteSpace(layout))
        {
            throw new Exception("The system keyboard layout is missing from /etc/default/keyboard.");
        }
        return (layout, settings.GetValueOrDefault("XKBVARIANT", ""));
    }
}
