using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>
/// Solid footprints of scenery. The same list produces the physics bodies and the holes in the
/// navigation mesh, so what stops the hero also steers the monsters.
/// </summary>
public sealed class Blockers
{
    private const float AgentRadius = 0.55f;
    private readonly List<(Vector3 Centre, float Radius, Vector2 Half, float Yaw, float Height)> _items = new();

    public int Count => _items.Count;

    public void Circle(Vector3 centre, float radius, float height = 2.5f) =>
        _items.Add((new Vector3(centre.X, 0f, centre.Z), radius, Vector2.Zero, 0f, height));

    public void Box(Vector3 centre, float width, float depth, float yawDegrees, float height = 2.5f) =>
        _items.Add((new Vector3(centre.X, 0f, centre.Z), 0f, new Vector2(width, depth) * 0.5f, Mathf.DegToRad(yawDegrees), height));

    public bool Overlaps(Vector3 point, float radius)
    {
        foreach (var b in _items)
        {
            float reach = radius + (b.Radius > 0f ? b.Radius : b.Half.Length());
            var d = new Vector2(point.X - b.Centre.X, point.Z - b.Centre.Z);
            if (d.LengthSquared() < reach * reach) return true;
        }
        return false;
    }

    public void BuildBodies(Node3D parent)
    {
        var body = new StaticBody3D { CollisionLayer = PhysicsLayers.World, CollisionMask = 0 };
        foreach (var b in _items)
        {
            Shape3D shape = b.Radius > 0f
                ? new CylinderShape3D { Radius = b.Radius, Height = b.Height }
                : new BoxShape3D { Size = new Vector3(b.Half.X * 2f, b.Height, b.Half.Y * 2f) };
            body.AddChild(new CollisionShape3D { Shape = shape, Position = b.Centre + Vector3.Up * b.Height * 0.5f, Rotation = new Vector3(0f, b.Yaw, 0f) });
        }
        parent.AddChild(body);
    }

    /// <summary>Bakes a navigation region over a square of the given half size minus all blockers.</summary>
    public NavigationRegion3D BuildNavigation(Node3D parent, float half)
    {
        const float cell = 0.25f;
        var mesh = new NavigationMesh
        {
            CellSize = cell,
            CellHeight = cell,
            AgentRadius = 0f, // footprints are inflated below
            AgentHeight = 2.25f,
            AgentMaxClimb = 0.25f,
            EdgeMaxError = 1.1f,
        };
        var source = new NavigationMeshSourceGeometryData3D();
        source.AddFaces(new[]
        {
            new Vector3(-half, 0f, -half), new Vector3(half, 0f, -half), new Vector3(half, 0f, half),
            new Vector3(-half, 0f, -half), new Vector3(half, 0f, half), new Vector3(-half, 0f, half),
        }, Transform3D.Identity);
        foreach (var b in _items)
        {
            var outline = new List<Vector3>();
            if (b.Radius > 0f)
            {
                for (int i = 0; i < 8; i++)
                {
                    float a = Mathf.Tau * i / 8f;
                    outline.Add(b.Centre + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * ((b.Radius + AgentRadius) * 1.06f));
                }
            }
            else
            {
                var basis = new Basis(Vector3.Up, b.Yaw);
                float x = b.Half.X + AgentRadius, z = b.Half.Y + AgentRadius;
                foreach (var corner in new[] { new Vector3(-x, 0f, -z), new Vector3(x, 0f, -z), new Vector3(x, 0f, z), new Vector3(-x, 0f, z) })
                    outline.Add(b.Centre + basis * corner);
            }
            source.AddProjectedObstruction(outline.ToArray(), -0.5f, 3f, true);
        }
        NavigationServer3D.BakeFromSourceGeometryData(mesh, source);
        // Recast reports the walkable surface one cell above the floor.
        var region = new NavigationRegion3D { NavigationMesh = mesh, Position = new Vector3(0f, -cell, 0f) };
        parent.AddChild(region);
        GD.Print($"[World] Navigation baked: {mesh.GetPolygonCount()} polygons, {_items.Count} blockers.");
        return region;
    }
}
