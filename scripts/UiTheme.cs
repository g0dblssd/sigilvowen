using Godot;

namespace Sigilwoven;

/// <summary>Restrained, high-contrast visual language shared by every game screen.</summary>
public static class UiTheme
{
    public static readonly Color Ink = new(0.035f, 0.030f, 0.027f, 0.97f);
    public static readonly Color Raised = new(0.075f, 0.064f, 0.052f, 0.98f);
    public static readonly Color Deep = new(0.018f, 0.015f, 0.014f, 0.96f);
    public static readonly Color Steel = new(0.34f, 0.29f, 0.22f);
    public static readonly Color Faint = new(0.20f, 0.17f, 0.13f);
    public static readonly Color Bronze = new(0.76f, 0.58f, 0.32f);
    public static readonly Color Gold = new(0.95f, 0.80f, 0.48f);
    public static readonly Color Text = new(0.94f, 0.91f, 0.84f);
    public static readonly Color Muted = new(0.72f, 0.68f, 0.60f);
    public static readonly Color Warning = new(0.92f, 0.42f, 0.30f);
    public static readonly Color Good = new(0.46f, 0.86f, 0.48f);
    public static readonly Color Bad = new(0.95f, 0.38f, 0.32f);
    public static readonly Color Arcane = new(0.55f, 0.80f, 1f);

    private static Theme? _theme;
    private static Font? _body;
    private static Font? _bold;
    private static Font? _heading;

    // The bundled fonts are variable fonts whose default instance is very thin,
    // so every weight used by the UI is requested explicitly.
    public static Font Body => _body ??= Weighted("res://assets/fonts/SourceSans3-Variable.ttf", 500);
    public static Font Bold => _bold ??= Weighted("res://assets/fonts/SourceSans3-Variable.ttf", 750);
    public static Font Heading => _heading ??= Weighted("res://assets/fonts/Cinzel-Variable.ttf", 700);

    private static Font Weighted(string path, int weight)
    {
        long tag = TextServerManager.GetPrimaryInterface().NameToTag("wght");
        return new FontVariation
        {
            BaseFont = GD.Load<Font>(path),
            VariationOpentype = new Godot.Collections.Dictionary { { tag, weight } },
        };
    }

    public static void Apply(Control root) => root.Theme = Get();

    public static Theme Get()
    {
        if (_theme != null) return _theme;

        var t = new Theme { DefaultFont = Body, DefaultFontSize = 16 };

        t.SetColor("font_color", "Label", Text);
        t.SetColor("font_shadow_color", "Label", new Color(0f, 0f, 0f, 0.8f));
        t.SetConstant("shadow_offset_x", "Label", 1);
        t.SetConstant("shadow_offset_y", "Label", 1);

        foreach (string type in new[] { "Button", "OptionButton" })
        {
            t.SetFont("font", type, Heading);
            t.SetColor("font_color", type, Text);
            t.SetColor("font_hover_color", type, Gold);
            t.SetColor("font_pressed_color", type, Gold);
            t.SetColor("font_hover_pressed_color", type, Gold);
            t.SetColor("font_focus_color", type, Text);
            t.SetColor("font_disabled_color", type, new Color(0.45f, 0.42f, 0.37f));
            t.SetStylebox("normal", type, Box(Raised, Steel, 1, 2, 10));
            t.SetStylebox("hover", type, Box(new Color(0.15f, 0.11f, 0.065f), Bronze, 1, 2, 10));
            t.SetStylebox("pressed", type, Box(new Color(0.19f, 0.13f, 0.06f), Gold, 1, 2, 10));
            t.SetStylebox("disabled", type, Box(new Color(0.04f, 0.036f, 0.032f, 0.9f), Faint, 1, 2, 10));
            t.SetStylebox("focus", type, new StyleBoxEmpty());
        }

        t.SetFont("font", "CheckBox", Bold);
        t.SetColor("font_color", "CheckBox", Text);
        t.SetColor("font_hover_color", "CheckBox", Gold);
        t.SetColor("font_pressed_color", "CheckBox", Gold);
        t.SetColor("font_hover_pressed_color", "CheckBox", Gold);
        t.SetColor("font_disabled_color", "CheckBox", new Color(0.45f, 0.42f, 0.37f));
        t.SetStylebox("focus", "CheckBox", new StyleBoxEmpty());

        t.SetStylebox("panel", "PopupMenu", Box(Ink, Bronze, 1, 2, 8));
        t.SetStylebox("hover", "PopupMenu", Box(new Color(0.18f, 0.12f, 0.06f), Bronze, 0, 2, 4));
        t.SetColor("font_color", "PopupMenu", Text);
        t.SetColor("font_hover_color", "PopupMenu", Gold);
        t.SetColor("font_disabled_color", "PopupMenu", new Color(0.45f, 0.42f, 0.37f));
        t.SetConstant("v_separation", "PopupMenu", 10);

        t.SetStylebox("panel", "Panel", Panel());
        t.SetStylebox("panel", "PanelContainer", Panel());
        t.SetStylebox("background", "ProgressBar", Box(Deep, Steel, 1, 1, 0));
        t.SetStylebox("fill", "ProgressBar", Box(new Color(0.58f, 0.10f, 0.07f), Bronze, 0, 1, 0));
        t.SetStylebox("separator", "HSeparator", new StyleBoxLine { Color = new Color(Bronze, 0.45f), Thickness = 1 });
        t.SetConstant("separation", "HSeparator", 10);

        foreach (string bar in new[] { "VScrollBar", "HScrollBar" })
        {
            t.SetStylebox("scroll", bar, Box(Deep, Faint, 0, 3, 3));
            t.SetStylebox("grabber", bar, Box(Steel, Steel, 0, 3, 3));
            t.SetStylebox("grabber_highlight", bar, Box(Bronze, Bronze, 0, 3, 3));
            t.SetStylebox("grabber_pressed", bar, Box(Gold, Gold, 0, 3, 3));
        }
        return _theme = t;
    }

    public static StyleBoxFlat Panel(int margin = 14, Color? border = null) =>
        Box(Ink, border ?? Steel, 1, 2, margin);

    public static StyleBoxFlat Inset(int margin = 9, Color? border = null) =>
        Box(Deep, border ?? Faint, 1, 2, margin);

    public static StyleBoxFlat Box(Color background, Color border, int width, int radius, int margin)
    {
        var box = new StyleBoxFlat
        {
            BgColor = background,
            BorderColor = border,
            ContentMarginLeft = margin,
            ContentMarginRight = margin,
            ContentMarginTop = margin,
            ContentMarginBottom = margin,
        };
        box.SetBorderWidthAll(width);
        box.SetCornerRadiusAll(radius);
        return box;
    }
}
