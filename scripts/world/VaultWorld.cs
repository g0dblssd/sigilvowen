using Godot;

namespace Sigilwoven;

/// <summary>
/// The Echoing Vault: a round floor over a void, swapped in for the surface while a raid runs.
/// It shares the surface's coordinates so spawns and arena limits keep working.
/// </summary>
public partial class VaultWorld : Node3D
{
    public const float Radius = 60f;
    private ShaderMaterial? _floor, _void;
    private readonly System.Collections.Generic.List<OmniLight3D> _accentLights = new();
    private readonly System.Collections.Generic.List<MeshInstance3D> _accentDiscs = new();
    public NavigationRegion3D? Navigation { get; private set; }

    public static Color Accent(int floor) => floor switch
    {
        2 => new Color(0.16f, 0.95f, 0.55f),
        3 => new Color(1f, 0.24f, 0.07f),
        _ => new Color(0.5f, 0.22f, 1f),
    };

    public void Build()
    {
        var blockers = new Blockers();
        var rng = new RandomNumberGenerator { Seed = 8080 };

        var floorBody = new StaticBody3D { CollisionLayer = PhysicsLayers.World, CollisionMask = 0 };
        floorBody.AddChild(new CollisionShape3D { Shape = new BoxShape3D { Size = new Vector3(140f, 1f, 140f) }, Position = new Vector3(0f, -0.5f, 0f) });
        const int segments = 72;
        for (int i = 0; i < segments; i++)
        {
            float a = Mathf.Tau * (i + 0.5f) / segments;
            floorBody.AddChild(new CollisionShape3D
            {
                Shape = new BoxShape3D { Size = new Vector3(1f, 4f, Mathf.Tau * Radius / segments + 0.4f) },
                Position = new Vector3(Mathf.Cos(a) * (Radius + 0.5f), 2f, Mathf.Sin(a) * (Radius + 0.5f)),
                Rotation = new Vector3(0f, -a, 0f),
            });
        }
        AddChild(floorBody);

        _floor = new ShaderMaterial { Shader = WorldMaterials.Shader("vault_floor") };
        _floor.SetShaderParameter("flag_a", WorldMaterials.Ground("flagstone"));
        _floor.SetShaderParameter("flag_n", WorldMaterials.GroundNormal("flagstone"));
        _floor.SetShaderParameter("rock_a", WorldMaterials.Ground("rock"));
        _floor.SetShaderParameter("noise_tex", WorldMaterials.Noise);
        _floor.SetShaderParameter("ash_cracks", GD.Load<Texture2D>("res://assets/textures/world/ash-cracks.png"));
        AddChild(new MeshInstance3D
        {
            Mesh = new CylinderMesh { TopRadius = Radius + 2f, BottomRadius = Radius - 4f, Height = 6f, RadialSegments = 72, Rings = 1, CapBottom = false },
            MaterialOverride = _floor,
            Position = new Vector3(0f, -3f, 0f),
        });
        _void = SurfaceWorld.Abyss(new Color(0.006f, 0.003f, 0.012f), Accent(1) * 0.35f, 1f);
        AddChild(new MeshInstance3D { Mesh = new PlaneMesh { Size = new Vector2(400f, 400f) }, MaterialOverride = _void, Position = new Vector3(0f, -16f, 0f), CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });

        // Rim: colossal pillars outside the walls, shards of rock between them.
        const int rim = 26;
        for (int i = 0; i < rim; i++)
        {
            float a = Mathf.Tau * i / rim;
            var dir = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
            bool south = dir.Z > 0.45f;
            float yaw = -Mathf.RadToDeg(a) - 90f;
            PropLibrary.Place(this, south ? "chain_post" : "vault_pillar", dir * (Radius + 1.4f), yaw, south ? 1.3f : rng.RandfRange(0.85f, 1.15f));
            var mid = new Vector3(Mathf.Cos(a + Mathf.Pi / rim), 0f, Mathf.Sin(a + Mathf.Pi / rim)) * (Radius + 0.9f);
            PropLibrary.Place(this, "spike_cluster", mid, rng.RandfRange(0f, 360f), south ? 0.5f : rng.RandfRange(0.9f, 1.5f));
            var far = dir * (Radius + rng.RandfRange(12f, 30f));
            PropLibrary.Place(this, $"cliff_{i % 3}", far + Vector3.Down * rng.RandfRange(8f, 16f), rng.RandfRange(0f, 360f), rng.RandfRange(1f, 1.8f), false);
        }

        // Inner colonnade and braziers.
        for (int i = 0; i < 4; i++)
        {
            float a = Mathf.Tau * i / 4f + Mathf.Pi / 4f;
            AddBrazier(blockers, new Vector3(Mathf.Cos(a) * 10.5f, 0f, Mathf.Sin(a) * 10.5f), i == 0);
        }
        for (int i = 0; i < 10; i++)
        {
            float a = Mathf.Tau * i / 10f + 0.31f;
            var p = new Vector3(Mathf.Cos(a) * 31f, 0f, Mathf.Sin(a) * 31f);
            PropLibrary.Place(this, i % 3 == 0 ? "column_broken" : "column", p, rng.RandfRange(0f, 360f), 1.25f);
            blockers.Circle(p, 0.85f);
            AddBrazier(blockers, p * 1.5f, false);
        }
        for (int i = 0; i < 130; i++)
        {
            float a = rng.RandfRange(0f, Mathf.Tau), r = Mathf.Sqrt(rng.Randf()) * (Radius - 2f);
            string[] litter = { "bones", "skull", "pebbles", "pebbles", "candles" };
            PropLibrary.Place(this, litter[rng.RandiRange(0, litter.Length - 1)], new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r), rng.RandfRange(0f, 360f), rng.RandfRange(0.7f, 1.3f), false);
        }
        // Offerings ringed around the arrival seal.
        for (int i = 0; i < 16; i++)
        {
            float a = Mathf.Tau * (i + 0.5f) / 16f;
            PropLibrary.Place(this, i % 2 == 0 ? "candles" : "skull", new Vector3(Mathf.Cos(a) * 7.6f, 0f, Mathf.Sin(a) * 7.6f), -Mathf.RadToDeg(a) - 90f, 0.9f, false);
        }
        foreach (var (position, radius) in new[] { (Vector3.Zero, 4.2f), (new Vector3(0f, 0f, -13f), 3.6f) })
        {
            var disc = WorldMaterials.SigilDisc(radius, WorldMaterials.Sigil(new Color(Accent(1), 0.5f), 0.8f, 0.12f, 30f, 0.2f), 0.05f);
            disc.Position = position + Vector3.Up * 0.05f;
            AddChild(disc);
            _accentDiscs.Add(disc);
        }
        AddChild(SurfaceWorld.Motes(new Vector3(0f, 2f, 0f), new Vector3(28f, 2.5f, 28f), new Color(0.7f, 0.6f, 1f), 220, 6f, 0.3f));

        blockers.BuildBodies(this);
        Navigation = blockers.BuildNavigation(this, Radius * 0.99f);
        SetFloor(1);
    }

    private void AddBrazier(Blockers blockers, Vector3 position, bool shadow)
    {
        PropLibrary.Place(this, "brazier", position, 0f, 1.25f);
        blockers.Circle(position, 0.7f);
        FireEffect fire = FireEffect.Create(this, position + Vector3.Up * 1.45f, 1.1f, Accent(1), 3.6f, 14f, shadow);
        foreach (Node child in fire.GetChildren())
            if (child is OmniLight3D light) _accentLights.Add(light);
    }

    public void SetFloor(int floor)
    {
        Color accent = Accent(floor);
        _floor?.SetShaderParameter("accent", accent);
        _void?.SetShaderParameter("glow", accent * 0.35f);
        foreach (OmniLight3D light in _accentLights) light.LightColor = accent.Lerp(new Color(1f, 0.6f, 0.3f), 0.25f);
        foreach (MeshInstance3D disc in _accentDiscs)
            if (disc.MaterialOverride is ShaderMaterial sigil) sigil.SetShaderParameter("color", accent);
    }
}
