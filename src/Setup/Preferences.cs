public sealed class Preferences
{
    public string Username { get; set; } = Environment.UserName;
    public bool WifiEnabled { get; set; } = true;
    public string WifiProfile { get; set; } = "";
    public string NerdFont { get; set; } = "UbuntuMono";
    public string NerdFontVersion { get; set; } = "v3.5.1";
    public string NerdFontChecksum { get; set; } = "";
    public bool EnableSms { get; set; } = false;
    public string CalibreUrl { get; set; } = "";
    public bool AutoLogin { get; set; } = false;
    public bool EnableDiscord { get; set; } = true;
    public bool EnableEmail { get; set; } = true;
    public bool EnableReader { get; set; } = true;
    public bool EnableBudgeting { get; set; } = true;
    public bool EnableCalculator { get; set; } = true;
    public double FontSize { get; set; } = 12;
    public string Theme { get; set; } = "dark";
    public string Hostname { get; set; } = "cosmos";
    public string KeyboardLayout { get; set; } = "";
    public string KeyboardVariant { get; set; } = "";
    public string Timezone { get; set; } = "Etc/UTC";
}
