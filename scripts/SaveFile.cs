using Godot;

namespace Sigilwoven;

/// <summary>Crash-safe writes for the JSON saves.</summary>
public static class SaveFile
{
    public static void WriteAtomic(string path, string text)
    {
        string temporary = path + ".tmp";
        using (FileAccess? file = FileAccess.Open(temporary, FileAccess.ModeFlags.Write))
        {
            if (file == null)
            {
                GD.PushWarning($"[Save] Could not open {temporary}: {FileAccess.GetOpenError()}");
                return;
            }
            file.StoreString(text);
        }
        Error error = DirAccess.RenameAbsolute(temporary, path);
        if (error != Error.Ok) GD.PushWarning($"[Save] Could not replace {path}: {error}");
    }

    /// <summary>Keeps an unreadable save aside before the next write replaces it with defaults.</summary>
    public static void BackUpUnreadable(string path)
    {
        if (!FileAccess.FileExists(path)) return;
        DirAccess.CopyAbsolute(path, path + ".corrupt");
        GD.PushWarning($"[Save] Unreadable save preserved as {path}.corrupt");
    }
}
