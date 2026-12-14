using System;
using Godot;

namespace Sigilwoven;

/// <summary>Small constructors for the code-built interface.</summary>
public static class UiKit
{
    public static Label Label(string text, int size = 16, Color? color = null, Font? font = null, HorizontalAlignment align = HorizontalAlignment.Left)
    {
        var label = new Label { Text = text, HorizontalAlignment = align, MouseFilter = Control.MouseFilterEnum.Ignore };
        label.AddThemeFontSizeOverride("font_size", size);
        if (color.HasValue) label.AddThemeColorOverride("font_color", color.Value);
        if (font != null) label.AddThemeFontOverride("font", font);
        return label;
    }

    public static Label Wrapped(string text, int size = 16, Color? color = null, float minWidth = 100f)
    {
        Label label = Label(text, size, color);
        label.AutowrapMode = TextServer.AutowrapMode.WordSmart;
        label.CustomMinimumSize = new Vector2(minWidth, 0f);
        label.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        return label;
    }

    // Buttons never take keyboard focus: Space is the dodge key and must not "click" them.
    public static Button Button(string text, Action pressed, int size = 16, float height = 40f)
    {
        var button = new Button { Text = text, CustomMinimumSize = new Vector2(0f, height), FocusMode = Control.FocusModeEnum.None };
        button.AddThemeFontSizeOverride("font_size", size);
        button.Pressed += pressed;
        return button;
    }

    public static TextureRect Icon(Texture2D texture, Vector2 size) => new()
    {
        Texture = texture,
        CustomMinimumSize = size,
        ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
        StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
        MouseFilter = Control.MouseFilterEnum.Ignore,
    };

    public static VBoxContainer Column(int separation = 8)
    {
        var box = new VBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        box.AddThemeConstantOverride("separation", separation);
        return box;
    }

    public static HBoxContainer Row(int separation = 8)
    {
        var box = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        box.AddThemeConstantOverride("separation", separation);
        return box;
    }

    public static PanelContainer Framed(StyleBox style)
    {
        var panel = new PanelContainer();
        panel.AddThemeStyleboxOverride("panel", style);
        return panel;
    }

    public static ScrollContainer Scroll(Control content)
    {
        var scroll = new ScrollContainer
        {
            SizeFlagsVertical = Control.SizeFlags.ExpandFill,
            SizeFlagsHorizontal = Control.SizeFlags.ExpandFill,
            HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled,
        };
        content.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        scroll.AddChild(content);
        return scroll;
    }

    public static void Clear(Node parent)
    {
        foreach (Node child in parent.GetChildren())
        {
            parent.RemoveChild(child);
            child.QueueFree();
        }
    }

    public static void IgnoreMouse(Node node)
    {
        if (node is Control control) control.MouseFilter = Control.MouseFilterEnum.Ignore;
        foreach (Node child in node.GetChildren()) IgnoreMouse(child);
    }

    public static string Hex(Color color) => "#" + color.ToHtml(false);
}

/// <summary>Modal frame: dimmed backdrop, centred panel that shrinks to fit the screen, title and close button.</summary>
public partial class UiWindow : Control
{
    private readonly Vector2 _preferred;
    private readonly PanelContainer _panel;
    public VBoxContainer Body { get; }
    public HBoxContainer Header { get; }
    public Label Title { get; }
    public Label Subtitle { get; }

    public UiWindow(string title, string subtitle, Vector2 preferred, Action close, string closeText = "CLOSE  [ESC]")
    {
        _preferred = preferred;
        AnchorRight = 1f;
        AnchorBottom = 1f;
        MouseFilter = MouseFilterEnum.Stop;
        UiTheme.Apply(this);
        AddChild(new ColorRect { AnchorRight = 1f, AnchorBottom = 1f, Color = new Color(0f, 0f, 0f, 0.55f), MouseFilter = MouseFilterEnum.Ignore });

        StyleBoxFlat frame = UiTheme.Box(UiTheme.Ink, UiTheme.Bronze, 2, 3, 18);
        frame.ShadowColor = new Color(0f, 0f, 0f, 0.7f);
        frame.ShadowSize = 18;
        _panel = UiKit.Framed(frame);
        AddChild(_panel);

        var root = UiKit.Column(10);
        _panel.AddChild(root);
        Header = UiKit.Row(10);
        root.AddChild(Header);
        var titles = UiKit.Column(0);
        titles.SizeFlagsHorizontal = SizeFlags.ExpandFill;
        Header.AddChild(titles);
        Title = UiKit.Label(title, 28, UiTheme.Gold, UiTheme.Heading);
        titles.AddChild(Title);
        Subtitle = UiKit.Label(subtitle, 15, UiTheme.Muted);
        Subtitle.Visible = subtitle.Length > 0;
        titles.AddChild(Subtitle);
        Button closeButton = UiKit.Button(closeText, close, 14, 36f);
        closeButton.SizeFlagsVertical = SizeFlags.ShrinkCenter;
        Header.AddChild(closeButton);
        root.AddChild(new HSeparator());

        Body = UiKit.Column(10);
        Body.SizeFlagsVertical = SizeFlags.ExpandFill;
        root.AddChild(Body);
    }

    public override void _Ready()
    {
        Resized += Layout;
        Layout();
    }

    private void Layout()
    {
        var size = new Vector2(Mathf.Min(_preferred.X, Size.X - 24f), Mathf.Min(_preferred.Y, Size.Y - 24f));
        _panel.Position = ((Size - size) * 0.5f).Round();
        _panel.Size = size;
    }
}
