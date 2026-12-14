using System;
using Godot;

namespace Sigilwoven;

/// <summary>Liquid-filled resource globe with a gilt rim.</summary>
public partial class VitalGlobe : Control
{
    private const string ShaderCode = @"
shader_type canvas_item;
uniform float fill = 1.0;
uniform float trail = 1.0;
uniform vec4 bright : source_color;
uniform vec4 deep : source_color;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
    vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
    vec2 p = UV * 2.0 - 1.0;
    float r = length(p);
    float aa = 0.018;
    float inner = 0.83;
    float wave = (sin(p.x * 6.5 + TIME * 2.1) * 0.022 + sin(p.x * 12.0 - TIME * 3.0) * 0.011) * step(0.002, fill) * step(fill, 0.998);
    float level = inner - 2.0 * inner * fill + wave;
    float ghost = inner - 2.0 * inner * max(trail, fill) + wave;

    vec3 col = mix(vec3(0.075, 0.062, 0.060), vec3(0.012, 0.010, 0.012), r);
    if (p.y > ghost && p.y <= level) col = mix(col, vec3(0.95, 0.78, 0.55), 0.55);
    if (p.y > level) {
        float depth = clamp((p.y - level) / 1.35, 0.0, 1.0);
        vec3 liquid = mix(bright.rgb, deep.rgb, depth);
        vec2 q = p * vec2(2.4, 2.4) / (1.25 - 0.45 * r * r);
        float swirl = noise(q + vec2(TIME * 0.16, TIME * 0.34)) * noise(q * 2.1 - vec2(TIME * 0.22, -TIME * 0.18));
        liquid += bright.rgb * swirl * 0.55;
        liquid *= 0.72 + 0.56 * noise(q * 1.3 + vec2(-TIME * 0.05, TIME * 0.09));
        liquid += bright.rgb * 0.45 * (1.0 - smoothstep(0.0, 0.055, p.y - level));
        col = liquid;
    }
    col *= 1.0 - 0.62 * smoothstep(0.42, inner, r);
    float gloss = smoothstep(0.55, 0.0, length((p - vec2(-0.22, -0.44)) * vec2(1.0, 1.9)));
    col += vec3(1.0, 0.93, 0.85) * gloss * 0.11;
    col += bright.rgb * 0.18 * smoothstep(0.62, inner, r) * smoothstep(0.1, 0.8, p.y + p.x * 0.4);

    float angle = atan(p.y, p.x);
    float shine = 0.5 + 0.5 * cos(angle * 2.0 + 2.2);
    vec3 gold = mix(vec3(0.045, 0.040, 0.036), vec3(0.34, 0.28, 0.19), shine * shine);
    gold *= 0.7 + 0.6 * noise(p * 17.0) * noise(p * 41.0 + 3.0) + 0.15;
    gold = mix(gold, vec3(0.55, 0.43, 0.23), (1.0 - smoothstep(0.0, 0.014, abs(r - inner - 0.018))) * 0.8);
    float band = (r - inner) / (0.965 - inner);
    gold *= 0.55 + 0.75 * sin(clamp(band, 0.0, 1.0) * 3.14159);
    gold *= 1.0 - 0.45 * step(0.5, fract(angle * 8.0 / 3.14159)) * smoothstep(0.3, 0.45, band) * smoothstep(0.7, 0.55, band);
    col = mix(col, gold, smoothstep(inner - aa, inner + aa, r));
    col = mix(col, vec3(0.015, 0.01, 0.008), smoothstep(0.95, 0.975, r));

    float alpha = 1.0 - smoothstep(1.0 - aa, 1.0, r);
    COLOR = vec4(col, alpha);
}
";

    private static Shader? _shader;
    private readonly ShaderMaterial _material;
    private readonly string _caption;
    private float _fill = 1f;
    private float _trail = 1f;
    private float _value;
    private float _max = 1f;

    public VitalGlobe(string caption, Color bright, Color deep)
    {
        _caption = caption;
        _shader ??= new Shader { Code = ShaderCode };
        _material = new ShaderMaterial { Shader = _shader };
        _material.SetShaderParameter("bright", bright);
        _material.SetShaderParameter("deep", deep);
        MouseFilter = MouseFilterEnum.Ignore;
    }

    public override void _Ready()
    {
        var liquid = new ColorRect { AnchorRight = 1f, AnchorBottom = 1f, Material = _material, MouseFilter = MouseFilterEnum.Ignore };
        AddChild(liquid);
        var overlay = new Control { AnchorRight = 1f, AnchorBottom = 1f, MouseFilter = MouseFilterEnum.Ignore, Name = "Overlay" };
        overlay.Draw += () => DrawOverlay(overlay);
        AddChild(overlay);
    }

    public void SetValue(float value, float max, float delta)
    {
        _value = value;
        _max = Mathf.Max(1f, max);
        _fill = Mathf.Clamp(value / _max, 0f, 1f);
        // The pale band behind the liquid shows how much was just lost.
        _trail = _trail < _fill ? _fill : Mathf.MoveToward(_trail, _fill, delta * 0.45f);
        _material.SetShaderParameter("fill", _fill);
        _material.SetShaderParameter("trail", _trail);
        GetNodeOrNull<Control>("Overlay")?.QueueRedraw();
    }

    private void DrawOverlay(Control overlay)
    {
        Vector2 center = overlay.Size * 0.5f;
        float radius = overlay.Size.X * 0.5f;
        for (int i = 0; i < 4; i++)
        {
            Vector2 direction = Vector2.Up.Rotated(i * Mathf.Pi * 0.5f);
            UiOrnaments.Diamond(overlay, center + direction * radius * 0.92f, 7f, UiTheme.Gold);
            UiOrnaments.Diamond(overlay, center + direction * radius * 0.92f, 3f, new Color(0.15f, 0.08f, 0.04f));
        }
        UiOrnaments.Text(overlay, UiTheme.Bold, new Vector2(0f, center.Y + 5f), $"{Mathf.CeilToInt(_value)}", 30, Colors.White, overlay.Size.X, HorizontalAlignment.Center, 7);
        UiOrnaments.Text(overlay, UiTheme.Bold, new Vector2(0f, center.Y + 24f), $"/ {Mathf.CeilToInt(_max)}", 14, UiTheme.Muted, overlay.Size.X, HorizontalAlignment.Center);
        UiOrnaments.Text(overlay, UiTheme.Heading, new Vector2(0f, center.Y - 24f), _caption, 12, UiTheme.Text, overlay.Size.X, HorizontalAlignment.Center);
    }
}

/// <summary>A square hotbar socket: skill, flask or dodge, with a radial cooldown sweep.</summary>
public partial class ActionSlot : Control
{
    public enum SlotKind { Skill, Flask, Dodge }

    public SlotKind Kind { get; init; }
    public string Key { get; init; } = "";
    public Texture2D? Icon;
    public Color Accent = UiTheme.Steel;
    public float Cooldown;
    public float CooldownTotal = 1f;
    public string Locked = "";
    public bool NoResource;
    public bool Selected;
    public int Links;
    public float Fill = 1f;
    public string Count = "";

    private float _ready;
    private float _previousCooldown;
    private bool _hovered;

    public ActionSlot()
    {
        MouseEntered += () => _hovered = true;
        MouseExited += () => _hovered = false;
    }

    /// <summary>Call once per frame after updating the fields.</summary>
    public void Tick(float delta)
    {
        if (_previousCooldown > 0.2f && Cooldown <= 0f) _ready = 0.45f;
        // The longest remaining time seen since it was last ready is the sweep's full circle.
        if (Cooldown > _previousCooldown + 0.02f) CooldownTotal = Cooldown;
        _previousCooldown = Cooldown;
        _ready = Mathf.Max(0f, _ready - delta);
        QueueRedraw();
    }

    public override void _Draw()
    {
        var rect = new Rect2(Vector2.Zero, Size);
        DrawRect(rect, new Color(0.02f, 0.016f, 0.014f));
        Rect2 inner = rect.Grow(-3f);
        bool locked = Locked.Length > 0;
        if (Kind == SlotKind.Skill && Icon != null)
        {
            Color tint = locked ? new Color(0.24f, 0.23f, 0.23f) : NoResource ? new Color(0.35f, 0.42f, 0.8f) : new Color(1.15f, 1.1f, 1.02f);
            DrawTextureRect(Icon, inner, false, tint);
        }
        else if (Kind == SlotKind.Flask) DrawFlask(inner);
        else if (Kind == SlotKind.Dodge) DrawDodge(inner);

        float fraction = Cooldown > 0f && !locked ? Mathf.Clamp(Cooldown / Mathf.Max(0.01f, CooldownTotal), 0f, 1f) : 0f;
        if (fraction > 0f) DrawSweep(inner, fraction);
        if (_ready > 0f) DrawRect(inner, new Color(1f, 0.93f, 0.7f, _ready));
        if (_hovered) DrawRect(inner, new Color(1f, 0.9f, 0.65f, 0.12f));

        Color border = Selected ? UiTheme.Gold : locked ? UiTheme.Faint : new Color(Accent, 0.85f);
        DrawRect(rect.Grow(-1f), border, false, Selected ? 2.5f : 1.5f);
        DrawRect(rect.Grow(1f), new Color(0f, 0f, 0f, 0.9f), false, 2f);
        if (Selected) UiOrnaments.Diamond(this, new Vector2(Size.X * 0.5f, 0f), 6f, UiTheme.Gold);

        if (locked)
        {
            UiOrnaments.Text(this, UiTheme.Bold, new Vector2(0f, Size.Y * 0.5f + 6f), Locked, 14, UiTheme.Muted, Size.X, HorizontalAlignment.Center);
        }
        else if (fraction > 0f && Cooldown >= 0.05f)
        {
            string time = Cooldown >= 9.5f ? $"{Cooldown:0}" : $"{Cooldown:0.0}";
            UiOrnaments.Text(this, UiTheme.Bold, new Vector2(0f, Size.Y * 0.5f + 7f), time, 19, Colors.White, Size.X, HorizontalAlignment.Center, 6);
        }
        if (Count.Length > 0) UiOrnaments.Text(this, UiTheme.Bold, new Vector2(0f, Size.Y - 5f), Count, 16, Colors.White, Size.X - 5f, HorizontalAlignment.Right);
        for (int i = 0; i < Links; i++) UiOrnaments.Diamond(this, new Vector2(Size.X - 8f - i * 9f, Size.Y - 8f), 3.5f, UiTheme.Arcane);

        int keySize = Key.Length > 2 ? 9 : 13;
        float keyWidth = Mathf.Max(15f, UiTheme.Bold.GetStringSize(Key, HorizontalAlignment.Left, -1f, keySize).X + 7f);
        DrawRect(new Rect2(1f, 1f, keyWidth, 15f), new Color(0.02f, 0.016f, 0.014f, 0.92f));
        DrawString(UiTheme.Bold, new Vector2(1f, 13f), Key, HorizontalAlignment.Center, keyWidth, keySize, UiTheme.Gold);
    }

    private void DrawSweep(Rect2 rect, float fraction)
    {
        var shade = new Color(0.01f, 0.01f, 0.02f, 0.78f);
        if (fraction >= 0.995f) { DrawRect(rect, shade); return; }
        Vector2 center = rect.GetCenter();
        float half = rect.Size.X * 0.5f;
        float start = (1f - fraction) * Mathf.Tau;
        Vector2 Edge(float angle)
        {
            var direction = new Vector2(Mathf.Sin(angle), -Mathf.Cos(angle));
            return center + direction * (half / Mathf.Max(Mathf.Abs(direction.X), Mathf.Abs(direction.Y)));
        }
        var points = new System.Collections.Generic.List<Vector2> { center, Edge(start) };
        for (int corner = 0; corner < 4; corner++)
        {
            float angle = Mathf.Pi * 0.25f + corner * Mathf.Pi * 0.5f;
            if (angle > start + 0.01f) points.Add(Edge(angle));
        }
        points.Add(Edge(Mathf.Tau));
        DrawColoredPolygon(points.ToArray(), shade);
        DrawLine(center, Edge(start), new Color(1f, 0.85f, 0.55f, 0.75f), 1.5f);
    }

    private void DrawFlask(Rect2 rect)
    {
        Vector2 c = rect.GetCenter() + new Vector2(0f, 5f);
        const float radius = 15f;
        DrawCircle(c, radius + 2f, UiTheme.Bronze);
        DrawCircle(c, radius, new Color(0.09f, 0.04f, 0.04f));
        float top = c.Y + radius - radius * 2f * Fill;
        for (float y = top; y < c.Y + radius; y += 1f)
        {
            float w = Mathf.Sqrt(Mathf.Max(0f, radius * radius - (y - c.Y) * (y - c.Y)));
            DrawLine(new Vector2(c.X - w, y), new Vector2(c.X + w, y), new Color(0.55f, 0.07f, 0.06f).Darkened((y - top) / 60f), 1.4f);
        }
        DrawRect(new Rect2(c.X - 5f, c.Y - radius - 9f, 10f, 9f), UiTheme.Bronze);
        DrawRect(new Rect2(c.X - 7f, c.Y - radius - 13f, 14f, 5f), UiTheme.Gold);
        DrawCircle(c + new Vector2(-6f, -6f), 3f, new Color(1f, 1f, 1f, 0.35f));
    }

    private void DrawDodge(Rect2 rect)
    {
        Vector2 c = rect.GetCenter() + new Vector2(0f, 3f);
        for (int i = 0; i < 3; i++)
        {
            float x = c.X - 13f + i * 11f;
            var color = new Color(UiTheme.Arcane, 0.4f + 0.3f * i);
            DrawPolyline(new[] { new Vector2(x - 4f, c.Y - 11f), new Vector2(x + 6f, c.Y), new Vector2(x - 4f, c.Y + 11f) }, color, 3.5f, true);
        }
    }
}

/// <summary>Thin labelled bar with a trailing "recent damage" segment.</summary>
public partial class GaugeBar : Control
{
    public float Value = 1f;
    public Color Color = new(0.66f, 0.10f, 0.08f);
    public string Text = "";
    public int TextSize = 13;
    public bool Ornate;
    public float[] Marks = System.Array.Empty<float>();
    private float _trail = 1f;

    public GaugeBar() => MouseFilter = MouseFilterEnum.Ignore;

    public void Tick(float delta)
    {
        _trail = _trail < Value ? Value : Mathf.MoveToward(_trail, Value, delta * 0.35f);
        QueueRedraw();
    }

    public override void _Draw()
    {
        var rect = new Rect2(Vector2.Zero, Size);
        DrawRect(rect.Grow(2f), new Color(0f, 0f, 0f, 0.85f));
        DrawRect(rect, new Color(0.07f, 0.05f, 0.045f));
        DrawRect(new Rect2(0f, 0f, Size.X * Mathf.Clamp(_trail, 0f, 1f), Size.Y), new Color(0.95f, 0.75f, 0.45f, 0.8f));
        float width = Size.X * Mathf.Clamp(Value, 0f, 1f);
        DrawRect(new Rect2(0f, 0f, width, Size.Y), Color);
        DrawRect(new Rect2(0f, 0f, width, Size.Y * 0.4f), new Color(1f, 1f, 1f, 0.14f));
        DrawRect(rect.Grow(1f), UiTheme.Bronze, false, 1f);
        foreach (float mark in Marks)
        {
            DrawLine(new Vector2(Size.X * mark, 0f), new Vector2(Size.X * mark, Size.Y), new Color(UiTheme.Gold, 0.9f), 2f);
            UiOrnaments.Diamond(this, new Vector2(Size.X * mark, 0f), 4f, UiTheme.Gold);
        }
        if (Ornate)
        {
            float mid = Size.Y * 0.5f;
            UiOrnaments.Diamond(this, new Vector2(-4f, mid), 11f, UiTheme.Bronze);
            UiOrnaments.Diamond(this, new Vector2(Size.X + 4f, mid), 11f, UiTheme.Bronze);
            UiOrnaments.Diamond(this, new Vector2(-4f, mid), 5f, Color);
            UiOrnaments.Diamond(this, new Vector2(Size.X + 4f, mid), 5f, Color);
        }
        if (Text.Length > 0) UiOrnaments.Text(this, UiTheme.Bold, new Vector2(0f, Size.Y * 0.5f + TextSize * 0.36f), Text, TextSize, Colors.White, Size.X, HorizontalAlignment.Center, 4);
    }
}

public partial class MinimapControl : Control
{
    private readonly PlayerController _player;
    private const float RadarRange = 48f;

    public MinimapControl(PlayerController player)
    {
        _player = player;
        MouseFilter = MouseFilterEnum.Ignore;
    }

    public override void _Process(double delta) => QueueRedraw();

    public override void _Draw()
    {
        Vector2 center = Size * 0.5f;
        float radius = Mathf.Min(Size.X, Size.Y) * 0.5f - 9f;
        DrawCircle(center, radius + 7f, new Color(0f, 0f, 0f, 0.75f));
        DrawCircle(center, radius, new Color(0.04f, 0.037f, 0.034f, 0.82f));
        DrawArc(center, radius * 0.5f, 0f, Mathf.Tau, 48, new Color(UiTheme.Bronze, 0.18f), 1f, true);
        DrawLine(center + new Vector2(-radius, 0f), center + new Vector2(radius, 0f), new Color(UiTheme.Bronze, 0.14f));
        DrawLine(center + new Vector2(0f, -radius), center + new Vector2(0f, radius), new Color(UiTheme.Bronze, 0.14f));

        float scale = radius / RadarRange;
        foreach (Node node in GetTree().GetNodesInGroup("enemies"))
        {
            if (node is not Enemy enemy || !IsInstanceValid(enemy) || enemy.IsTrainingDummy || enemy.Health <= 0f) continue;
            Vector2 point = Project(enemy.GlobalPosition) * scale;
            if (point.Length() > radius - 5f) continue;
            if (enemy.Archetype == EnemyArchetype.Guardian) UiOrnaments.Diamond(this, center + point, 8f, new Color(1f, 0.3f, 0.85f));
            else if (enemy.IsElite) UiOrnaments.Diamond(this, center + point, 5f, new Color(1f, 0.75f, 0.2f));
            else DrawCircle(center + point, 2.8f, new Color(0.95f, 0.28f, 0.2f));
        }
        foreach (Node node in GetTree().GetNodesInGroup("loot"))
        {
            if (node is not LootDrop drop || !IsInstanceValid(drop) || drop.Item.Rarity < ItemRarity.Rare) continue;
            Vector2 point = Project(drop.GlobalPosition) * scale;
            if (point.Length() <= radius - 5f) DrawRect(new Rect2(center + point - new Vector2(2.5f, 2.5f), new Vector2(5f, 5f)), drop.Item.RarityColor);
        }
        // The totem at the world origin is pinned to the rim when far away.
        Vector2 totem = Project(Vector3.Zero) * scale;
        UiOrnaments.Diamond(this, center + totem.LimitLength(radius - 6f), 6f, UiTheme.Arcane);

        float facing = _player.Rotation.Y;
        Vector2 forward = new(Mathf.Sin(facing), Mathf.Cos(facing));
        Vector2 side = new(-forward.Y, forward.X);
        DrawColoredPolygon(new[] { center + forward * 10f, center - forward * 6f + side * 6f, center - forward * 3f, center - forward * 6f - side * 6f }, Colors.White);

        DrawArc(center, radius + 3f, 0f, Mathf.Tau, 72, UiTheme.Bronze, 3f, true);
        DrawArc(center, radius + 8f, 0f, Mathf.Tau, 72, new Color(UiTheme.Bronze, 0.45f), 1f, true);
        for (int i = 0; i < 4; i++) UiOrnaments.Diamond(this, center + Vector2.Up.Rotated(i * Mathf.Pi * 0.5f) * (radius + 3f), 7f, UiTheme.Gold);
        UiOrnaments.Text(this, UiTheme.Heading, center + new Vector2(-10f, -radius + 20f), "N", 13, UiTheme.Gold, 20f, HorizontalAlignment.Center);
    }

    private Vector2 Project(Vector3 world)
    {
        Vector3 relative = world - _player.GlobalPosition;
        return new Vector2(relative.X, relative.Z);
    }
}
