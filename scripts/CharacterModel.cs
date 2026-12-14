using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>
/// A generated GLB from assets/models/sigilwoven (see tools/blender): one baked
/// PBR atlas per model, named animation clips and overlay-based hit flashes.
/// Models face +Z, stand on y = 0 and are authored in metres.
/// </summary>
public partial class CharacterModel : Node3D
{
    private const string Root = "res://assets/models/sigilwoven/";
    private static readonly Dictionary<string, Material> Materials = new();
    private static Shader? _overlayShader;

    private readonly List<MeshInstance3D> _meshes = new();
    private AnimationPlayer? _player;
    private ShaderMaterial? _overlay;
    private Color _tint = new(0f, 0f, 0f, 0f);
    private float _flashLeft;

    public string Clip { get; private set; } = "";
    public bool IsPlaying => _player != null && _player.IsPlaying();

    public static CharacterModel? Load(string name)
    {
        PackedScene? scene = GD.Load<PackedScene>($"{Root}{name}.glb");
        if (scene?.Instantiate() is not Node3D body)
        {
            GD.PushError($"[Model] Missing model {name}");
            return null;
        }
        var model = new CharacterModel { Name = name };
        model.AddChild(body);
        model.Prepare(body);
        return model;
    }

    private void Prepare(Node node)
    {
        if (node is AnimationPlayer player)
        {
            _player = player;
            foreach (string loop in new[] { "Idle", "Walk", "Run" })
            {
                if (player.HasAnimation(loop)) player.GetAnimation(loop).LoopMode = Animation.LoopModeEnum.Linear;
            }
        }
        if (node is MeshInstance3D instance && instance.Mesh != null)
        {
            _meshes.Add(instance);
            for (int i = 0; i < instance.Mesh.GetSurfaceCount(); i++)
            {
                if (instance.Mesh.SurfaceGetMaterial(i) is BaseMaterial3D source)
                {
                    instance.SetSurfaceOverrideMaterial(i, source.ResourceName == "sw_atlas" ? AtlasMaterial(Name.ToString()) : SharedMaterial(source));
                }
            }
        }
        foreach (Node child in node.GetChildren()) Prepare(child);
    }

    /// <summary>The baked albedo, normal and occlusion/roughness/metallic maps of one model.</summary>
    private static Material AtlasMaterial(string model)
    {
        if (Materials.TryGetValue(model, out Material? cached)) return cached;
        Texture2D Map(string kind) => GD.Load<Texture2D>($"{Root}textures/{model}_{kind}.jpg");
        var material = new OrmMaterial3D
        {
            AlbedoTexture = Map("albedo"),
            NormalEnabled = true,
            NormalTexture = Map("normal"),
            OrmTexture = Map("orm"),
            AOEnabled = true,
            AOLightAffect = 0.3f,
            // Garments, hair and capes are single sheets.
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
            // A faint cool rim keeps dark armour readable against the night ground.
            RimEnabled = true,
            Rim = 0.22f,
            RimTint = 0.7f,
            TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmapsAnisotropic,
        };
        Materials[model] = material;
        return material;
    }

    private static Material SharedMaterial(BaseMaterial3D source)
    {
        string name = source.ResourceName;
        if (Materials.TryGetValue(name, out Material? cached)) return cached;
        var material = (BaseMaterial3D)source.Duplicate();
        // Eyes, runes and embers: the only self-lit surfaces left.
        if (name.StartsWith("sw_glow_")) material.EmissionEnergyMultiplier = 1.3f;
        Materials[name] = material;
        return material;
    }

    public bool Has(string clip) => _player != null && _player.HasAnimation(clip);

    /// <summary>Plays a clip; repeated calls with the same looping clip only update its speed.</summary>
    public void Play(string clip, float speed = 1f, bool restart = false, float blend = 0.14f)
    {
        if (_player == null || !_player.HasAnimation(clip)) return;
        _player.SpeedScale = speed;
        if (!restart && Clip == clip) return;
        if (restart && Clip == clip) _player.Stop();
        Clip = clip;
        _player.Play(clip, blend);
    }

    /// <summary>Persistent fresnel outline, used for elites and infused summons.</summary>
    public void SetTint(Color colour, float strength)
    {
        _tint = new Color(colour.R, colour.G, colour.B, strength);
        ApplyOverlay(_tint, 0f);
    }

    public void Flash(Color colour, float duration = 0.12f)
    {
        _flashLeft = duration;
        ApplyOverlay(new Color(colour.R, colour.G, colour.B, 0.55f), 0.12f);
    }

    private void ApplyOverlay(Color colour, float fill)
    {
        if (_overlay == null)
        {
            _overlayShader ??= new Shader
            {
                Code = "shader_type spatial;\n" +
                       "render_mode blend_add, unshaded, depth_draw_never;\n" +
                       "uniform vec4 tint : source_color;\n" +
                       "uniform float fill = 0.0;\n" +
                       "void fragment() {\n" +
                       "    float rim = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 2.2);\n" +
                       "    ALBEDO = tint.rgb;\n" +
                       "    ALPHA = clamp(fill + rim * tint.a, 0.0, 1.0);\n" +
                       "}\n",
            };
            _overlay = new ShaderMaterial { Shader = _overlayShader };
        }
        _overlay.SetShaderParameter("tint", colour);
        _overlay.SetShaderParameter("fill", fill);
        foreach (MeshInstance3D mesh in _meshes) mesh.MaterialOverlay = _overlay;
    }

    public override void _Process(double delta)
    {
        if (_flashLeft <= 0f) return;
        _flashLeft -= (float)delta;
        if (_flashLeft > 0f) return;
        if (_tint.A > 0f)
        {
            ApplyOverlay(_tint, 0f);
            return;
        }
        foreach (MeshInstance3D mesh in _meshes) mesh.MaterialOverlay = null;
    }

    /// <summary>Flat ritual ring with notches, for elite and status markers on the ground.</summary>
    public static MeshInstance3D GroundSigil(float radius, Color colour, int spokes = 6)
    {
        var tool = new SurfaceTool();
        tool.Begin(Mesh.PrimitiveType.Triangles);
        void Quad(float a0, float a1, float r0, float r1)
        {
            Vector3 P(float a, float r) => new(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r);
            foreach (Vector3 v in new[] { P(a0, r0), P(a0, r1), P(a1, r1), P(a0, r0), P(a1, r1), P(a1, r0) }) tool.AddVertex(v);
        }
        const int segments = 48;
        for (int i = 0; i < segments; i++)
        {
            float a = Mathf.Tau * i / segments;
            float b = Mathf.Tau * (i + 1) / segments;
            Quad(a, b, radius * 0.94f, radius);
            if (i % (segments / spokes) != 0) Quad(a, b, radius * 0.80f, radius * 0.825f);
        }
        for (int i = 0; i < spokes; i++)
        {
            float a = Mathf.Tau * i / spokes;
            Quad(a - 0.035f, a + 0.035f, radius * 0.72f, radius * 1.16f);
        }
        var material = new StandardMaterial3D
        {
            AlbedoColor = new Color(colour.R, colour.G, colour.B, 0.85f),
            Transparency = BaseMaterial3D.TransparencyEnum.Alpha,
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        };
        var ring = new MeshInstance3D { Mesh = tool.Commit(), CastShadow = GeometryInstance3D.ShadowCastingSetting.Off };
        ring.SetSurfaceOverrideMaterial(0, material);
        return ring;
    }
}
