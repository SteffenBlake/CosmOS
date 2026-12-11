public static class PendingPassword
{
    public static void SaveOrClear(string password)
    {
        var runtimeDirectory = Environment.GetEnvironmentVariable("XDG_RUNTIME_DIR");
        if (string.IsNullOrEmpty(runtimeDirectory))
        {
            if (password.Length == 0)
            {
                return;
            }
            throw new Exception("A user runtime directory is required to stage a password change.");
        }
        var passwordDirectory = Path.Combine(runtimeDirectory, "cosmos");
        var passwordPath = Path.Combine(passwordDirectory, "password");
        if (password.Length == 0)
        {
            try
            {
                File.Delete(passwordPath);
                File.Delete(passwordPath + ".tmp");
            }
            catch (DirectoryNotFoundException)
            {
                // An absent staging directory means there is no pending password change.
            }
            return;
        }
        Directory.CreateDirectory(
            passwordDirectory,
            UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute
        );
        var temporaryPath = passwordPath + ".tmp";
        File.WriteAllText(temporaryPath, password + "\n");
        File.SetUnixFileMode(temporaryPath, UnixFileMode.UserRead | UnixFileMode.UserWrite);
        File.Move(temporaryPath, passwordPath, true);
    }
}
