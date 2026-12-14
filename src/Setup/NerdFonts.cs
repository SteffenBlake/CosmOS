using System.Text.Json;

public sealed record NerdFontRelease(string Asset, string Version, string Checksum);

public static class NerdFonts
{
    private static readonly string CachePath = Path.Combine(
        Environment.GetEnvironmentVariable("XDG_CACHE_HOME")
            ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".cache"),
        "cosmos", "fonts.json"
    );

    public static IReadOnlyList<NerdFontRelease> ReadCatalog()
    {
        if (File.Exists(CachePath))
        {
            return JsonSerializer.Deserialize<List<NerdFontRelease>>(File.ReadAllText(CachePath)) ?? [];
        }
        return new[] { "UbuntuMono", "JetBrainsMono", "FiraCode", "Hack", "DejaVuSansMono", "CascadiaCode" }
            .Select(asset => new NerdFontRelease(asset, "v3.5.1", ""))
            .ToList();
    }

    public static IReadOnlyList<NerdFontRelease> RefreshCatalog()
    {
        using var client = new HttpClient { Timeout = TimeSpan.FromSeconds(20) };
        client.DefaultRequestHeaders.UserAgent.ParseAdd("CosmOS");
        var response = client.GetStringAsync(
            "https://api.github.com/repos/ryanoasis/nerd-fonts/releases/latest"
        ).GetAwaiter().GetResult();
        using var document = JsonDocument.Parse(response);
        var version = document.RootElement.GetProperty("tag_name").GetString()!;
        var fonts = document.RootElement.GetProperty("assets").EnumerateArray()
            .Where(asset => IsFontArchive(asset.GetProperty("name").GetString()!))
            .Select(asset => ReadRelease(asset, version))
            .OrderBy(font => font.Asset)
            .ToList();
        Directory.CreateDirectory(Path.GetDirectoryName(CachePath)!);
        var temporaryPath = CachePath + ".tmp";
        File.WriteAllText(temporaryPath, JsonSerializer.Serialize(fonts));
        File.Move(temporaryPath, CachePath, overwrite: true);
        return fonts;
    }

    private static bool IsFontArchive(string name)
    {
        return name.EndsWith(".zip") && name is not ("FontPatcher.zip" or "NerdFontsSymbolsOnly.zip");
    }

    private static NerdFontRelease ReadRelease(JsonElement asset, string version)
    {
        var digest = asset.TryGetProperty("digest", out var value) ? value.GetString() ?? "" : "";
        return new NerdFontRelease(
            Path.GetFileNameWithoutExtension(asset.GetProperty("name").GetString()!),
            version,
            digest.StartsWith("sha256:") ? digest[7..] : ""
        );
    }
}
