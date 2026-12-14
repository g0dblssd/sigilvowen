using Godot;

namespace Sigilwoven;

/// <summary>Procedural gilt ornaments shared by frames, dividers and the HUD.</summary>
public static class UiOrnaments
{
    public static void Diamond(CanvasItem canvas, Vector2 center, float radius, Color color)
    {
        canvas.DrawColoredPolygon(new[]
        {
            center + new Vector2(0f, -radius), center + new Vector2(radius, 0f),
            center + new Vector2(0f, radius), center + new Vector2(-radius, 0f),
        }, color);
    }

    private static Texture2D? _grain;

    /// <summary>Pitted stone and iron grain laid over a plate.</summary>
    public static void Grain(CanvasItem canvas, Rect2 rect, float alpha = 0.16f)
    {
        _grain ??= GD.Load<Texture2D>("res://assets/textures/world/rock.jpg");
        canvas.TextureRepeat = CanvasItem.TextureRepeatEnum.Enabled;
        canvas.DrawTextureRect(_grain, rect, true, new Color(1.5f, 1.35f, 1.2f, alpha));
    }

    /// <summary>Corner brackets, rivets and a crest drawn just inside a rectangle.</summary>
    public static void Frame(CanvasItem canvas, Rect2 rect, Color color, float arm = 34f, bool crest = true)
    {
        Vector2[] corners = { rect.Position, new(rect.End.X, rect.Position.Y), rect.End, new(rect.Position.X, rect.End.Y) };
        Vector2[] inward = { new(1f, 1f), new(-1f, 1f), new(-1f, -1f), new(1f, -1f) };
        for (int i = 0; i < 4; i++)
        {
            Vector2 c = corners[i];
            Vector2 d = inward[i];
            canvas.DrawPolyline(new[] { c + new Vector2(d.X * arm, d.Y * 5f), c + new Vector2(d.X * 5f, d.Y * 5f), c + new Vector2(d.X * 5f, d.Y * arm) }, color, 1.5f);
            Diamond(canvas, c + d * 5f, 5f, color);
            Diamond(canvas, c + d * 11f, 2.5f, new Color(color, 0.7f));
        }
        if (!crest) return;
        var top = new Vector2(rect.GetCenter().X, rect.Position.Y + 1f);
        Diamond(canvas, top, 9f, color);
        Diamond(canvas, top, 4f, UiTheme.Ink);
        canvas.DrawLine(top + new Vector2(-60f, 0f), top + new Vector2(-14f, 0f), color, 2f);
        canvas.DrawLine(top + new Vector2(14f, 0f), top + new Vector2(60f, 0f), color, 2f);
    }

    public static void Decorate(Control panel, float arm = 34f, bool crest = true, Color? color = null)
    {
        panel.Draw += () => Grain(panel, new Rect2(Vector2.Zero, panel.Size).Grow(-1f));
        panel.Draw += () => Frame(panel, new Rect2(Vector2.Zero, panel.Size), color ?? UiTheme.Bronze, arm, crest);
        panel.Resized += panel.QueueRedraw;
    }

    public static void Text(CanvasItem canvas, Font font, Vector2 baseline, string text, int size, Color color, float width = -1f, HorizontalAlignment align = HorizontalAlignment.Left, int outline = 5)
    {
        canvas.DrawStringOutline(font, baseline, text, align, width, size, outline, new Color(0f, 0f, 0f, 0.9f * color.A));
        canvas.DrawString(font, baseline, text, align, width, size, color);
    }
}

/// <summary>A tapering gilt rule with a diamond at its centre.</summary>
public partial class UiDivider : Control
{
    private readonly Color _color;

    public UiDivider(float height = 14f, Color? color = null)
    {
        _color = color ?? UiTheme.Bronze;
        CustomMinimumSize = new Vector2(0f, height);
        SizeFlagsHorizontal = SizeFlags.ExpandFill;
        MouseFilter = MouseFilterEnum.Ignore;
    }

    public override void _Draw()
    {
        Vector2 center = Size * 0.5f;
        var clear = new Color(_color, 0f);
        DrawPolylineColors(new[] { new Vector2(0f, center.Y), center - new Vector2(12f, 0f) }, new[] { clear, _color }, 1.5f);
        DrawPolylineColors(new[] { center + new Vector2(12f, 0f), new Vector2(Size.X, center.Y) }, new[] { _color, clear }, 1.5f);
        UiOrnaments.Diamond(this, center, 5f, _color);
        UiOrnaments.Diamond(this, center - new Vector2(10f, 0f), 2f, _color);
        UiOrnaments.Diamond(this, center + new Vector2(10f, 0f), 2f, _color);
    }
}

/// <summary>Slow rising embers used behind the title and class screens.</summary>
public partial class UiEmbers : Control
{
    private const int Count = 70;
    private readonly Vector3[] _embers = new Vector3[Count];
    private float _time;

    public UiEmbers()
    {
        AnchorRight = 1f;
        AnchorBottom = 1f;
        MouseFilter = MouseFilterEnum.Ignore;
        var random = new RandomNumberGenerator { Seed = 7 };
        for (int i = 0; i < Count; i++) _embers[i] = new Vector3(random.Randf(), random.Randf(), random.RandfRange(0.3f, 1f));
    }

    public override void _Process(double delta)
    {
        _time += (float)delta;
        QueueRedraw();
    }

    public override void _Draw()
    {
        foreach (Vector3 ember in _embers)
        {
            float rise = Mathf.PosMod(ember.Y - _time * 0.018f * (0.4f + ember.Z), 1f);
            float sway = Mathf.Sin(_time * ember.Z + ember.X * 40f) * 0.012f;
            var at = new Vector2((ember.X + sway) * Size.X, rise * Size.Y);
            float alpha = Mathf.Sin(rise * Mathf.Pi) * (0.35f + 0.4f * ember.Z);
            DrawCircle(at, 3.5f * ember.Z, new Color(1f, 0.42f, 0.12f, alpha * 0.18f));
            DrawCircle(at, 1.3f * ember.Z, new Color(1f, 0.68f, 0.32f, alpha));
        }
    }
}
