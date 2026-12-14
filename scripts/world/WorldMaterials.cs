using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Shared shader materials for scenery; prop meshes pick one by material slot name.</summary>
public static class WorldMaterials
{
    private const string Shaders = "res://assets/shaders/world/";
    private static readonly Dictionary<string, ShaderMaterial> Cache = new();
    private static bool _globals;

    /// <summary>Global shader parameters must exist before any shader that reads them is compiled.</summary>
    public static void EnsureGlobals()
    {
        if (_globals) return;
        _globals = true;
        RenderingServer.GlobalShaderParameterAdd("player_pos", RenderingServer.GlobalShaderParameterType.Vec3, Vector3.Zero);
    }

    public static Shader Shader(string name)
    {
        EnsureGlobals();
        return GD.Load<Shader>($"{Shaders}{name}.gdshader");
    }

    public static Texture2D Noise => GD.Load<Texture2D>("res://assets/textures/world/noise.png");
    public static Texture2D Ground(string name) => GD.Load<Texture2D>($"res://assets/textures/world/{name}.jpg");
    public static Texture2D GroundNormal(string name) => GD.Load<Texture2D>($"res://assets/textures/world/{name}-normal.jpg");
    public static Texture2D GroundHrm(string name) => GD.Load<Texture2D>($"res://assets/textures/world/{name}-hrm.jpg");

    public static ShaderMaterial Slot(string slot)
    {
        if (Cache.TryGetValue(slot, out ShaderMaterial? cached)) return cached;
        ShaderMaterial material = slot switch
        {
            "rock" => Surface("cliff", new Color(0.6f, 0.57f, 0.53f), 0.3f, 1f, 0f, 0.5f, 1.3f),
            "stone" => Surface("wall", new Color(1.05f, 1f, 0.94f), 0.48f, 1f, 0f, 0.4f, 1.2f),
            "slab" => Surface("rock", new Color(1.25f, 1.18f, 1.08f), 0.55f, 0.95f, 0f, 0.35f, 1.1f),
            "bark" => Surface("bark", new Color(0.42f, 0.34f, 0.27f), 0.8f, 1f, 0f, 0.15f, 1.4f, 2.5f),
            "wood" => Surface("wood", new Color(1f, 0.86f, 0.72f), 0.75f, 0.95f, 0f, 0f, 1.2f),
            "iron" => Surface("iron", new Color(1.1f, 1f, 0.92f), 0.7f, 0.75f, 0.7f, 0f, 1f),
            "rust" => Surface("rust", new Color(0.75f, 0.62f, 0.55f), 0.8f, 0.85f, 0.45f, 0f, 1f),
            "gold" => Surface("iron", new Color(3.4f, 2.4f, 1.1f), 0.8f, 0.6f, 0.85f, 0f, 0.8f),
            "bone" => Surface("rock", new Color(2.3f, 2f, 1.55f), 1.4f, 0.75f, 0f, 0f, 0.5f),
            "dark" => Surface("rock", new Color(0.18f, 0.15f, 0.14f), 0.5f, 1f, 0f, 0f, 0.5f),
            "cloth" => Foliage(0.012f, 0f, 0.55f, true),
            "foliage" => Foliage(0.13f, 1.3f, 0.34f),
            _ => new ShaderMaterial { Shader = Shader("glow") },
        };
        Cache[slot] = material;
        return material;
    }

    private static ShaderMaterial Surface(string texture, Color tint, float scale, float roughness, float metallic, float moss, float relief, float stretch = 1f)
    {
        var material = new ShaderMaterial { Shader = Shader("prop") };
        material.SetShaderParameter("albedo_tex", Ground(texture));
        material.SetShaderParameter("normal_tex", GroundNormal(texture));
        material.SetShaderParameter("hrm_tex", GroundHrm(texture));
        material.SetShaderParameter("noise_tex", Noise);
        material.SetShaderParameter("tint", tint);
        material.SetShaderParameter("uv_scale", scale);
        material.SetShaderParameter("roughness_value", roughness);
        material.SetShaderParameter("metallic_value", metallic);
        material.SetShaderParameter("moss_amount", moss);
        material.SetShaderParameter("normal_strength", relief);
        material.SetShaderParameter("grain_stretch", stretch);
        return material;
    }

    private static ShaderMaterial Foliage(float sway, float push, float brightness, bool woven = false)
    {
        var material = new ShaderMaterial { Shader = Shader("foliage") };
        material.SetShaderParameter("sway", sway);
        material.SetShaderParameter("push_radius", push);
        material.SetShaderParameter("brightness", brightness);
        material.SetShaderParameter("weave_amount", woven ? 1f : 0f);
        material.SetShaderParameter("weave_tex", Ground("cloth"));
        material.SetShaderParameter("noise_tex", Noise);
        return material;
    }

    public static ShaderMaterial Sigil(Color color, float energy = 1.6f, float fill = 0.12f, float runes = 24f, float spin = 0.15f)
    {
        var material = new ShaderMaterial { Shader = Shader("sigil") };
        material.SetShaderParameter("noise_tex", Noise);
        material.SetShaderParameter("color", color);
        material.SetShaderParameter("energy", energy);
        material.SetShaderParameter("fill", fill);
        material.SetShaderParameter("runes", runes);
        material.SetShaderParameter("spin", spin);
        return material;
    }

    /// <summary>A flat rune circle of the given radius, ready to be placed on the ground.</summary>
    public static MeshInstance3D SigilDisc(float radius, ShaderMaterial material, float height = 0.04f)
    {
        return new MeshInstance3D
        {
            Mesh = new PlaneMesh { Size = Vector2.One * radius * 2f },
            MaterialOverride = material,
            Position = new Vector3(0f, height, 0f),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        };
    }
}
