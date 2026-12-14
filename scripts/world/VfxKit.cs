using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Cached textures, materials and small builders shared by scenery and spell effects.</summary>
public static class VfxKit
{
    private static readonly Dictionary<(float, Texture2D, bool, float), QuadMesh> Quads = new();
    private static Texture2D? _dot, _puff, _spark, _streak;

    public static Texture2D Dot => _dot ??= Radial(64, d => Mathf.Pow(Mathf.Clamp(1f - d, 0f, 1f), 1.6f));
    public static Texture2D Spark => _spark ??= Sample(64, (x, y) =>
    {
        float core = Mathf.Max(0f, 1f - new Vector2(x, y).Length() * 2.2f);
        float cross = Mathf.Max(0f, 1f - Mathf.Abs(x) * 14f) * Mathf.Max(0f, 1f - Mathf.Abs(y))
                    + Mathf.Max(0f, 1f - Mathf.Abs(y) * 14f) * Mathf.Max(0f, 1f - Mathf.Abs(x));
        return Mathf.Clamp(core + cross * 0.8f, 0f, 1f);
    });
    public static Texture2D Streak => _streak ??= Sample(64, (x, y) => Mathf.Max(0f, 1f - Mathf.Abs(x) * 5f) * Mathf.Max(0f, 1f - Mathf.Abs(y)));

    /// <summary>A lumpy soft blob: flames, smoke and poison.</summary>
    public static Texture2D Puff => _puff ??= BuildPuff();

    private static Texture2D BuildPuff()
    {
        var noise = new FastNoiseLite { Seed = 7, Frequency = 3.2f, FractalOctaves = 3 };
        return Sample(64, (x, y) =>
        {
            float d = new Vector2(x, y).Length() + noise.GetNoise2D(x, y) * 0.38f;
            return Mathf.Clamp((1f - d) * 1.5f, 0f, 1f) * Mathf.Clamp((1f - new Vector2(x, y).Length()) * 3f, 0f, 1f);
        });
    }

    private static Texture2D Radial(int size, System.Func<float, float> alpha) => Sample(size, (x, y) => alpha(new Vector2(x, y).Length()));

    private static Texture2D Sample(int size, System.Func<float, float, float> alpha)
    {
        var image = Image.CreateEmpty(size, size, false, Image.Format.Rgba8);
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
            image.SetPixel(x, y, new Color(1f, 1f, 1f, alpha((x + 0.5f) / size * 2f - 1f, (y + 0.5f) / size * 2f - 1f)));
        image.GenerateMipmaps();
        return ImageTexture.CreateFromImage(image);
    }

    /// <summary>Billboarded particle quad that takes its colour from the particle system.</summary>
    public static QuadMesh Quad(float size, Texture2D texture, bool additive, float energy = 1.4f)
    {
        var key = (size, texture, additive, energy);
        if (Quads.TryGetValue(key, out QuadMesh? mesh)) return mesh;
        var material = new StandardMaterial3D
        {
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
            Transparency = BaseMaterial3D.TransparencyEnum.Alpha,
            BlendMode = additive ? BaseMaterial3D.BlendModeEnum.Add : BaseMaterial3D.BlendModeEnum.Mix,
            AlbedoTexture = texture,
            AlbedoColor = new Color(energy, energy, energy),
            VertexColorUseAsAlbedo = true,
            BillboardMode = BaseMaterial3D.BillboardModeEnum.Particles,
            BillboardKeepScale = true,
            CullMode = BaseMaterial3D.CullModeEnum.Disabled,
            DisableReceiveShadows = true,
        };
        return Quads[key] = new QuadMesh { Size = Vector2.One * size, Material = material };
    }

    public static CurveTexture Curve(float start, float middle, float end)
    {
        var curve = new Curve();
        curve.AddPoint(new Vector2(0f, start));
        curve.AddPoint(new Vector2(0.35f, middle));
        curve.AddPoint(new Vector2(1f, end));
        return new CurveTexture { Curve = curve };
    }

    public static GradientTexture1D Ramp(params Color[] colours)
    {
        var offsets = new float[colours.Length];
        for (int i = 0; i < colours.Length; i++) offsets[i] = i / (float)(colours.Length - 1);
        return new GradientTexture1D { Gradient = new Gradient { Offsets = offsets, Colors = colours }, Width = 64 };
    }

    public static GpuParticles3D Particles(ParticleProcessMaterial process, Mesh quad, int amount, float lifetime)
    {
        return new GpuParticles3D
        {
            ProcessMaterial = process,
            DrawPass1 = quad,
            Amount = Mathf.Max(1, amount),
            Lifetime = lifetime,
            Preprocess = lifetime,
            LocalCoords = false,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
            VisibilityAabb = new Aabb(new Vector3(-8f, -4f, -8f), new Vector3(16f, 14f, 16f)),
        };
    }
}
