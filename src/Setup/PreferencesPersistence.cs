using YamlDotNet.Serialization;

public static class PreferencesPersistence
{
    public static void Save(
        string configPath,
        Dictionary<string, object?> preferenceValues,
        Preferences updated,
        ISerializer serializer
    )
    {
        var updatedValues = new Dictionary<string, object?>(preferenceValues);
        Directory.CreateDirectory(Path.GetDirectoryName(configPath)!);
        var temporaryPath = configPath + ".tmp";
        updatedValues["username"] = updated.Username;
        updatedValues["wifi_enabled"] = updated.WifiEnabled;
        updatedValues["wifi_profile"] = updated.WifiProfile;
        updatedValues["nerd_font"] = updated.NerdFont;
        updatedValues["nerd_font_version"] = updated.NerdFontVersion;
        updatedValues["nerd_font_checksum"] = updated.NerdFontChecksum;
        updatedValues["enable_sms"] = updated.EnableSms;
        updatedValues["calibre_url"] = updated.CalibreUrl;
        updatedValues["keyboard_layout"] = updated.KeyboardLayout;
        updatedValues["keyboard_variant"] = updated.KeyboardVariant;
        updatedValues["auto_login"] = updated.AutoLogin;
        updatedValues["font_size"] = updated.FontSize;
        updatedValues["theme"] = updated.Theme;
        updatedValues["hostname"] = updated.Hostname;
        updatedValues["timezone"] = updated.Timezone;
        updatedValues["enable_discord"] = updated.EnableDiscord;
        updatedValues["enable_email"] = updated.EnableEmail;
        updatedValues["enable_reader"] = updated.EnableReader;
        updatedValues["enable_budgeting"] = updated.EnableBudgeting;
        updatedValues["enable_calculator"] = updated.EnableCalculator;
        File.WriteAllText(temporaryPath, serializer.Serialize(updatedValues));
        File.SetUnixFileMode(temporaryPath, UnixFileMode.UserRead | UnixFileMode.UserWrite);
        File.Move(temporaryPath, configPath, true);
    }
}
