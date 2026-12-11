public sealed class Preferences
{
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
