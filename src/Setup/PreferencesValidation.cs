using System.Text.RegularExpressions;

public static class PreferencesValidation
{
    public static void Validate(Preferences preferences)
    {
        if (preferences.FontSize < 8 || preferences.FontSize > 24 || !double.IsFinite(preferences.FontSize))
        {
            throw new Exception("Font size must be between 8 and 24.");
        }
        if (preferences.Theme is not ("dark" or "light"))
        {
            throw new Exception("Choose dark or light.");
        }
        if (preferences.Username == "root" || !Regex.IsMatch(preferences.Username, "^[a-z][a-z0-9_-]{0,30}$"))
        {
            throw new Exception("Choose a non-root username using lowercase letters, digits, hyphens or underscores.");
        }
        ValidateHostname(preferences.Hostname);
        ValidateKeyboardLayout(preferences.KeyboardLayout, preferences.KeyboardVariant);
        ValidateTimezone(preferences.Timezone);
    }

    private static void ValidateHostname(string hostname)
    {
        if (string.IsNullOrWhiteSpace(hostname) || !Regex.IsMatch(hostname, "^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$"))
        {
            throw new Exception("Use a hostname containing lowercase letters, digits and hyphens.");
        }
    }

    private static void ValidateKeyboardLayout(string keyboardLayout, string keyboardVariant)
    {
        if (!KeyboardLayouts.ReadInstalledAndCurrentLayouts().Any(layout => layout.Layout == keyboardLayout
            && layout.Variant == keyboardVariant))
        {
            throw new Exception("Choose an installed keyboard layout.");
        }
    }

    private static void ValidateTimezone(string timezone)
    {
        if (!SystemTimezones.IsInstalled(timezone))
        {
            throw new Exception("Choose an installed timezone.");
        }
    }
}
