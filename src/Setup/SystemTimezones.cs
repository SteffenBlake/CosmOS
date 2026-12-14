public static class SystemTimezones
{
    public static IReadOnlyList<string> ReadInstalled(string currentTimezone)
    {
        return TimeZoneInfo.GetSystemTimeZones()
            .Select(timezone => timezone.Id)
            .Append("Etc/UTC")
            .Append(currentTimezone)
            .Where(IsInstalled)
            .Distinct(StringComparer.Ordinal)
            .Order(StringComparer.Ordinal)
            .ToList();
    }

    public static bool IsInstalled(string timezone)
    {
        if (string.IsNullOrWhiteSpace(timezone) || timezone.StartsWith('/') || timezone.Split('/').Contains(".."))
        {
            return false;
        }
        return File.Exists(Path.Combine("/usr/share/zoneinfo", timezone))
            && TimeZoneInfo.TryFindSystemTimeZoneById(timezone, out _);
    }
}
