using System;
using Godot;

namespace Sigilwoven;

/// <summary>Instant, styled, screen-clamped tooltips that may hold any control.</summary>
public partial class UiTooltip : CanvasLayer
{
    private static UiTooltip? _instance;
    private Control? _content;
    private Control? _owner;
    private Func<Control?>? _build;
    private float _refresh;

    private UiTooltip()
    {
        Layer = 130;
        ProcessMode = ProcessModeEnum.Always;
    }

    private static UiTooltip Instance(Node context)
    {
        if (_instance != null && IsInstanceValid(_instance)) return _instance;
        _instance = new UiTooltip();
        context.GetTree().Root.CallDeferred(Node.MethodName.AddChild, _instance);
        return _instance;
    }

    /// <summary>Shows the built control while the mouse rests on the owner.</summary>
    public static void Attach(Control owner, Func<Control?> build)
    {
        owner.MouseFilter = Control.MouseFilterEnum.Stop;
        owner.MouseEntered += () => Instance(owner).Open(owner, build);
        owner.MouseExited += () =>
        {
            if (_instance != null && IsInstanceValid(_instance) && _instance._owner == owner) _instance.Close();
        };
    }

    public static void Show(Control owner, Func<Control?> build) => Instance(owner).Open(owner, build);

    public static void HideAll()
    {
        if (_instance != null && IsInstanceValid(_instance)) _instance.Close();
    }

    /// <summary>A bordered rich-text card; the usual tooltip body.</summary>
    public static PanelContainer Card(string bbcode, Color border, float width = 320f)
    {
        StyleBoxFlat style = UiTheme.Box(new Color(0.028f, 0.022f, 0.020f, 0.99f), border, 2, 3, 14);
        style.ShadowColor = new Color(0f, 0f, 0f, 0.65f);
        style.ShadowSize = 10;
        PanelContainer panel = UiKit.Framed(style);
        UiTheme.Apply(panel);
        var text = new RichTextLabel
        {
            BbcodeEnabled = true,
            FitContent = true,
            ScrollActive = false,
            AutowrapMode = TextServer.AutowrapMode.WordSmart,
            CustomMinimumSize = new Vector2(width, 0f),
            Text = bbcode,
        };
        text.AddThemeFontOverride("normal_font", UiTheme.Body);
        text.AddThemeFontOverride("bold_font", UiTheme.Bold);
        text.AddThemeFontSizeOverride("normal_font_size", 15);
        text.AddThemeFontSizeOverride("bold_font_size", 18);
        text.AddThemeColorOverride("default_color", UiTheme.Text);
        panel.AddChild(text);
        return panel;
    }

    private void Open(Control owner, Func<Control?> build)
    {
        Close();
        _owner = owner;
        _build = build;
        Rebuild();
    }

    private void Rebuild()
    {
        if (_content != null) { _content.QueueFree(); _content = null; }
        _content = _build?.Invoke();
        if (_content == null) return;
        AddChild(_content);
        UiKit.IgnoreMouse(_content);
        _content.Modulate = new Color(1f, 1f, 1f, 0f);
        _refresh = 0.5f;
        Place();
    }

    private void Close()
    {
        if (_content != null && IsInstanceValid(_content)) _content.QueueFree();
        _content = null;
        _owner = null;
        _build = null;
    }

    public override void _Process(double delta)
    {
        if (_owner == null) return;
        if (!IsInstanceValid(_owner) || !_owner.IsVisibleInTree()) { Close(); return; }
        // Live values (cooldowns, ranks) are refreshed twice a second.
        _refresh -= (float)delta;
        if (_refresh <= 0f) Rebuild();
        else if (_content != null) _content.Modulate = Colors.White;
        Place();
    }

    private void Place()
    {
        if (_content == null) return;
        _content.ResetSize();
        Vector2 screen = GetViewport().GetVisibleRect().Size;
        Vector2 mouse = GetViewport().GetMousePosition();
        Vector2 size = _content.Size;
        float x = mouse.X + 20f;
        if (x + size.X > screen.X - 8f) x = mouse.X - size.X - 20f;
        // Prefer sitting above the cursor in the lower half so the hotbar stays visible.
        float y = mouse.Y > screen.Y * 0.6f ? mouse.Y - size.Y - 24f : mouse.Y + 20f;
        _content.Position = new Vector2(Mathf.Clamp(x, 8f, Mathf.Max(8f, screen.X - size.X - 8f)), Mathf.Clamp(y, 8f, Mathf.Max(8f, screen.Y - size.Y - 8f)));
    }
}
