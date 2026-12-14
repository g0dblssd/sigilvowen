using Godot;

namespace Sigilwoven;

public partial class BurningGround : Area3D
{
    public float Dps = 12f;
    public float Duration = 1.5f;
    public float Radius = 3f;
    public ResolvedCast? Resolved;

    private float _tick;

    public void Configure(float dps, float duration, float radius, ResolvedCast? resolved)
    {
        Dps = dps;
        Duration = duration;
        Radius = radius;
        // Ticks carry no stagger, stun or crit: replaying the hit four times a second stun-locked everything.
        Resolved = resolved == null ? null : new ResolvedCast
        {
            Element = DamageElement.Fire,
            AttackForm = resolved.AttackForm,
            ElementalPenetration = resolved.ElementalPenetration,
        };
    }

    public override void _Ready()
    {
        Monitoring = true;
        Monitorable = false;
        CollisionLayer = 0;
        CollisionMask = PhysicsLayers.Enemy;

        var col = new CollisionShape3D
        {
            Shape = new CylinderShape3D { Height = 1f, Radius = Radius }
        };
        col.Position = new Vector3(0, 0.5f, 0);
        AddChild(col);

        BuildVisual();
    }

    private void BuildVisual()
    {
        var embers = new ShaderMaterial { Shader = WorldMaterials.Shader("fx_scorch") };
        embers.SetShaderParameter("noise_tex", WorldMaterials.Noise);
        var ground = new MeshInstance3D { Mesh = new PlaneMesh { Size = Vector2.One * Radius * 2.1f }, MaterialOverride = embers, Position = new Vector3(0f, 0.06f, 0f) };
        ground.SetInstanceShaderParameter("tint", new Color(0.09f, 0.02f, 0.005f, 0.9f));
        ground.SetInstanceShaderParameter("glow", 2.2f);
        AddChild(ground);
        AddChild(WorldMaterials.SigilDisc(Radius, WorldMaterials.Sigil(new Color(1f, 0.35f, 0.06f, 0.6f), 1.5f, 0.06f, 30f, 0.8f), 0.08f));

        var flames = new ParticleProcessMaterial
        {
            EmissionShape = ParticleProcessMaterial.EmissionShapeEnum.Ring,
            EmissionRingAxis = Vector3.Up,
            EmissionRingRadius = Radius * 0.9f,
            EmissionRingInnerRadius = 0f,
            EmissionRingHeight = 0.05f,
            Direction = Vector3.Up,
            Spread = 10f,
            InitialVelocityMin = 0.4f,
            InitialVelocityMax = 1.3f,
            Gravity = new Vector3(0f, 1.6f, 0f),
            ScaleMin = 0.6f,
            ScaleMax = 1.4f,
            ScaleCurve = VfxKit.Curve(0.4f, 1f, 0.1f),
            ColorRamp = VfxKit.Ramp(new Color(1f, 0.8f, 0.4f, 0f), new Color(1f, 0.45f, 0.08f, 0.9f), new Color(0.6f, 0.08f, 0.02f, 0f)),
        };
        GpuParticles3D particles = VfxKit.Particles(flames, VfxKit.Quad(0.6f, VfxKit.Puff, additive: true), Mathf.RoundToInt(Radius * Radius * 6f * WorldSettings.ParticleScale), 0.6f);
        particles.Preprocess = 0.2f;
        AddChild(particles);
        AddChild(new OmniLight3D { LightColor = new Color(1f, 0.4f, 0.08f), LightEnergy = 2.4f, OmniRange = Radius * 2f, Position = Vector3.Up });
    }

    public override void _Process(double delta)
    {
        Duration -= (float)delta;
        if (Duration <= 0f)
        {
            QueueFree();
            return;
        }
        _tick -= (float)delta;
        if (_tick <= 0f)
        {
            _tick = 0.25f;
            foreach (var body in GetOverlappingBodies())
            {
                if (body is Enemy e && IsInstanceValid(e) && !e.IsQueuedForDeletion())
                {
                    e.TakeDamage(Dps * 0.25f, DamageElement.Fire, Resolved);
                }
                else if (body is WardenPylon pylon && IsInstanceValid(pylon) && !pylon.IsQueuedForDeletion())
                {
                    pylon.TakeDamage(Dps * 0.25f, DamageElement.Fire, Resolved);
                }
            }
        }
    }
}
