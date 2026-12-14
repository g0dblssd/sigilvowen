using Godot;

namespace Sigilwoven;

public enum GraphicsQuality { Low, Medium, High }

/// <summary>
/// World rendering preset. Read once at world build from SIGIL_QUALITY=low|medium|high or from
/// user://graphics.cfg ([video] quality="..."); Medium by default. A settings screen can call
/// <see cref="Save"/>; the new preset applies on the next launch.
/// </summary>
public static class WorldSettings
{
    private const string Path = "user://graphics.cfg";
    private static GraphicsQuality? _quality;

    public static GraphicsQuality Quality => _quality ??= Load();

    public static float ScatterDensity => Quality switch { GraphicsQuality.Low => 0.35f, GraphicsQuality.High => 1.25f, _ => 0.85f };
    public static bool Ssao => Quality != GraphicsQuality.Low;
    public static bool SunShadows => Quality != GraphicsQuality.Low;
    public static int LocalShadowBudget => Quality switch { GraphicsQuality.Low => 0, GraphicsQuality.High => 5, _ => 2 };
    public static float ParticleScale => Quality switch { GraphicsQuality.Low => 0.45f, GraphicsQuality.High => 1.3f, _ => 1f };

    public static void Save(GraphicsQuality quality)
    {
        var config = new ConfigFile();
        config.SetValue("video", "quality", quality.ToString().ToLowerInvariant());
        config.Save(Path);
        _quality = quality;
    }

    private static GraphicsQuality Load()
    {
        string value = OS.GetEnvironment("SIGIL_QUALITY");
        if (string.IsNullOrEmpty(value))
        {
            var config = new ConfigFile();
            if (config.Load(Path) == Error.Ok) value = config.GetValue("video", "quality", "medium").AsString();
        }
        return System.Enum.TryParse(value, true, out GraphicsQuality quality) ? quality : GraphicsQuality.Medium;
    }
}
