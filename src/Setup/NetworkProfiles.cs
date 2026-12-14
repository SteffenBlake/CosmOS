using System.Diagnostics;

public sealed record NetworkProfile(string Uuid, string Name);

public static class NetworkProfiles
{
    public static IReadOnlyList<NetworkProfile> ReadSavedWifi()
    {
        var startInfo = new ProcessStartInfo("nmcli")
        {
            RedirectStandardOutput = true,
            RedirectStandardError = true
        };
        var arguments = new[]
        {
            "--terse", "--escape", "no", "--fields", "UUID,NAME,TYPE", "connection", "show"
        };
        foreach (var argument in arguments)
        {
            startInfo.ArgumentList.Add(argument);
        }
        try
        {
            using var process = Process.Start(startInfo)!;
            var output = process.StandardOutput.ReadToEnd();
            process.WaitForExit();
            return output.Split('\n').Select(ParseProfile).OfType<NetworkProfile>().ToList();
        }
        catch (System.ComponentModel.Win32Exception)
        {
            return [];
        }
    }

    private static NetworkProfile? ParseProfile(string line)
    {
        var firstSeparator = line.IndexOf(':');
        var lastSeparator = line.LastIndexOf(':');
        if (firstSeparator < 0 || lastSeparator <= firstSeparator || !line.EndsWith(":802-11-wireless"))
        {
            return null;
        }
        return new NetworkProfile(line[..firstSeparator], line[(firstSeparator + 1)..lastSeparator]);
    }
}
