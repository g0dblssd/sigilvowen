using System;
using Godot;

namespace Sigilwoven;

/// <summary>
/// The surface map in one place. North (-Z) is up on screen. Pack, NPC and spawn positions are
/// owned by SpawnSequence / TownHubController; scenery keeps out of the circles listed here.
/// </summary>
public static class WorldLayout
{
    public const float BoundaryHalf = 60.8f;
    public const float MapHalf = 90f;

    public static readonly Vector2 Sanctuary = new(0f, 1f);
    public const float SanctuaryRadius = 13.6f;

    public static readonly Vector2 Camp = new(20f, 9f);       // Ember Raiders
    public static readonly Vector2 Forest = new(-23f, -18f);  // Veil Hexers
    public static readonly Vector2 Graveyard = new(9f, 30f);  // Broken Vow
    public static readonly Vector2 Ashlands = new(37f, -26f); // Ashen Teeth
    public static readonly Vector2 Bog = new(-39f, 24f);      // Pale Circle
    public static readonly Vector2 Ruins = new(2f, -41f);     // Hollow Oath

    /// <summary>Encounter centres (SpawnSequence) that must stay free of obstacles.</summary>
    public static readonly Vector2[] Packs =
    {
        new(15f, 7f), new(-18f, -13f), new(8f, 27f), new(34f, -22f), new(-36f, 21f), new(2f, -40f),
    };

    private static readonly Vector2[] Npcs = { new(-5f, 4f), new(5f, 4f), new(8f, -2f), new(2f, 8f), new(0f, -7f), Vector2.Zero };

    public static readonly Vector2[][] Paths =
    {
        new Vector2[] { new(8f, 3f), new(14f, 6f), new(19f, 10f) },
        new Vector2[] { new(-6f, -7f), new(-11f, -12f), new(-18f, -13f), new(-25f, -19f) },
        new Vector2[] { new(1f, 12f), new(1f, 18f), new(5f, 22f), new(8f, 27f), new(9f, 34f) },
        new Vector2[] { new(9f, -6f), new(17f, -13f), new(26f, -16f), new(34f, -22f), new(40f, -30f) },
        new Vector2[] { new(-11f, 5f), new(-18f, 9f), new(-24f, 17f), new(-31f, 19f), new(-36f, 21f) },
        new Vector2[] { new(0f, -10f), new(-2f, -18f), new(3f, -27f), new(2f, -34f), new(2f, -52f) },
    };

    public static readonly (Vector2 Centre, float Radius)[] Pools =
    {
        (new(-45f, 17f), 6.5f), (new(-44f, 31f), 7.5f), (new(-31f, 31f), 5f), (new(-33f, 12f), 3.6f),
        (new(-50f, 24f), 5f), (new(-26f, 37f), 3.5f), (new(-38f, 24f), 2.6f), (new(-52f, 40f), 6f),
    };

    private static readonly FastNoiseLite Noise = new() { Seed = 4711, Frequency = 0.07f, FractalOctaves = 3 };

    public static float N(float x, float z) => Noise.GetNoise2D(x, z);

    /// <summary>Signed distance to the walkable boundary; negative inside.</summary>
    public static float Edge(float x, float z)
    {
        float ax = Mathf.Abs(x), az = Mathf.Abs(z);
        float r = Mathf.Pow(Mathf.Pow(ax, 8f) + Mathf.Pow(az, 8f), 1f / 8f);
        return r - BoundaryHalf;
    }

    /// <summary>Set while the raid vault (a circle) replaces the surface (a rounded square).</summary>
    public static bool InVault { get; set; }

    /// <summary>Pulls a dash, blink or spawn point back inside the walls of whichever map is live.</summary>
    public static Vector3 ClampInside(Vector3 point)
    {
        const float margin = 0.8f;
        var flat = new Vector2(point.X, point.Z);
        float reach = InVault ? flat.Length() : Edge(point.X, point.Z) + BoundaryHalf;
        float limit = (InVault ? VaultWorld.Radius : BoundaryHalf) - margin;
        if (reach <= limit) return point;
        flat *= limit / reach;
        return new Vector3(flat.X, point.Y, flat.Y);
    }

    /// <summary>1 on the camera (south) side of the map, where the land falls away into a chasm.</summary>
    public static float Southness(float x, float z) => Mathf.SmoothStep(-9f, 9f, z - Mathf.Abs(x));

    /// <summary>Terrain height. Exactly zero wherever units can walk (ground clicks assume it).</summary>
    public static float Height(float x, float z)
    {
        float edge = Edge(x, z) - 0.6f - Mathf.Max(0f, N(x * 1.7f, z * 1.7f)) * 1.8f;
        if (edge <= 0f) return 0f;
        float rise = Mathf.Min(edge * 0.55f, 6f) * (1f + N(x, z) * 0.8f) + Mathf.Max(0f, N(x * 2.6f, z * 2.6f)) * Mathf.Min(edge, 3f);
        float drop = -Mathf.Min(edge * 2.4f, 16f) + N(x * 3f, z * 3f) * Mathf.Min(edge, 2.5f);
        return Mathf.Lerp(rise, drop, Southness(x, z));
    }

    public static float PathDistance(Vector2 p)
    {
        float best = float.MaxValue;
        foreach (Vector2[] path in Paths)
            for (int i = 1; i < path.Length; i++)
                best = Mathf.Min(best, Geometry2D.GetClosestPointToSegment(p, path[i - 1], path[i]).DistanceTo(p));
        return best;
    }

    public static float PoolDepth(Vector2 p)
    {
        float best = 0f;
        foreach (var (centre, radius) in Pools)
            best = Mathf.Max(best, 1f - p.DistanceTo(centre) / radius);
        return best;
    }

    /// <summary>May an obstacle of this radius stand here without burying a pack, NPC or road?</summary>
    public static bool Buildable(Vector2 p, float radius, float pathClearance = 2.3f)
    {
        if (Edge(p.X, p.Y) > -1.5f) return false;
        foreach (Vector2 pack in Packs)
            if (p.DistanceTo(pack) < 5.4f + radius) return false;
        foreach (Vector2 npc in Npcs)
            if (p.DistanceTo(npc) < 2.2f + radius) return false;
        if (p.DistanceTo(Sanctuary) < SanctuaryRadius + radius) return false;
        return PathDistance(p) > pathClearance + radius;
    }

    private static float Fall(Vector2 p, Vector2 centre, float inner, float outer) =>
        1f - Mathf.SmoothStep(inner, outer, p.DistanceTo(centre));

    private static float Rect(Vector2 p, float x0, float x1, float z0, float z1, float soft = 1.2f)
    {
        float d = Mathf.Max(Mathf.Max(x0 - p.X, p.X - x1), Mathf.Max(z0 - p.Y, p.Y - z1));
        return 1f - Mathf.SmoothStep(-soft, soft, d);
    }

    /// <summary>Paints the ground blend maps read by the terrain shader.</summary>
    public static (ImageTexture A, ImageTexture B, ImageTexture Tint) PaintMaps(int size)
    {
        var a = new byte[size * size * 4];
        var b = new byte[size * size * 4];
        var tint = new byte[size * size * 4];
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            var p = new Vector2((x + 0.5f) / size, (y + 0.5f) / size) * (MapHalf * 2f) - Vector2.One * MapHalf;
            float n = N(p.X * 2.2f, p.Y * 2.2f);
            float wide = N(p.X * 0.6f + 40f, p.Y * 0.6f);
            float path = PathDistance(p);
            float pool = PoolDepth(p);

            float cobble = 1f - Mathf.SmoothStep(0.8f, 2.3f, path + n * 0.9f);
            float dirt = (1f - Mathf.SmoothStep(1.6f, 4.2f, path + n * 2f)) * 0.95f;
            dirt = Mathf.Max(dirt, Fall(p, Camp, 7f, 12f + n * 4f));
            dirt = Mathf.Max(dirt, Fall(p, Forest, 12f, 22f) * (0.62f + n * 0.9f));
            dirt = Mathf.Max(dirt, Fall(p, Graveyard, 9f, 18f) * (0.45f + wide * 1.4f));
            dirt = Mathf.Max(dirt, Fall(p, Ruins, 14f, 22f) * (0.6f + n));
            dirt = Mathf.Max(dirt, Mathf.SmoothStep(0.08f, 0.34f, N(p.X * 0.9f - 71f, p.Y * 0.9f + 13f)) * 0.85f);
            float mud = Mathf.Max(Fall(p, Bog, 15f, 24f + n * 5f), pool > 0f ? 1f : 0f);
            float ash = Fall(p, Ashlands, 13f, 24f + n * 7f);
            float paving = Fall(p, Sanctuary, 11.4f + n * 1.2f, 13.2f + n * 1.2f);
            paving = Mathf.Max(paving, Rect(p, -8f, 12f, -55f, -31f) * (wide > 0.28f ? 0.35f : 1f));
            paving = Mathf.Max(paving, Fall(p, new Vector2(0f, -7f), 2.4f, 3.2f));
            float rock = Mathf.SmoothStep(-1.8f, 1.6f, Edge(p.X, p.Y) + n * 1.5f);
            rock = Mathf.Max(rock, Fall(p, Ashlands, 3f, 16f) * Mathf.Max(0f, n * 1.6f));
            float wet = Mathf.Clamp(pool * 4f, 0f, 1f);

            // Broad warm/cool drifts keep the open ground from reading as one flat sheet.
            float drift = Mathf.Clamp(N(p.X * 0.45f + 9f, p.Y * 0.45f - 31f) * 2.2f, -1f, 1f);
            Color shade = drift > 0f ? Colors.White.Lerp(new Color(1.35f, 1.12f, 0.78f), drift) : Colors.White.Lerp(new Color(0.78f, 0.9f, 1.02f), -drift);
            shade = shade.Lerp(new Color(0.78f, 0.68f, 0.82f), Fall(p, Forest, 10f, 25f));
            shade = shade.Lerp(new Color(0.72f, 0.96f, 0.84f), Fall(p, Bog, 14f, 30f));
            shade = shade.Lerp(new Color(0.82f, 0.94f, 1.02f), Fall(p, Graveyard, 10f, 22f));
            shade = shade.Lerp(new Color(1.12f, 0.98f, 0.82f), Fall(p, Camp, 6f, 15f));
            shade = shade.Lerp(new Color(0.94f, 0.96f, 1.06f), Fall(p, Ruins, 12f, 26f));
            shade = shade.Lerp(new Color(1.14f, 1.06f, 0.96f), Fall(p, Sanctuary, 9f, 18f));

            int i = (y * size + x) * 4;
            Put(a, i, cobble, dirt, mud, ash);
            Put(b, i, paving, rock, wet, 0f);
            Put(tint, i, shade.R * 0.5f, shade.G * 0.5f, shade.B * 0.5f, 1f);
        }
        return (Texture(size, a), Texture(size, b), Texture(size, tint));
    }

    private static void Put(byte[] data, int i, float r, float g, float b, float a)
    {
        data[i] = (byte)(Mathf.Clamp(r, 0f, 1f) * 255f);
        data[i + 1] = (byte)(Mathf.Clamp(g, 0f, 1f) * 255f);
        data[i + 2] = (byte)(Mathf.Clamp(b, 0f, 1f) * 255f);
        data[i + 3] = (byte)(Mathf.Clamp(a, 0f, 1f) * 255f);
    }

    private static ImageTexture Texture(int size, byte[] data) =>
        ImageTexture.CreateFromImage(Image.CreateFromData(size, size, false, Image.Format.Rgba8, data));
}
