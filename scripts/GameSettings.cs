using Godot;

namespace Sigilwoven;

/// <summary>Display and comfort options, saved to user://settings.cfg (separate from game saves).</summary>
public static class GameSettings
{
    private const string Path = "user://settings.cfg";
    public static readonly Vector2I[] Resolutions = { new(1280, 720), new(1366, 768), new(1600, 900), new(1920, 1080), new(2560, 1440) };
    public static readonly float[] UiScales = { 0.85f, 0.9f, 1f, 1.1f, 1.2f };
    public static readonly float[] RenderScales = { 0.5f, 0.67f, 0.85f, 1f };

    public static bool Fullscreen { get; set; }
    public static Vector2I Resolution { get; set; } = new(1600, 900);
    public static float UiScale { get; set; } = 1f;
    public static float RenderScale { get; set; } = 1f;
    public static bool VSync { get; set; } = true;
    public static bool ScreenShake { get; set; } = true;

    private static bool _loaded;

    public static void LoadAndApply(Node context)
    {
        if (_loaded || DisplayServer.GetName() == "headless") return;
        _loaded = true;
        var file = new ConfigFile();
        if (file.Load(Path) != Error.Ok)
        {
            // First run: leave the window as launched unless it does not fit the screen.
            Vector2I screen = DisplayServer.ScreenGetSize();
            Resolution = DisplayServer.WindowGetSize();
            if (screen.X < Resolution.X || screen.Y < Resolution.Y)
            {
                Resolution = new Vector2I(1280, 720);
                Apply(context);
            }
            return;
        }
        Fullscreen = file.GetValue("display", "fullscreen", false).AsBool();
        Resolution = new Vector2I(
            Mathf.Clamp(file.GetValue("display", "width", 1600).AsInt32(), 960, 7680),
            Mathf.Clamp(file.GetValue("display", "height", 900).AsInt32(), 540, 4320));
        UiScale = Mathf.Clamp(file.GetValue("display", "ui_scale", 1f).AsSingle(), 0.85f, 1.2f);
        RenderScale = Mathf.Clamp(file.GetValue("display", "render_scale", 1f).AsSingle(), 0.5f, 1f);
        VSync = file.GetValue("display", "vsync", true).AsBool();
        ScreenShake = file.GetValue("game", "screen_shake", true).AsBool();
        Apply(context);
    }

    public static void Apply(Node context)
    {
        if (DisplayServer.GetName() == "headless") return;
        Window window = context.GetTree().Root;
        if (Fullscreen)
        {
            window.Mode = Window.ModeEnum.Fullscreen;
        }
        else
        {
            window.Mode = Window.ModeEnum.Windowed;
            if (window.Size != Resolution)
            {
                window.Size = Resolution;
                int screen = window.CurrentScreen;
                Vector2I origin = DisplayServer.ScreenGetPosition(screen);
                Vector2I space = DisplayServer.ScreenGetSize(screen) - Resolution;
                window.Position = origin + new Vector2I(Mathf.Max(0, space.X / 2), Mathf.Max(0, space.Y / 2));
            }
        }
        window.ContentScaleFactor = UiScale;
        window.Scaling3DScale = RenderScale;
        DisplayServer.WindowSetVsyncMode(VSync ? DisplayServer.VSyncMode.Enabled : DisplayServer.VSyncMode.Disabled);
    }

    public static void Save()
    {
        var file = new ConfigFile();
        file.SetValue("display", "fullscreen", Fullscreen);
        file.SetValue("display", "width", Resolution.X);
        file.SetValue("display", "height", Resolution.Y);
        file.SetValue("display", "ui_scale", UiScale);
        file.SetValue("display", "render_scale", RenderScale);
        file.SetValue("display", "vsync", VSync);
        file.SetValue("game", "screen_shake", ScreenShake);
        Error error = file.Save(Path);
        if (error != Error.Ok) GD.PushWarning($"[Settings] Save failed: {error}");
    }
}
