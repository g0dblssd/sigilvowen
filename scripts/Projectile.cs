using Godot;

namespace Sigilwoven;

public partial class Projectile : Area3D
{
    public float Damage = 20f;
    public ResolvedCast? Resolved;
    public Vector3 Direction = Vector3.Forward;
    public float Speed = 18f;
    public float Life = 2f;
    public int ChainLeft;
    public string SkillId = "fireball";
    private MeshInstance3D? _mesh;
    private float _age;
    private bool _hit;

    public void Configure(string skillId, float damage, Vector3 direction, ResolvedCast? resolved)
    {
        SkillId = skillId;
        Damage = damage;
        Direction = direction.Normalized();
        Resolved = resolved;
        ChainLeft = resolved != null ? resolved.ChainCount : 0;
    }

    public override void _Ready()
    {
        Monitoring = true;
        Monitorable = false;
        CollisionLayer = PhysicsLayers.PlayerProjectile;
        CollisionMask = PhysicsLayers.Enemy;

        DamageElement element = Resolved?.Element ?? DamageElement.Fire;
        Color color = SkillVfx.ElementColor(element);
        var mat = new StandardMaterial3D
        {
            AlbedoColor = color,
            EmissionEnabled = true,
            Emission = color.Lerp(Colors.White, 0.35f),
            EmissionEnergyMultiplier = 3.2f,
        };
        PrimitiveMesh projectileMesh = SkillId switch
        {
            "frostbolt" => new CylinderMesh { TopRadius = 0f, BottomRadius = 0.2f, Height = 0.85f, RadialSegments = 5, Rings = 0 },
            "stone_shot" => new SphereMesh { Radius = 0.3f, Height = 0.5f, RadialSegments = 6, Rings = 3 },
            "venom_fang" => new SphereMesh { Radius = 0.17f, Height = 0.55f },
            _ => new SphereMesh { Radius = 0.2f, Height = 0.4f },
        };
        _mesh = new MeshInstance3D { Mesh = projectileMesh, MaterialOverride = mat, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off };
        if (SkillId is "frostbolt" or "venom_fang")
        {
            // Point the long axis along the flight path.
            Vector3 axis = Vector3.Up.Cross(Direction);
            if (axis.LengthSquared() > 0.001f) _mesh.Basis = new Basis(axis.Normalized(), Vector3.Up.AngleTo(Direction));
        }
        AddChild(_mesh);
        AddChild(SkillVfx.Trail(element));
        var light = new OmniLight3D { LightColor = color, LightEnergy = 2f, OmniRange = 4.5f };
        AddChild(light);
        if (Resolved != null && Resolved.HasLightningInfusion) AddChild(SkillVfx.Trail(DamageElement.Lightning));

        var col = new CollisionShape3D { Shape = new SphereShape3D { Radius = 0.3f } };
        AddChild(col);

        BodyEntered += OnBodyEntered;
    }

    public override void _PhysicsProcess(double delta)
    {
        _age += (float)delta;
        if (_mesh != null) _mesh.Scale = Vector3.One * (0.95f + Mathf.Sin(_age * 18f) * 0.12f);
        GlobalPosition += Direction * Speed * (float)delta;
        Life -= (float)delta;
        if (Life <= 0f)
        {
            QueueFree();
            return;
        }
        if (GlobalPosition.Y < 0f || GlobalPosition.Y > 30f)
        {
            QueueFree();
        }
    }

    private void OnBodyEntered(Node3D body)
    {
        if (_hit || !IsInstanceValid(body) || body.IsQueuedForDeletion())
        {
            return;
        }
        _hit = true;
        var element = Resolved != null ? Resolved.Element : DamageElement.Fire;
        if (body is WardenPylon pylon)
        {
            pylon.TakeDamage(Damage, element, Resolved);
            Node? pylonScene = GetTree().CurrentScene;
            if (Resolved != null && pylonScene != null) SkillVfx.SpawnProjectileImpact(pylonScene, SkillId, GlobalPosition, Resolved);
            QueueFree();
            return;
        }
        if (body is not Enemy e)
        {
            _hit = false;
            return;
        }
        e.TakeDamage(Damage, element, Resolved);
        Node? scene = GetTree().CurrentScene;
        if (Resolved != null && scene != null)
        {
            SkillVfx.SpawnProjectileImpact(scene, SkillId, GlobalPosition, Resolved);
        }
        if (ChainLeft > 0)
        {
            // Chain: splash up to ChainLeft other enemies.
            foreach (var n in GetTree().GetNodesInGroup("enemies"))
            {
                if (n is Enemy other && other != e && IsInstanceValid(other) && other.IsAlive && !other.IsQueuedForDeletion())
                {
                    if (other.GlobalPosition.DistanceTo(GlobalPosition) < 5f)
                    {
                        other.TakeDamage(Damage * 0.7f, element, Resolved);
                        if (scene != null)
                        {
                            SkillVfx.SpawnBeam(scene, GlobalPosition, other.GlobalPosition + Vector3.Up, element, 0.1f);
                            if (Resolved != null) SkillVfx.SpawnLinkLayers(scene, other.GlobalPosition, Resolved);
                        }
                        ChainLeft--;
                        if (ChainLeft <= 0)
                        {
                            break;
                        }
                    }
                }
            }
        }
        QueueFree();
    }
}
