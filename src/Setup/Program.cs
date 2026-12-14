using System.Runtime.Versioning;
using Terminal.Gui;
using YamlDotNet.Serialization;
using YamlDotNet.Serialization.NamingConventions;

[assembly: SupportedOSPlatform("linux")]

if (!OperatingSystem.IsLinux())
{
    throw new PlatformNotSupportedException("CosmOS setup requires Linux.");
}
var section = "welcome";
var updateFont = args.SequenceEqual(new[] { "--section", "font", "--update" });
if (updateFont)
{
    section = "font";
}
else if (args.Length > 0 && !args.SequenceEqual(new[] { "--validate" }))
{
    if (args.Length != 2 || args[0] != "--section"
        || args[1] is not ("welcome" or "display" or "system" or "applications" or "font" or "network" or "services"))
    {
        Console.Error.WriteLine(
            "Usage: cosmos config [--section welcome|display|system|applications|font|network|services] [--update]"
        );
        Environment.ExitCode = 2;
        return;
    }
    section = args[1];
}
var configHome = Environment.GetEnvironmentVariable("XDG_CONFIG_HOME")
    ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".config");
var configDir = Path.Combine(configHome, "cosmos");
var configPath = Path.Combine(configDir, "config.yaml");
var serializer = new SerializerBuilder()
    .WithNamingConvention(UnderscoredNamingConvention.Instance)
    .Build();
var deserializer = new DeserializerBuilder()
    .WithNamingConvention(UnderscoredNamingConvention.Instance)
    .WithAttemptingUnquotedStringTypeDeserialization()
    .IgnoreUnmatchedProperties()
    .Build();
var existingYaml = File.Exists(configPath) ? File.ReadAllText(configPath) : "";
var preferences = existingYaml.Length > 0
    ? deserializer.Deserialize<Preferences>(existingYaml) ?? new Preferences()
    : new Preferences();
(preferences.KeyboardLayout, preferences.KeyboardVariant) = KeyboardLayouts.ReadSystemLayout();
var preferenceValues = existingYaml.Length > 0
    ? deserializer.Deserialize<Dictionary<string, object?>>(existingYaml) ?? new Dictionary<string, object?>()
    : new Dictionary<string, object?>();
if (updateFont)
{
    var latest = NerdFonts.RefreshCatalog().First(font => font.Asset == preferences.NerdFont);
    preferences.NerdFontVersion = latest.Version;
    preferences.NerdFontChecksum = latest.Checksum;
    PreferencesPersistence.Save(configPath, preferenceValues, preferences, serializer);
    Console.WriteLine($"Selected {latest.Asset} {latest.Version}. Run cosmos apply to install it.");
    return;
}
if (args.Contains("--validate"))
{
    PreferencesValidation.Validate(preferences);
    Console.WriteLine("Configuration valid");
    return;
}

Environment.ExitCode = 1;
Application.Init();
try
{
    var window = new SetupWindow(preferences, section, (updated, password) =>
    {
        PreferencesValidation.Validate(updated);
        PreferencesPersistence.Save(configPath, preferenceValues, updated, serializer);
        PendingPassword.SaveOrClear(password);
        Environment.ExitCode = 0;
    });
    Application.Top.Add(window);
    Application.Run();
}
finally
{
    Application.Shutdown();
}
