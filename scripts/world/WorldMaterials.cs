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
    private static Texture2D Pbr(string name) => GD.Load<Texture2D>($"res://assets/textures/pbr/{name}.jpg");

    public static ShaderMaterial Slot(string slot)
    {
        if (Cache.TryGetValue(slot, out ShaderMaterial? cached)) return cached;
        ShaderMaterial material = slot switch
        {
            "rock" => Surface(Ground("rock"), GroundNormal("rock"), new Color(0.82f, 0.76f, 0.72f), 0.34f, 0.92f, 0f, 0.65f, 1.3f),
            "stone" => Surface(Pbr("crypt-wall-albedo"), Pbr("crypt-wall-normal"), new Color(0.62f, 0.66f, 0.72f), 0.42f, 0.9f, 0f, 0.5f, 1f),
            "bark" => Surface(Ground("rock"), GroundNormal("rock"), new Color(0.3f, 0.23f, 0.18f), 0.8f, 0.95f, 0f, 0.3f, 1.4f, 4.5f),
            "wood" => Surface(Ground("dirt"), GroundNormal("dirt"), new Color(1.15f, 0.95f, 0.75f), 0.5f, 0.85f, 0f, 0f, 1f, 6f),
            "iron" => Surface(Pbr("forged-iron-albedo"), Pbr("forged-iron-normal"), new Color(0.75f, 0.72f, 0.7f), 0.7f, 0.55f, 0.75f, 0f, 1f),
            "gold" => Surface(Pbr("forged-iron-albedo"), Pbr("forged-iron-normal"), new Color(2.6f, 1.75f, 0.6f), 0.8f, 0.38f, 0.9f, 0f, 0.6f),
            "bone" => Surface(Ground("rock"), GroundNormal("rock"), new Color(1.35f, 1.25f, 1.05f), 1.2f, 0.75f, 0f, 0f, 0.5f),
            "dark" => Surface(Ground("rock"), GroundNormal("rock"), new Color(0.25f, 0.22f, 0.28f), 0.5f, 1f, 0f, 0f, 0.5f),
            "cloth" => Foliage(0.012f, 0f, 0.48f),
            "foliage" => Foliage(0.13f, 1.3f, 0.5f),
            _ => new ShaderMaterial { Shader = Shader("glow") },
        };
        Cache[slot] = material;
        return material;
    }

    private static ShaderMaterial Surface(Texture2D albedo, Texture2D normal, Color tint, float scale, float roughness, float metallic, float moss, float relief, float stretch = 1f)
    {
        var material = new ShaderMaterial { Shader = Shader("prop") };
        material.SetShaderParameter("albedo_tex", albedo);
        material.SetShaderParameter("normal_tex", normal);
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

    private static ShaderMaterial Foliage(float sway, float push, float brightness)
    {
        var material = new ShaderMaterial { Shader = Shader("foliage") };
        material.SetShaderParameter("sway", sway);
        material.SetShaderParameter("push_radius", push);
        material.SetShaderParameter("brightness", brightness);
        return material;
    }

    public static ShaderMaterial Sigil(Color color, float energy = 1.6f, float fill = 0.12f, float runes = 24f, float spin = 0.15f)
    {
        var material = new ShaderMaterial { Shader = Shader("sigil") };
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
