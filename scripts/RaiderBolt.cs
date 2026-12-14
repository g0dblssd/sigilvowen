using Godot;

namespace Sigilwoven;

/// <summary>Simple enemy projectile so ranged pressure accompanies the melee pack.</summary>
public partial class RaiderBolt : Node3D
{
    private PlayerController? _target;
    private float _damage;
    private float _life = 3f;
    private Vector3 _direction;
    private bool _resolved;
    private Vector3? _aimPoint;

    /// <param name="aimPoint">The spot the telegraph showed; moving off the line dodges the bolt.</param>
    public void Configure(PlayerController target, float damage, Vector3? aimPoint = null)
    {
        _aimPoint = aimPoint;
        _target = target;
        _damage = damage;
    }

    public override void _Ready()
    {
        var mat = new StandardMaterial3D { AlbedoColor = new Color(0.2f, 0.02f, 0.3f), EmissionEnabled = true, Emission = new Color(0.75f, 0.2f, 1f), EmissionEnergyMultiplier = 2.6f };
        AddChild(new MeshInstance3D { Mesh = new SphereMesh { Radius = 0.18f, Height = 0.36f }, MaterialOverride = mat });
        AddChild(VfxKit.Particles(new ParticleProcessMaterial
        {
            EmissionShape = ParticleProcessMaterial.EmissionShapeEnum.Sphere,
            EmissionSphereRadius = 0.14f,
            Gravity = Vector3.Zero,
            ScaleCurve = VfxKit.Curve(1f, 0.7f, 0f),
            ColorRamp = VfxKit.Ramp(new Color(0.9f, 0.5f, 1f), new Color(0.55f, 0.08f, 0.9f, 0.7f), new Color(0.15f, 0f, 0.3f, 0f)),
        }, VfxKit.Quad(0.55f, VfxKit.Puff, additive: true), 22, 0.35f));
        var light = new OmniLight3D { LightColor = new Color(0.7f, 0.15f, 1f), LightEnergy = 1.6f, OmniRange = 3.5f };
        AddChild(light);
        if (_target != null)
        {
            _direction = ((_aimPoint ?? _target.GlobalPosition) + new Vector3(0f, 0.8f, 0f) - GlobalPosition).Normalized();
        }
    }

    public override void _Process(double delta)
    {
        float step = (float)delta;
        GlobalPosition += _direction * 10f * step;
        RotateY(8f * step);
        _life -= step;
        if (!_resolved && _target != null && IsInstanceValid(_target) && !_target.IsQueuedForDeletion() && GlobalPosition.DistanceTo(_target.GlobalPosition + new Vector3(0f, 0.8f, 0f)) < 0.7f)
        {
            _resolved = true;
            _target.TakeDamage(_damage, "SHADOW BOLT", DamageElement.Lightning, 18f);
            var scene = GetTree().CurrentScene;
            if (scene != null)
            {
                SkillVfx.SpawnLightningArcs(scene, GlobalPosition, 3);
            }
            QueueFree();
        }
        else if (_life <= 0f)
        {
            QueueFree();
        }
    }
}
