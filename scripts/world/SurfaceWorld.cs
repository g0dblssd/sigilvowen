using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>The open world: sanctuary, six hunting grounds, roads, cliffs and the southern chasm.</summary>
public partial class SurfaceWorld : Node3D
{
    private readonly Blockers _blockers = new();
    private readonly RandomNumberGenerator _rng = new() { Seed = 45045 };
    public NavigationRegion3D? Navigation { get; private set; }

    public void Build()
    {
        FireEffect.ResetShadowBudget();
        AddChild(TerrainBuilder.Build());
        BuildGround();
        BuildSanctuary();
        BuildCamp();
        BuildForest();
        BuildGraveyard();
        BuildAshlands();
        BuildBog();
        BuildRuins();
        BuildRoads();
        BuildBorder();
        BuildWilds();
        BuildLandmarks();
        BuildGroundCover();
        BuildMist();
        BuildAmbience();
        _blockers.BuildBodies(this);
        Navigation = _blockers.BuildNavigation(this, WorldLayout.BoundaryHalf - 0.8f);
    }

    // ------------------------------------------------------------ helpers
    private float Range(float a, float b) => _rng.RandfRange(a, b);
    private static Vector3 At(float x, float z, float y = 0f) => new(x, y, z);
    private static Vector3 At(Vector2 p, float y = 0f) => new(p.X, y, p.Y);

    private void Put(string name, Vector3 position, float yaw = 0f, float scale = 1f, bool shadows = true) =>
        PropLibrary.Place(this, name, position, yaw, scale, shadows);

    private void Solid(string name, Vector3 position, float radius, float yaw = 0f, float scale = 1f)
    {
        Put(name, position, yaw, scale);
        _blockers.Circle(position, radius * scale);
    }

    private void SolidBox(string name, Vector3 position, float width, float depth, float yaw = 0f, float scale = 1f)
    {
        Put(name, position, yaw, scale);
        _blockers.Box(position, width * scale, depth * scale, yaw);
    }

    /// <summary>Random spots around a centre that respect packs, roads and earlier scenery.</summary>
    private IEnumerable<Vector3> Spots(Vector2 centre, float inner, float outer, int count, float clearance, float pathClearance = 2.3f)
    {
        int made = 0;
        for (int attempt = 0; attempt < count * 14 && made < count; attempt++)
        {
            float a = Range(0f, Mathf.Tau);
            float r = Mathf.Sqrt(Range(inner * inner, outer * outer));
            var p = centre + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r;
            Vector3 world = At(p);
            if (!WorldLayout.Buildable(p, clearance, pathClearance) || _blockers.Overlaps(world, clearance)) continue;
            made++;
            yield return world;
        }
    }

    private void Lantern(float x, float z, float yaw = 0f, bool shadow = false)
    {
        Put("lantern", At(x, z), yaw);
        _blockers.Circle(At(x, z), 0.25f);
        Vector3 bulb = new Vector3(0.55f, 1.5f, 0f).Rotated(Vector3.Up, Mathf.DegToRad(yaw));
        FireEffect.Create(this, At(x, z) + bulb, 0.5f, new Color(1f, 0.62f, 0.26f), 2.1f, 9f, shadow, flames: false);
    }

    private void Brazier(float x, float z, bool shadow = false, Color? tint = null)
    {
        Solid("brazier", At(x, z), 0.55f);
        FireEffect.Create(this, At(x, z, 1.15f), 0.85f, tint, 3.2f, 11f, shadow);
    }

    // ------------------------------------------------------------ base
    private void BuildGround()
    {
        var floor = new StaticBody3D { CollisionLayer = PhysicsLayers.World, CollisionMask = 0 };
        floor.AddChild(new CollisionShape3D { Shape = new BoxShape3D { Size = new Vector3(140f, 1f, 140f) }, Position = new Vector3(0f, -0.5f, 0f) });
        AddChild(floor);

        // Invisible wall along the boundary; cliffs and chasm rocks are its visible face.
        const int segments = 120;
        var wall = new StaticBody3D { CollisionLayer = PhysicsLayers.World, CollisionMask = 0 };
        for (int i = 0; i < segments; i++)
        {
            Vector3 a = At(Boundary(i / (float)segments, 0.5f)), b = At(Boundary((i + 1) / (float)segments, 0.5f));
            Vector3 d = b - a;
            wall.AddChild(new CollisionShape3D
            {
                Shape = new BoxShape3D { Size = new Vector3(1f, 4f, d.Length() + 0.3f) },
                Position = (a + b) * 0.5f + Vector3.Up * 2f,
                Rotation = new Vector3(0f, Mathf.Atan2(d.X, d.Z), 0f),
            });
        }
        AddChild(wall);

        AddChild(new MeshInstance3D
        {
            Mesh = new PlaneMesh { Size = new Vector2(420f, 420f) },
            MaterialOverride = Abyss(new Color(0.004f, 0.006f, 0.014f), new Color(0.05f, 0.13f, 0.2f), 1f),
            Position = new Vector3(0f, -15f, 0f),
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        });
    }

    public static ShaderMaterial Abyss(Color dark, Color glow, float energy)
    {
        var material = new ShaderMaterial { Shader = WorldMaterials.Shader("abyss") };
        material.SetShaderParameter("noise_tex", WorldMaterials.Noise);
        material.SetShaderParameter("dark", dark);
        material.SetShaderParameter("glow", glow);
        material.SetShaderParameter("energy", energy);
        return material;
    }

    /// <summary>Point on the map boundary (t in 0..1 clockwise), pushed outward by <paramref name="offset"/>.</summary>
    private static Vector2 Boundary(float t, float offset)
    {
        float a = t * Mathf.Tau;
        var dir = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
        float norm = Mathf.Pow(Mathf.Pow(Mathf.Abs(dir.X), 8f) + Mathf.Pow(Mathf.Abs(dir.Y), 8f), 1f / 8f);
        return dir * ((WorldLayout.BoundaryHalf + offset) / norm);
    }

    // ------------------------------------------------------------ zones
    private void BuildSanctuary()
    {
        // The crystal dais: layered rune circles under the totem.
        AddChild(WorldMaterials.SigilDisc(4.2f, WorldMaterials.Sigil(new Color(0.3f, 0.45f, 0.55f, 0.55f), 0.7f, 0.12f, 34f, 0.12f), 0.045f));
        AddChild(WorldMaterials.SigilDisc(11.3f, WorldMaterials.Sigil(new Color(0.3f, 0.34f, 0.4f, 0.16f), 0.4f, 0f, 96f, -0.04f), 0.035f));
        var well = new OmniLight3D { Position = At(0f, 0f, 3.2f), LightColor = new Color(0.4f, 0.6f, 0.75f), LightEnergy = 1f, OmniRange = 9f };
        AddChild(well);

        // Broken ring wall with a gate wherever a road leaves.
        const int segments = 22;
        for (int i = 0; i < segments; i++)
        {
            float a = Mathf.Tau * (i + 0.5f) / segments;
            var p = WorldLayout.Sanctuary + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * WorldLayout.SanctuaryRadius;
            if (WorldLayout.PathDistance(p) < 3.6f) continue;
            float yaw = -Mathf.RadToDeg(a) - 90f;
            string piece = i % 3 == 0 ? "wall_1" : "wall_2";
            SolidBox(piece, At(p), 3.5f, 0.7f, yaw, 0.86f);
            float end = Mathf.Tau * (i + 1f) / segments;
            var post = WorldLayout.Sanctuary + new Vector2(Mathf.Cos(end), Mathf.Sin(end)) * WorldLayout.SanctuaryRadius;
            if (WorldLayout.PathDistance(post) > 2.6f) Solid("pillar_post", At(post), 0.5f, yaw);
        }
        Brazier(-7.6f, -7.2f, true);
        Brazier(7.8f, -7.0f);
        Brazier(-9.6f, 8.4f);
        Brazier(10.2f, 8.2f, true);

        // Guide's study, broker's stall, the wheel. NPCs stand at (-5,4), (5,4) and (8,-2).
        SolidBox("lectern", At(-6.5f, 3.2f), 0.8f, 0.8f, 25f);
        SolidBox("shelf", At(-8.3f, 2.2f), 1.7f, 0.5f, 62f);
        Put("candles", At(-6.9f, 4.6f), 20f);
        AddChild(Rug(At(-5.2f, 4.1f), 3.2f, new Color(0.3f, 0.42f, 0.5f, 0.35f)));
        SolidBox("stall", At(6.6f, 3.0f), 3.2f, 1.3f, -18f);
        Solid("crate", At(8.9f, 3.9f), 0.55f, 14f);
        Put("crate", At(9.0f, 3.9f, 0.9f), 39f, 0.7f);
        Solid("barrel", At(8.6f, 5.0f), 0.45f);
        FireEffect.Create(this, At(5.6f, 2.6f, 1.5f), 0.4f, new Color(1f, 0.6f, 0.25f), 1.6f, 6f, flames: false);
        SolidBox("fortune_board", At(9.5f, -3.0f), 2.6f, 0.6f, -34f);
        Put("candles", At(10.4f, -1.4f), 80f);
        AddChild(Rug(At(8f, -1.9f), 3f, new Color(0.38f, 0.22f, 0.4f, 0.4f)));

        foreach (var (x, z) in new[] { (-4.6f, -10.2f), (4.6f, -10.2f), (-12f, 1.5f), (12.6f, -0.5f) })
        {
            Solid("banner", At(x, z), 0.3f);
        }

        // Vault of Torment gate (its label and light come from DungeonController).
        Put("vault_gate", At(2f, 8.5f));
        foreach (float side in new[] { -1.42f, 1.42f }) _blockers.Circle(At(2f + side, 8f), 0.5f);
        AddChild(WorldMaterials.SigilDisc(2.3f, WorldMaterials.Sigil(new Color(0.42f, 0.16f, 0.5f, 0.75f), 1.1f, 0.2f, 18f, -0.5f), 0.05f).Moved(At(2f, 7.9f, 0.05f)));
        AddChild(Motes(At(2f, 8f, 0.2f), new Vector3(1f, 0.1f, 0.6f), new Color(0.4f, 0.18f, 0.5f), 18, 2.2f, 0.9f));

        // Training yard around the dummy.
        AddChild(WorldMaterials.SigilDisc(1.9f, WorldMaterials.Sigil(new Color(0.55f, 0.32f, 0.14f, 0.35f), 1f, 0f, 16f, 0f)).Moved(At(0f, -7f, 0.05f)));
    }

    private static MeshInstance3D Rug(Vector3 position, float size, Color color) =>
        WorldMaterials.SigilDisc(size * 0.5f, WorldMaterials.Sigil(color, 0.8f, 0.1f, 20f, 0.05f)).Moved(position + Vector3.Up * 0.04f);

    private void BuildCamp()
    {
        Vector2 c = WorldLayout.Camp;
        Solid("campfire", At(21.8f, 11.8f), 0.9f);
        FireEffect.Create(this, At(21.8f, 11.8f, 0.35f), 1.5f, null, 4.2f, 15f, true);
        SolidBox("tent", At(23.5f, 5.5f), 3f, 2.9f, -55f);
        SolidBox("tent", At(20.5f, 16.5f), 3f, 2.9f, -150f);
        SolidBox("tent", At(27f, 11f), 3f, 2.9f, -92f);
        SolidBox("cart", At(17.5f, 16f), 2.4f, 1.6f, 25f);
        SolidBox("log", At(24f, 14f), 3.2f, 0.6f, 50f);
        foreach (var (x, z) in new[] { (22.6f, 7.8f), (25.6f, 8.4f), (25f, 15.6f), (18.6f, 2.2f) }) Solid("crate", At(x, z), 0.55f, Range(0f, 90f));
        foreach (var (x, z) in new[] { (26.2f, 7.4f), (18.9f, 17.6f), (19.8f, 2.6f) }) Solid("barrel", At(x, z), 0.45f);
        for (int i = 0; i < 9; i++)
        {
            float a = Mathf.DegToRad(-62f + i * 16f);
            var p = c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 11.5f;
            if (WorldLayout.PathDistance(p) < 2.5f) continue;
            SolidBox("stake", At(p), 2.8f, 0.5f, -Mathf.RadToDeg(a) - 90f);
        }
        Lantern(16.8f, 13.5f, 30f);
        foreach (var (x, z) in new[] { (19.5f, 12.8f), (13.4f, 12f), (23f, 2.5f) }) Put("bones", At(x, z), Range(0f, 360f), shadows: false);
        AddChild(Smoke(At(21.8f, 11.8f, 1.6f)));
    }

    private void BuildForest()
    {
        foreach (Vector3 p in Spots(WorldLayout.Forest, 4f, 23f, 36, 1.35f, 1.8f))
            Solid($"tree_{_rng.RandiRange(0, 3)}", p, 0.45f, Range(0f, 360f), Range(0.75f, 1.2f));
        foreach (Vector3 p in Spots(WorldLayout.Forest, 3f, 22f, 7, 1f)) Solid("stump", p, 0.55f, Range(0f, 360f));
        foreach (Vector3 p in Spots(WorldLayout.Forest, 4f, 22f, 4, 1.8f)) SolidBox("log", p, 3.2f, 0.6f, Range(0f, 180f));
        foreach (Vector3 p in Spots(WorldLayout.Forest, 0f, 22f, 26, 0.2f, 0.5f))
        {
            Put("mushroom", p, Range(0f, 360f), Range(0.7f, 1.5f), false);
        }
        foreach (var (x, z) in new[] { (-25f, -10f), (-12f, -20f), (-28f, -25f), (-17f, -25f) })
        {
            AddChild(new OmniLight3D { Position = At(x, z, 1.1f), LightColor = new Color(0.4f, 0.25f, 0.55f), LightEnergy = 0.9f, OmniRange = 7f, DistanceFadeEnabled = true, DistanceFadeBegin = 40f });
            AddChild(Motes(At(x, z, 1.2f), new Vector3(4f, 1f, 4f), new Color(0.42f, 0.32f, 0.5f), 10, 4f, 0.15f));
        }
        Solid("standing_stone", At(-24.5f, -13.5f), 0.7f, 30f);
    }

    private void BuildGraveyard()
    {
        // Fence around the yard, gate where the road enters.
        const float x0 = -9f, x1 = 27f, z0 = 19f, z1 = 45f;
        void Fence(float x, float z, float yaw)
        {
            if (WorldLayout.PathDistance(new Vector2(x, z)) < 2.8f) return;
            SolidBox("fence", At(x, z), 3.1f, 0.3f, yaw);
        }
        for (float x = x0 + 1.6f; x < x1; x += 3.2f)
        {
            if (x > 13f || x < -3f) Fence(x, z0, 0f);
            Fence(x, z1, 0f);
        }
        for (float z = z0 + 1.6f; z < z1; z += 3.2f)
        {
            Fence(x0, z, 90f);
            Fence(x1, z, 90f);
        }

        string[] stones = { "grave_round", "grave_round", "grave_cross", "grave_gothic", "grave_broken" };
        for (float z = z0 + 3f; z < z1 - 2f; z += 3.6f)
        for (float x = x0 + 2.5f; x < x1 - 1.5f; x += 2.9f)
        {
            var p = new Vector2(x + Range(-0.35f, 0.35f), z + Range(-0.3f, 0.3f));
            if (!WorldLayout.Buildable(p, 0.4f, 1.6f) || _blockers.Overlaps(At(p), 0.5f) || _rng.Randf() < 0.14f) continue;
            string stone = stones[_rng.RandiRange(0, stones.Length - 1)];
            Put(stone, At(p), Range(-12f, 12f), Range(0.85f, 1.12f));
            _blockers.Circle(At(p), 0.36f);
            if (_rng.Randf() < 0.4f) Put("grave_slab", At(p.X, p.Y + 1.25f), Range(-6f, 6f), 0.9f, false);
            else if (_rng.Randf() < 0.15f) Put("candles", At(p.X, p.Y + 0.5f), Range(0f, 360f), 0.8f, false);
        }
        SolidBox("mausoleum", At(21f, 37f), 5f, 4.8f, -28f);
        SolidBox("coffin", At(16f, 34.5f), 1f, 2.1f, 38f);
        Solid("statue", At(-4f, 37f), 0.85f, 14f, 1.15f);
        foreach (Vector3 p in Spots(WorldLayout.Graveyard, 8f, 19f, 6, 1f, 1.5f))
            Solid($"tree_{_rng.RandiRange(1, 3)}", p, 0.45f, Range(0f, 360f), Range(0.7f, 0.95f));
        foreach (Vector3 p in Spots(WorldLayout.Graveyard, 0f, 17f, 10, 0.2f, 0.2f)) Put(_rng.Randf() < 0.5f ? "skull" : "bones", p, Range(0f, 360f), 1f, false);
        Lantern(-1.8f, 20.5f, 0f, true);
        Lantern(4.6f, 17.8f, 180f);
        Lantern(13.5f, 33f, 200f);
        Lantern(0f, 33.5f, 20f);
        FireEffect.Create(this, At(19.8f, 34.4f, 1.2f), 0.45f, new Color(0.4f, 0.65f, 0.55f), 1.8f, 7f);
    }

    private void BuildAshlands()
    {
        foreach (Vector3 p in Spots(WorldLayout.Ashlands, 5f, 21f, 16, 1.1f))
            Solid($"rock_{_rng.RandiRange(0, 2)}", p, 0.95f, Range(0f, 360f), Range(0.75f, 1.3f));
        foreach (Vector3 p in Spots(WorldLayout.Ashlands, 4f, 22f, 12, 0.9f))
        {
            PropLibrary.Place(this, $"tree_{_rng.RandiRange(2, 3)}", p, Range(0f, 360f), Range(0.65f, 0.9f)).MaterialOverride = Charred();
            _blockers.Circle(p, 0.35f);
        }
        foreach (Vector3 p in Spots(WorldLayout.Ashlands, 5f, 20f, 7, 1.1f))
            Solid("spike_cluster", p, 0.75f, Range(0f, 360f), Range(0.7f, 1.1f));
        foreach (Vector3 p in Spots(WorldLayout.Ashlands, 2f, 20f, 16, 0.2f, 0.4f)) Put(_rng.Randf() < 0.45f ? "skull" : "bones", p, Range(0f, 360f), Range(0.9f, 1.6f), false);
        int fire = 0;
        foreach (Vector3 p in Spots(WorldLayout.Ashlands, 7f, 17f, 5, 1f))
        {
            Solid("campfire", p, 0.8f, Range(0f, 360f));
            FireEffect.Create(this, p + Vector3.Up * 0.3f, 1.2f, new Color(1f, 0.34f, 0.08f), 3.4f, 12f, fire++ == 0);
        }
        AddChild(Motes(At(WorldLayout.Ashlands, 1.5f), new Vector3(16f, 1.5f, 16f), new Color(1f, 0.42f, 0.1f), 130, 5f, 0.9f));
    }

    private StandardMaterial3D? _charred;
    private StandardMaterial3D Charred() => _charred ??= new StandardMaterial3D { AlbedoColor = new Color(0.035f, 0.028f, 0.028f), Roughness = 0.95f };

    private void BuildBog()
    {
        var water = new ShaderMaterial { Shader = WorldMaterials.Shader("water") };
        water.SetShaderParameter("noise_tex", WorldMaterials.Noise);
        int index = 0;
        foreach (var (centre, radius) in WorldLayout.Pools)
        {
            AddChild(new MeshInstance3D { Mesh = Pool(radius, ++index), MaterialOverride = water, Position = At(centre, 0.03f + index * 0.002f), CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });
            var reeds = new List<Transform3D>();
            var lilies = new List<Transform3D>();
            for (int i = 0; i < (int)(radius * 7f * WorldSettings.ScatterDensity); i++)
            {
                float a = Range(0f, Mathf.Tau);
                var p = centre + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * radius * Range(0.72f, 1.02f);
                if (WorldLayout.PathDistance(p) > 1.8f) reeds.Add(PropLibrary.Transform(At(p), Range(0f, 360f), Vector3.One * Range(0.7f, 1.25f)));
            }
            for (int i = 0; i < (int)(radius * 0.8f); i++)
            {
                var p = centre + new Vector2(Range(-1f, 1f), Range(-1f, 1f)) * radius * 0.5f;
                lilies.Add(PropLibrary.Transform(At(p), Range(0f, 360f), Vector3.One * Range(0.7f, 1.1f)));
            }
            PropLibrary.Scatter(this, "reed", reeds);
            PropLibrary.Scatter(this, "lily", lilies);
        }

        // The Pale Circle.
        for (int i = 0; i < 7; i++)
        {
            float a = Mathf.Tau * i / 7f + 0.2f;
            var p = WorldLayout.Bog + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 8.2f;
            if (WorldLayout.PathDistance(p) < 2f) continue;
            Solid("standing_stone", At(p), 0.7f, -Mathf.RadToDeg(a) - 90f, Range(0.85f, 1.15f));
        }
        AddChild(WorldMaterials.SigilDisc(6.6f, WorldMaterials.Sigil(new Color(0.25f, 0.5f, 0.38f, 0.2f), 1f, 0f, 40f, -0.08f)).Moved(At(WorldLayout.Bog, 0.06f)));
        foreach (Vector3 p in Spots(WorldLayout.Bog, 10f, 25f, 20, 0.9f, 1.8f))
            Solid($"tree_{_rng.RandiRange(1, 3)}", p, 0.45f, Range(0f, 360f), Range(0.7f, 1f));
        foreach (Vector3 p in Spots(WorldLayout.Bog, 0f, 22f, 16, 0.2f, 0.5f)) Put(_rng.Randf() < 0.6f ? "mushroom" : "skull", p, Range(0f, 360f), Range(0.8f, 1.4f), false);
        foreach (var (x, z) in new[] { (-44f, 18f), (-42f, 31f), (-30f, 29f), (-33f, 14f) })
        {
            var colour = new Color(0.3f, 0.55f, 0.42f);
            AddChild(new OmniLight3D { Position = At(x, z, 1.4f), LightColor = colour, LightEnergy = 1.8f, OmniRange = 9f, DistanceFadeEnabled = true, DistanceFadeBegin = 40f });
            AddChild(Motes(At(x, z, 1.3f), new Vector3(4.5f, 0.9f, 4.5f), colour, 22, 4.5f, 0.1f));
        }
        Lantern(-27f, 17f, -40f);
    }

    private static ArrayMesh Pool(float radius, int seed)
    {
        const int sides = 40;
        var noise = new FastNoiseLite { Seed = seed, Frequency = 0.6f };
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.Triangles);
        var rim = new Vector3[sides];
        var mid = new Vector3[sides];
        for (int i = 0; i < sides; i++)
        {
            float a = Mathf.Tau * i / sides;
            float wobble = 1f + noise.GetNoise2D(Mathf.Cos(a) * 2f, Mathf.Sin(a) * 2f) * 0.55f;
            rim[i] = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * radius * wobble;
            mid[i] = rim[i] * 0.55f;
        }
        void Vertex(Vector3 v, float alpha)
        {
            st.SetColor(new Color(1f, 1f, 1f, alpha));
            st.SetNormal(Vector3.Up);
            st.AddVertex(v);
        }
        for (int i = 0; i < sides; i++)
        {
            int n = (i + 1) % sides;
            Vertex(Vector3.Zero, 1f); Vertex(mid[i], 1f); Vertex(mid[n], 1f);
            Vertex(mid[i], 1f); Vertex(rim[i], 0f); Vertex(rim[n], 0f);
            Vertex(mid[i], 1f); Vertex(rim[n], 0f); Vertex(mid[n], 1f);
        }
        return st.Commit();
    }

    private void BuildRuins()
    {
        // A roofless cathedral: nave columns, fallen walls and a statue at the altar end.
        foreach (float z in new[] { -33.5f, -39f, -44.5f, -50f })
        {
            foreach (float x in new[] { -6.5f, 10.5f })
            {
                bool broken = _rng.Randf() < 0.45f;
                Solid(broken ? "column_broken" : "column", At(x, z), 0.68f, Range(0f, 360f));
            }
        }
        SolidBox("arch", At(2f, -30f), 0.1f, 0.1f);
        foreach (float side in new[] { -2.25f, 2.25f }) _blockers.Circle(At(2f + side, -30f), 0.75f);
        SolidBox("arch", At(2f, -53f), 0.1f, 0.1f, 0f, 1.25f);
        foreach (float side in new[] { -2.8f, 2.8f }) _blockers.Circle(At(2f + side, -53f), 0.9f);
        Solid("statue", At(2f, -50f), 1f, 0f, 1.45f);
        Put("candles", At(0.6f, -48.6f), 10f, 1.4f);
        Put("candles", At(3.5f, -48.7f), 120f, 1.4f);
        FireEffect.Create(this, At(2f, -48.2f, 0.9f), 0.5f, new Color(1f, 0.66f, 0.3f), 2.6f, 9f, flames: false);
        for (int i = 0; i < 6; i++)
        {
            float z = -32.5f - i * 4f;
            if (i % 2 == 0 || i == 3)
            {
                SolidBox($"wall_{i % 3}", At(-12f, z), 4f, 0.7f, 90f, 1.15f);
                SolidBox($"wall_{(i + 1) % 3}", At(16f, z), 4f, 0.7f, -90f, 1.15f);
            }
        }
        SolidBox("wall_0", At(-7.5f, -55f), 4f, 0.7f, 0f, 1.2f);
        SolidBox("wall_1", At(11.5f, -55f), 4f, 0.7f, 0f, 1.2f);
        SolidBox("column_fallen", At(-6f, -47f), 4.2f, 1f, 28f);
        Brazier(-3.5f, -33f, false, new Color(0.55f, 0.66f, 0.8f));
        Brazier(7.5f, -33f, false, new Color(0.55f, 0.66f, 0.8f));
        foreach (Vector3 p in Spots(WorldLayout.Ruins, 9f, 22f, 14, 0.9f, 1.8f))
            Solid("rock_3", p, 0.55f, Range(0f, 360f), Range(1f, 1.8f));
        AddChild(Motes(At(WorldLayout.Ruins, 2f), new Vector3(10f, 2f, 10f), new Color(0.4f, 0.45f, 0.52f), 30, 6f, 0.12f));
    }

    private void BuildRoads()
    {
        Lantern(10.6f, 7.2f, 160f);
        Lantern(-9.8f, -13.6f, 0f);
        Lantern(-1.6f, 14.8f, 0f);
        Lantern(14.8f, -8.6f, 180f);
        Lantern(27.2f, -19.4f, 30f);
        Lantern(-17f, 11.4f, 0f);
        Lantern(-3.6f, -17.2f, 0f);
        Lantern(5.4f, -27.5f, 180f);
        Solid("standing_stone", At(12f, -5.2f), 0.6f, -20f, 0.7f);
        SolidBox("cart", At(-13f, 11f), 2.4f, 1.6f, -40f);
    }

    // ------------------------------------------------------------ frame
    private void BuildBorder()
    {
        const int count = 96;
        for (int i = 0; i < count; i++)
        {
            float t = i / (float)count;
            Vector2 p = Boundary(t, 2.6f + Range(-0.3f, 0.8f));
            float south = WorldLayout.Southness(p.X, p.Y);
            float yaw = Mathf.RadToDeg(Mathf.Atan2(-p.X, -p.Y)); // face the middle of the map
            if (Mathf.Abs(p.X) > Mathf.Abs(p.Y)) yaw = p.X > 0f ? -90f : 90f;
            else yaw = p.Y > 0f ? 180f : 0f;
            if (south > 0.5f)
            {
                // Low broken lip so nothing blocks the camera, with ledges stepping down into the chasm.
                Put($"rock_{_rng.RandiRange(0, 2)}", At(Boundary(t, 1.2f), -0.25f), Range(0f, 360f), Range(0.55f, 1.0f));
                if (i % 2 == 0)
                {
                    Vector2 deep = Boundary(t, Range(4f, 8f));
                    Put($"cliff_{i % 3}", At(deep, Range(-15f, -11f)), yaw + Range(-25f, 25f), Range(0.9f, 1.3f), false);
                }
                continue;
            }
            bool side = south > 0.05f || (Mathf.Abs(p.X) > Mathf.Abs(p.Y) && p.Y > 0f);
            float scale = side ? Range(0.55f, 0.8f) : Range(0.9f, 1.3f);
            Put($"cliff_{_rng.RandiRange(0, 2)}", At(p, -0.4f), yaw + Range(-14f, 14f), scale);
            if (i % 2 == 0)
            {
                Vector2 back = Boundary(t, Range(7f, 11f));
                Put($"cliff_{_rng.RandiRange(0, 2)}", At(back, WorldLayout.Height(back.X, back.Y) - 2.5f), yaw + Range(-30f, 30f), Range(0.9f, 1.4f) * (side ? 0.7f : 1.1f), false);
            }
            Vector2 foot = Boundary(t + 0.4f / count, Range(0.2f, 0.9f));
            Put($"rock_{_rng.RandiRange(0, 3)}", At(foot), Range(0f, 360f), Range(0.5f, 1.0f));
            if (i % 3 == 1)
            {
                Vector2 top = Boundary(t, Range(9f, 14f));
                Put($"tree_{_rng.RandiRange(0, 3)}", At(top, WorldLayout.Height(top.X, top.Y)), Range(0f, 360f), Range(0.9f, 1.4f), false);
            }
        }
    }

    /// <summary>Scattered boulders, dead trees and ruins between the named zones.</summary>
    private void BuildWilds()
    {
        foreach (Vector3 p in Spots(Vector2.Zero, 17f, 57f, 70, 1.2f, 2.6f))
            Solid($"rock_{_rng.RandiRange(0, 2)}", p, 0.9f, Range(0f, 360f), Range(0.55f, 1.15f));
        foreach (Vector3 p in Spots(Vector2.Zero, 17f, 57f, 75, 1f, 2.4f))
            Solid($"tree_{_rng.RandiRange(0, 3)}", p, 0.45f, Range(0f, 360f), Range(0.7f, 1.15f));
        foreach (Vector3 p in Spots(Vector2.Zero, 18f, 55f, 16, 2.2f, 2.6f))
            SolidBox($"wall_{_rng.RandiRange(0, 2)}", p, 4f, 0.7f, Range(-30f, 30f));
        foreach (Vector3 p in Spots(Vector2.Zero, 17f, 55f, 12, 0.8f, 2.2f))
            Solid("column_broken", p, 0.65f, Range(0f, 360f), Range(0.7f, 0.95f));
        foreach (Vector3 p in Spots(Vector2.Zero, 16f, 55f, 26, 0.3f, 1.4f))
            Put(_rng.Randf() < 0.5f ? "grave_cross" : "grave_broken", p, Range(-30f, 30f), Range(0.8f, 1f));
    }

    /// <summary>Small points of light and colour so the wilds reward a second look.</summary>
    private void BuildLandmarks()
    {
        int lit = 0;
        foreach (Vector3 p in Spots(Vector2.Zero, 22f, 54f, 14, 1.2f, 1.5f))
        {
            bool warm = lit % 3 == 2;
            var colour = warm ? new Color(1f, 0.55f, 0.18f) : new Color(0.36f, 0.5f, 0.62f);
            if (warm)
            {
                Solid("campfire", p, 0.75f, Range(0f, 360f), 0.85f);
                FireEffect.Create(this, p + Vector3.Up * 0.25f, 0.8f, colour, 2.4f, 10f);
                Put("bones", p + new Vector3(1.4f, 0f, 0.5f), Range(0f, 360f), 1f, false);
            }
            else
            {
                Solid("crystal", p, 0.55f, Range(0f, 360f), Range(0.55f, 0.85f));
                Tint(GetChild<MeshInstance3D>(GetChildCount() - 1), "crystal", colour);
                AddChild(new OmniLight3D { Position = p + Vector3.Up * 1.3f, LightColor = colour, LightEnergy = 1.7f, OmniRange = 8f, DistanceFadeEnabled = true, DistanceFadeBegin = 40f });
                AddChild(Motes(p + Vector3.Up, new Vector3(1.6f, 0.7f, 1.6f), colour, 9, 3.5f, 0.25f));
            }
            lit++;
        }
    }

    /// <summary>Recolours the glowing surface of one placed prop.</summary>
    private void Tint(MeshInstance3D instance, string prop, Color colour)
    {
        Mesh mesh = PropLibrary.Get(prop);
        for (int i = 0; i < mesh.GetSurfaceCount(); i++)
        {
            if (mesh.SurfaceGetMaterial(i) != WorldMaterials.Slot("glow")) continue;
            instance.SetSurfaceOverrideMaterial(i, _crystal ??= new StandardMaterial3D
            {
                AlbedoColor = colour * 0.5f, Roughness = 0.15f, Metallic = 0.2f,
                EmissionEnabled = true, Emission = colour, EmissionEnergyMultiplier = 0.35f,
            });
        }
    }

    private StandardMaterial3D? _crystal;

    private void BuildGroundCover()
    {
        var clumps = new FastNoiseLite { Seed = 99, Frequency = 0.085f, FractalOctaves = 2 };
        var grass = new[] { new List<Transform3D>(), new List<Transform3D>(), new List<Transform3D>() };
        var fern = new List<Transform3D>();
        var pebbles = new List<Transform3D>();
        var leaves = new List<Transform3D>();
        float spacing = 1.15f / Mathf.Sqrt(WorldSettings.ScatterDensity);
        for (float z = -63f; z < 63f; z += spacing)
        for (float x = -63f; x < 63f; x += spacing)
        {
            var p = new Vector2(x + Range(-0.55f, 0.55f), z + Range(-0.55f, 0.55f));
            if (WorldLayout.Edge(p.X, p.Y) > 0.2f) continue;
            float path = WorldLayout.PathDistance(p);
            float pool = WorldLayout.PoolDepth(p);
            bool paved = p.DistanceTo(WorldLayout.Sanctuary) < 12.8f || (p.X > -8f && p.X < 12f && p.Y > -55f && p.Y < -31f);
            float roll = _rng.Randf();
            if (path < 1.9f || paved)
            {
                if (roll < (paved ? 0.035f : 0.09f)) pebbles.Add(PropLibrary.Transform(At(p), Range(0f, 360f), Vector3.One * Range(0.45f, 0.8f)));
                else if (paved && roll < 0.075f && path > 2f) grass[1].Add(PropLibrary.Transform(At(p), Range(0f, 360f), Vector3.One * Range(0.5f, 0.75f)));
                continue;
            }
            float ashen = 1f - p.DistanceTo(WorldLayout.Ashlands) / 22f;
            float forest = 1f - p.DistanceTo(WorldLayout.Forest) / 24f;
            float density = clumps.GetNoise2D(p.X, p.Y) * 1.6f + 0.42f;
            if (ashen > 0f || pool > 0.12f) density -= 1f;
            if (roll < density)
            {
                int kind = p.DistanceTo(WorldLayout.Bog) < 22f ? 2 : clumps.GetNoise2D(p.Y * 1.7f, p.X * 1.7f) > 0.05f ? 1 : 0;
                grass[kind].Add(PropLibrary.Transform(At(p), Range(0f, 360f), Vector3.One * Range(0.7f, 1.3f)));
            }
            else if (roll > 0.965f) pebbles.Add(PropLibrary.Transform(At(p), Range(0f, 360f), Vector3.One * Range(0.6f, 1.3f)));
            if (forest > 0f && _rng.Randf() < 0.28f) leaves.Add(PropLibrary.Transform(At(p.X, p.Y, Range(0f, 0.01f)), Range(0f, 360f), Vector3.One * Range(0.8f, 1.3f)));
            else if (_rng.Randf() < 0.02f) leaves.Add(PropLibrary.Transform(At(p), Range(0f, 360f), Vector3.One));
            if ((forest > 0.15f || p.DistanceTo(WorldLayout.Bog) < 20f) && _rng.Randf() < 0.07f) fern.Add(PropLibrary.Transform(At(p), Range(0f, 360f), Vector3.One * Range(0.7f, 1.3f)));
        }
        for (int i = 0; i < 3; i++) PropLibrary.Scatter(this, $"grass_{i}", grass[i]);
        PropLibrary.Scatter(this, "fern", fern);
        PropLibrary.Scatter(this, "pebbles", pebbles);
        PropLibrary.Scatter(this, "leaves", leaves);
        GD.Print($"[World] Ground cover: {grass[0].Count + grass[1].Count + grass[2].Count} tufts.");
    }

    // ------------------------------------------------------------ atmosphere
    private void BuildMist()
    {
        AddMist(At(WorldLayout.Bog, 0.55f), 52f, new Color(0.26f, 0.48f, 0.43f), 0.36f);
        AddMist(At(WorldLayout.Graveyard, 0.5f), 40f, new Color(0.38f, 0.48f, 0.66f), 0.26f);
        AddMist(At(WorldLayout.Forest, 0.7f), 42f, new Color(0.38f, 0.3f, 0.5f), 0.34f);
        AddMist(At(WorldLayout.Ruins, 0.45f), 32f, new Color(0.4f, 0.5f, 0.68f), 0.26f);
        AddMist(At(WorldLayout.Ashlands, 0.6f), 36f, new Color(0.34f, 0.18f, 0.12f), 0.3f);
        // Cloud sea filling the chasm.
        AddMist(At(0f, 72f, -3f), 150f, new Color(0.14f, 0.2f, 0.33f), 0.75f);
        AddMist(At(-20f, 80f, -7f), 170f, new Color(0.08f, 0.14f, 0.26f), 0.8f);
    }

    public void AddMist(Vector3 position, float size, Color colour, float density)
    {
        var material = new ShaderMaterial { Shader = WorldMaterials.Shader("mist") };
        material.SetShaderParameter("noise_tex", WorldMaterials.Noise);
        material.SetShaderParameter("color", colour);
        material.SetShaderParameter("density", density);
        AddChild(new MeshInstance3D
        {
            Mesh = new PlaneMesh { Size = Vector2.One * size },
            MaterialOverride = material,
            Position = position,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        });
    }

    private void BuildAmbience()
    {
        AddChild(Motes(At(WorldLayout.Camp, 2f), new Vector3(9f, 1.5f, 9f), new Color(1f, 0.6f, 0.2f), 24, 4f, 0.5f));
        AddChild(Motes(At(0f, 0f, 1.6f), new Vector3(7f, 1.4f, 7f), new Color(0.35f, 0.7f, 1f), 40, 5f, 0.25f));
    }

    public static GpuParticles3D Motes(Vector3 position, Vector3 extents, Color colour, int amount, float lifetime, float rise)
    {
        var process = new ParticleProcessMaterial
        {
            EmissionShape = ParticleProcessMaterial.EmissionShapeEnum.Box,
            EmissionBoxExtents = extents,
            Direction = Vector3.Up,
            Spread = 75f,
            InitialVelocityMin = rise * 0.3f,
            InitialVelocityMax = rise,
            Gravity = new Vector3(0.05f, rise * 0.15f, 0f),
            ScaleMin = 0.5f,
            ScaleMax = 1.4f,
            ColorRamp = VfxKit.Ramp(new Color(colour, 0f), new Color(colour, 1f), new Color(colour, 0.55f), new Color(colour, 0f)),
        };
        GpuParticles3D particles = VfxKit.Particles(process, VfxKit.Quad(0.11f, VfxKit.Dot, additive: true, energy: 2.4f), Mathf.RoundToInt(amount * WorldSettings.ParticleScale), lifetime);
        particles.Position = position;
        particles.VisibilityAabb = new Aabb(-extents - Vector3.One * 3f, extents * 2f + Vector3.One * 6f);
        return particles;
    }

    private static GpuParticles3D Smoke(Vector3 position)
    {
        var process = new ParticleProcessMaterial
        {
            Direction = Vector3.Up,
            Spread = 10f,
            InitialVelocityMin = 0.7f,
            InitialVelocityMax = 1.1f,
            Gravity = new Vector3(0.25f, 0.1f, 0f),
            ScaleMin = 0.7f,
            ScaleMax = 1.2f,
            ScaleCurve = VfxKit.Curve(0.4f, 1f, 2.2f),
            ColorRamp = VfxKit.Ramp(new Color(0.12f, 0.1f, 0.1f, 0f), new Color(0.16f, 0.14f, 0.14f, 0.3f), new Color(0.1f, 0.1f, 0.12f, 0f)),
        };
        GpuParticles3D smoke = VfxKit.Particles(process, VfxKit.Quad(1.1f, VfxKit.Puff, additive: false, energy: 1f), Mathf.RoundToInt(12 * WorldSettings.ParticleScale), 4f);
        smoke.Position = position;
        return smoke;
    }
}

internal static class NodeExtensions
{
    public static T Moved<T>(this T node, Vector3 position) where T : Node3D
    {
        node.Position = position;
        return node;
    }
}
