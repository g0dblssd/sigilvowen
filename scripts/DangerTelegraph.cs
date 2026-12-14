using Godot;

namespace Sigilwoven;

/// <summary>Shared visual language for avoidable enemy attacks.</summary>
public static class DangerTelegraph
{
    private static ShaderMaterial? _material;
    private static PlaneMesh? _quad;

    public static void SpawnCircle(Node scene, Vector3 position, float radius, float duration, Color? tint = null)
    {
        Color color = tint ?? new Color(0.7f, 0.06f, 0.025f);
        var area = Area(new Vector2(radius * 2f, radius * 2f), color, false);
        scene.AddChild(area);
        area.GlobalPosition = position + new Vector3(0f, 0.09f, 0f);
        Run(area, duration);
    }

    public static void SpawnLine(Node scene, Vector3 from, Vector3 to, float width, float duration, Color? tint = null)
    {
        Vector3 flatFrom = new(from.X, 0.09f, from.Z);
        Vector3 flatTo = new(to.X, 0.09f, to.Z);
        Vector3 delta = flatTo - flatFrom;
        if (delta.LengthSquared() < 0.01f) return;
        Color color = tint ?? new Color(0.5f, 0.1f, 0.55f);
        var area = Area(new Vector2(width * 2f, delta.Length()), color, true);
        scene.AddChild(area);
        area.GlobalPosition = flatFrom.Lerp(flatTo, 0.5f);
        // The quad's +V end points back at the attacker so the fill travels towards the target.
        area.Rotation = new Vector3(0f, Mathf.Atan2(-delta.X, -delta.Z), 0f);
        Run(area, duration);
    }

    private static MeshInstance3D Area(Vector2 size, Color color, bool line)
    {
        if (_material == null)
        {
            _material = new ShaderMaterial { Shader = WorldMaterials.Shader("fx_telegraph") };
            _material.SetShaderParameter("noise_tex", WorldMaterials.Noise);
        }
        _quad ??= new PlaneMesh { Size = Vector2.One };
        var area = new MeshInstance3D
        {
            Mesh = _quad,
            MaterialOverride = _material,
            Scale = new Vector3(size.X, 1f, size.Y),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
        area.SetInstanceShaderParameter("tint", color);
        area.SetInstanceShaderParameter("size", size);
        area.SetInstanceShaderParameter("is_line", line ? 1f : 0f);
        area.SetInstanceShaderParameter("progress", 0f);
        return area;
    }

    private static void Run(MeshInstance3D area, float duration)
    {
        Tween tween = area.CreateTween();
        tween.TweenProperty(area, "instance_shader_parameters/progress", 1f, duration);
        tween.TweenCallback(Callable.From(area.QueueFree));
    }
}
