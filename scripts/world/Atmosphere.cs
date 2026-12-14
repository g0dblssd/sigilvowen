using Godot;

namespace Sigilwoven;

/// <summary>Sky light, moon, fog, glow, colour grade, weather motes and the screen vignette.</summary>
public partial class Atmosphere : Node3D
{
    private readonly Environment _env = new();
    private readonly DirectionalLight3D _moon = new();
    private Node3D? _weather;

    public override void _Ready()
    {
        _env.BackgroundMode = Environment.BGMode.Color;
        _env.BackgroundColor = new Color(0.012f, 0.018f, 0.034f);
        _env.AmbientLightSource = Environment.AmbientSource.Color;
        _env.ReflectedLightSource = Environment.ReflectionSource.Bg;
        _env.TonemapMode = Environment.ToneMapper.Filmic;
        _env.TonemapWhite = 4f;
        _env.GlowEnabled = true;
        _env.GlowIntensity = 0.75f;
        _env.GlowStrength = 1.05f;
        _env.GlowBloom = 0.02f;
        _env.GlowHdrThreshold = 1.05f;
        _env.GlowBlendMode = Environment.GlowBlendModeEnum.Additive;
        _env.SsaoEnabled = WorldSettings.Ssao;
        _env.SsaoRadius = 1.4f;
        _env.SsaoIntensity = 2.2f;
        _env.FogEnabled = true;
        _env.FogSkyAffect = 0f;
        _env.AdjustmentEnabled = true;
        _env.AdjustmentContrast = 1.07f;
        _env.AdjustmentSaturation = 1.08f;
        // Per-channel curve: blue-tinted shadows, warm highlights.
        _env.AdjustmentColorCorrection = new GradientTexture1D
        {
            Gradient = new Gradient
            {
                Offsets = new[] { 0f, 0.25f, 0.6f, 1f },
                Colors = new[] { new Color(0.004f, 0.008f, 0.022f), new Color(0.235f, 0.25f, 0.285f), new Color(0.625f, 0.605f, 0.58f), new Color(1f, 0.975f, 0.93f) },
            },
        };
        AddChild(new WorldEnvironment { Environment = _env });

        _moon.RotationDegrees = new Vector3(-48f, 38f, 0f);
        _moon.ShadowEnabled = WorldSettings.SunShadows;
        _moon.DirectionalShadowMode = WorldSettings.Quality == GraphicsQuality.High
            ? DirectionalLight3D.ShadowMode.Parallel4Splits
            : DirectionalLight3D.ShadowMode.Parallel2Splits;
        _moon.DirectionalShadowMaxDistance = 55f;
        _moon.ShadowBlur = 1.4f;
        AddChild(_moon);

        var overlay = new CanvasLayer { Layer = 0 };
        var rect = new ColorRect { MouseFilter = Control.MouseFilterEnum.Ignore, Material = new ShaderMaterial { Shader = WorldMaterials.Shader("vignette") } };
        rect.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        overlay.AddChild(rect);
        AddChild(overlay);

        BuildWeather();
        ApplySurface();
    }

    private void BuildWeather()
    {
        _weather = new Node3D();
        AddChild(_weather);
        var ash = SurfaceWorld.Motes(new Vector3(0f, 3.5f, -2f), new Vector3(20f, 3.5f, 16f), new Color(0.62f, 0.7f, 0.85f), 220, 7f, 0.25f);
        ash.DrawPass1 = VfxKit.Quad(0.07f, VfxKit.Dot, additive: true, energy: 0.9f);
        if (ash.ProcessMaterial is ParticleProcessMaterial process)
        {
            process.Direction = new Vector3(1f, -0.4f, 0.2f);
            process.Gravity = new Vector3(0.08f, -0.06f, 0f);
        }
        _weather.AddChild(ash);
    }

    public void Follow(Vector3 position)
    {
        if (_weather != null) _weather.GlobalPosition = new Vector3(position.X, 0f, position.Z);
    }

    public void ApplySurface()
    {
        _env.AmbientLightColor = new Color(0.4f, 0.45f, 0.6f);
        _env.AmbientLightEnergy = 1.1f;
        _env.FogLightColor = new Color(0.07f, 0.11f, 0.2f);
        _env.FogDensity = 0.0042f;
        _env.FogHeight = -0.5f;
        _env.FogHeightDensity = 0.22f;
        _moon.LightColor = new Color(0.66f, 0.75f, 1f);
        _moon.LightEnergy = 1.85f;
        _env.TonemapExposure = 1.12f;
    }

    public void ApplyVault(int floor)
    {
        Color accent = VaultWorld.Accent(floor);
        _env.AmbientLightColor = new Color(0.45f, 0.45f, 0.55f).Lerp(accent, 0.25f);
        _env.AmbientLightEnergy = 1.25f;
        _env.FogLightColor = accent * 0.14f;
        _env.FogDensity = 0.006f;
        _env.FogHeight = -1f;
        _env.FogHeightDensity = 0.18f;
        _moon.LightColor = new Color(0.7f, 0.72f, 0.9f).Lerp(accent, 0.2f);
        _moon.LightEnergy = 1.35f;
        _env.TonemapExposure = 1.15f;
    }
}
