using System;
using Godot;

namespace Sigilwoven;

/// <summary>Full title screen shown before any gameplay input is enabled.</summary>
public partial class MainMenuUI : CanvasLayer
{
    public event Action? Started;

    public MainMenuUI() { Layer = 120; }

    public override void _Ready()
    {
        GameSettings.LoadAndApply(this);
        // The pause and settings layers live beside the title screen and outlast it.
        GetParent().CallDeferred(Node.MethodName.AddChild, new PauseMenuUI());

        var root = new Control { AnchorRight = 1f, AnchorBottom = 1f, MouseFilter = Control.MouseFilterEnum.Stop, ClipContents = true };
        UiTheme.Apply(root);
        AddChild(root);

        var art = new TextureRect
        {
            AnchorRight = 1f, AnchorBottom = 1f,
            Texture = GD.Load<Texture2D>("res://assets/ui/main-menu-background-v2.png"),
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.KeepAspectCovered,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            Modulate = new Color(1.12f, 1.04f, 1f),
        };
        root.AddChild(art);
        // A slow push-in keeps the vista alive.
        art.Resized += () => art.PivotOffset = art.Size * new Vector2(0.7f, 0.45f);
        Tween drift = art.CreateTween().SetLoops().SetTrans(Tween.TransitionType.Sine);
        drift.TweenProperty(art, "scale", Vector2.One * 1.07f, 24f);
        drift.TweenProperty(art, "scale", Vector2.One, 24f);

        var gradient = new Gradient();
        gradient.SetColor(0, new Color(0.008f, 0.006f, 0.008f, 0.97f));
        gradient.SetColor(1, new Color(0.008f, 0.006f, 0.008f, 0f));
        gradient.AddPoint(0.35f, new Color(0.008f, 0.006f, 0.008f, 0.82f));
        root.AddChild(new TextureRect
        {
            AnchorRight = 0.68f, AnchorBottom = 1f,
            Texture = new GradientTexture2D { Gradient = gradient, Width = 256, Height = 4 },
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.Scale,
            MouseFilter = Control.MouseFilterEnum.Ignore,
        });
        root.AddChild(new UiEmbers());

        var column = UiKit.Column(6);
        column.AnchorTop = 0.5f;
        column.AnchorBottom = 0.5f;
        column.OffsetLeft = 96f;
        column.OffsetRight = 596f;
        column.OffsetTop = -290f;
        column.OffsetBottom = 290f;
        column.Alignment = BoxContainer.AlignmentMode.Center;
        root.AddChild(column);

        Label title = UiKit.Label("SIGILWOVEN", 70, UiTheme.Gold, UiTheme.Heading, HorizontalAlignment.Center);
        title.AddThemeConstantOverride("outline_size", 8);
        title.AddThemeColorOverride("font_outline_color", new Color(0.12f, 0.05f, 0.02f));
        title.AddThemeColorOverride("font_shadow_color", new Color(0f, 0f, 0f, 0.9f));
        title.AddThemeConstantOverride("shadow_offset_y", 5);
        column.AddChild(title);
        column.AddChild(UiKit.Label("ECHOES OF THE ABYSS", 19, UiTheme.Bronze, UiTheme.Heading, HorizontalAlignment.Center));
        column.AddChild(new UiDivider(26f));
        column.AddChild(new Control { CustomMinimumSize = new Vector2(0f, 28f) });

        column.AddChild(MenuEntry("ENTER THE SHATTERED REALM", 22, StartGame));
        column.AddChild(MenuEntry("CODEX", 19, () => AddChild(new CodexUI())));
        column.AddChild(MenuEntry("SETTINGS", 19, () => AddChild(new SettingsUI())));
        column.AddChild(MenuEntry("LEAVE GAME", 19, () => GetTree().Quit()));

        column.AddChild(new Control { CustomMinimumSize = new Vector2(0f, 36f) });
        column.AddChild(UiKit.Label("Seven classes  ·  Linked skills  ·  Endless vaults", 15, UiTheme.Muted, null, HorizontalAlignment.Center));
        column.AddChild(UiKit.Label($"Version {ProjectSettings.GetSetting("application/config/version")}", 13, new Color(UiTheme.Muted, 0.7f), null, HorizontalAlignment.Center));

        if (DisplayServer.GetName() == "headless") StartGame();
    }

    /// <summary>A borderless entry that lights up with a gilt band and two diamonds.</summary>
    public static Button MenuEntry(string text, int size, Action pressed)
    {
        Button button = UiKit.Button(text, pressed, size, size + 34f);
        foreach (string state in new[] { "normal", "hover", "pressed", "disabled" }) button.AddThemeStyleboxOverride(state, new StyleBoxEmpty());
        float glow = 0f;
        button.Draw += () =>
        {
            if (!button.IsHovered()) return;
            float w = button.Size.X, h = button.Size.Y;
            var clear = new Color(0.7f, 0.3f, 0.1f, 0f);
            var warm = new Color(0.7f, 0.3f, 0.1f, 0.34f);
            button.DrawPolygon(new[] { new Vector2(0f, 4f), new Vector2(w * 0.5f, 4f), new Vector2(w * 0.5f, h - 4f), new Vector2(0f, h - 4f) }, new[] { clear, warm, warm, clear });
            button.DrawPolygon(new[] { new Vector2(w * 0.5f, 4f), new Vector2(w, 4f), new Vector2(w, h - 4f), new Vector2(w * 0.5f, h - 4f) }, new[] { warm, clear, clear, warm });
            foreach (float y in new[] { 4f, h - 4f })
            {
                button.DrawPolylineColors(new[] { new Vector2(20f, y), new Vector2(w * 0.5f, y), new Vector2(w - 20f, y) }, new[] { new Color(UiTheme.Bronze, 0f), UiTheme.Gold, new Color(UiTheme.Bronze, 0f) }, 1f);
            }
            float half = button.GetThemeFont("font").GetStringSize(button.Text, HorizontalAlignment.Left, -1f, size).X * 0.5f + 24f;
            UiOrnaments.Diamond(button, new Vector2(w * 0.5f - half, h * 0.5f), 6f + glow, UiTheme.Gold);
            UiOrnaments.Diamond(button, new Vector2(w * 0.5f + half, h * 0.5f), 6f + glow, UiTheme.Gold);
        };
        button.MouseEntered += button.QueueRedraw;
        button.MouseExited += button.QueueRedraw;
        return button;
    }

    private void StartGame()
    {
        UiTooltip.HideAll();
        Started?.Invoke();
        QueueFree();
    }
}
