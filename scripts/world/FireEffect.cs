using Godot;

namespace Sigilwoven;

/// <summary>Flame and ember particles with a flickering, distance-culled light.</summary>
public partial class FireEffect : Node3D
{
    private static int _shadowsUsed;
    private OmniLight3D? _light;
    private float _energy;
    private float _phase;
    private float _time;

    public static void ResetShadowBudget() => _shadowsUsed = 0;

    public static FireEffect Create(Node3D parent, Vector3 position, float size = 1f, Color? tint = null,
        float energy = 2.6f, float range = 10f, bool shadow = false, bool flames = true)
    {
        Color colour = tint ?? new Color(1f, 0.5f, 0.16f);
        var fire = new FireEffect { Position = position };
        parent.AddChild(fire);
        fire._energy = energy;
        fire._phase = GD.Randf() * 40f;
        if (flames)
        {
            fire.AddChild(Flames(size, colour));
            fire.AddChild(Embers(size, colour));
        }
        if (shadow) shadow = _shadowsUsed++ < WorldSettings.LocalShadowBudget;
        fire._light = new OmniLight3D
        {
            Position = new Vector3(0f, 0.55f * size + 0.2f, 0f),
            LightColor = colour,
            LightEnergy = energy,
            OmniRange = range,
            OmniAttenuation = 1.3f,
            ShadowEnabled = shadow,
            OmniShadowMode = OmniLight3D.ShadowMode.DualParaboloid,
            DistanceFadeEnabled = true,
            DistanceFadeBegin = 42f,
            DistanceFadeLength = 8f,
            DistanceFadeShadow = 30f,
        };
        fire.AddChild(fire._light);
        return fire;
    }

    public override void _Process(double delta)
    {
        if (_light == null) return;
        _time += (float)delta;
        float t = _time + _phase;
        float flicker = 1f + Mathf.Sin(t * 9.1f) * 0.08f + Mathf.Sin(t * 17.3f) * 0.05f + Mathf.Sin(t * 3.7f) * 0.07f;
        _light.LightEnergy = _energy * flicker;
    }

    private static GpuParticles3D Flames(float size, Color colour)
    {
        var process = new ParticleProcessMaterial
        {
            EmissionShape = ParticleProcessMaterial.EmissionShapeEnum.Sphere,
            EmissionSphereRadius = 0.2f * size,
            Direction = Vector3.Up,
            Spread = 12f,
            InitialVelocityMin = 0.5f * size,
            InitialVelocityMax = 1.2f * size,
            Gravity = new Vector3(0f, 1.2f * size, 0f),
            ScaleMin = 0.7f,
            ScaleMax = 1.25f,
            ScaleCurve = VfxKit.Curve(0.55f, 1f, 0.15f),
            ColorRamp = VfxKit.Ramp(
                new Color(1f, 0.92f, 0.6f, 0f), new Color(colour.R, colour.G + 0.18f, colour.B, 0.85f),
                new Color(colour.R * 0.9f, colour.G * 0.4f, colour.B * 0.3f, 0.5f), new Color(0.2f, 0.02f, 0.02f, 0f)),
        };
        return VfxKit.Particles(process, VfxKit.Quad(0.55f * size, VfxKit.Puff, additive: true), Mathf.RoundToInt(22 * WorldSettings.ParticleScale), 0.65f);
    }

    private static GpuParticles3D Embers(float size, Color colour)
    {
        var process = new ParticleProcessMaterial
        {
            EmissionShape = ParticleProcessMaterial.EmissionShapeEnum.Sphere,
            EmissionSphereRadius = 0.28f * size,
            Direction = Vector3.Up,
            Spread = 28f,
            InitialVelocityMin = 0.8f,
            InitialVelocityMax = 2.1f,
            Gravity = new Vector3(0.15f, 0.3f, 0f),
            TurbulenceEnabled = false,
            ScaleMin = 0.5f,
            ScaleMax = 1.3f,
            ColorRamp = VfxKit.Ramp(new Color(1f, 0.85f, 0.4f), colour, new Color(colour.R, colour.G * 0.3f, 0f, 0f)),
        };
        return VfxKit.Particles(process, VfxKit.Quad(0.06f, VfxKit.Dot, additive: true, energy: 3f), Mathf.RoundToInt(9 * WorldSettings.ParticleScale), 1.6f);
    }
}
