using Godot;

namespace Sigilwoven;

/// <summary>Visual ground mesh: flat where walkable, rising into cliffs north and falling away south.</summary>
public static class TerrainBuilder
{
    public static MeshInstance3D Build()
    {
        const float step = 1.5f;
        int cells = Mathf.RoundToInt(WorldLayout.MapHalf * 2f / step);
        var vertices = new Vector3[(cells + 1) * (cells + 1)];
        var normals = new Vector3[vertices.Length];
        var indices = new int[cells * cells * 6];
        for (int z = 0; z <= cells; z++)
        for (int x = 0; x <= cells; x++)
        {
            float wx = x * step - WorldLayout.MapHalf, wz = z * step - WorldLayout.MapHalf;
            int i = z * (cells + 1) + x;
            vertices[i] = new Vector3(wx, WorldLayout.Height(wx, wz), wz);
            float dx = WorldLayout.Height(wx + 0.5f, wz) - WorldLayout.Height(wx - 0.5f, wz);
            float dz = WorldLayout.Height(wx, wz + 0.5f) - WorldLayout.Height(wx, wz - 0.5f);
            normals[i] = new Vector3(-dx, 1f, -dz).Normalized();
        }
        int n = 0;
        for (int z = 0; z < cells; z++)
        for (int x = 0; x < cells; x++)
        {
            int i = z * (cells + 1) + x, below = i + cells + 1;
            indices[n++] = i; indices[n++] = i + 1; indices[n++] = below;
            indices[n++] = i + 1; indices[n++] = below + 1; indices[n++] = below;
        }
        var arrays = new Godot.Collections.Array();
        arrays.Resize((int)Mesh.ArrayType.Max);
        arrays[(int)Mesh.ArrayType.Vertex] = vertices;
        arrays[(int)Mesh.ArrayType.Normal] = normals;
        arrays[(int)Mesh.ArrayType.Index] = indices;
        var mesh = new ArrayMesh();
        mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays);
        return new MeshInstance3D { Mesh = mesh, MaterialOverride = Material() };
    }

    private static ShaderMaterial Material()
    {
        var material = new ShaderMaterial { Shader = WorldMaterials.Shader("terrain") };
        var (a, b, tint) = WorldLayout.PaintMaps(384);
        material.SetShaderParameter("splat_a", a);
        material.SetShaderParameter("splat_b", b);
        material.SetShaderParameter("tint_map", tint);
        material.SetShaderParameter("map_half", WorldLayout.MapHalf);
        foreach (string layer in new[] { "grass", "dirt", "mud", "ash", "rock" })
        {
            material.SetShaderParameter($"{layer}_a", WorldMaterials.Ground(layer));
            material.SetShaderParameter($"{layer}_n", WorldMaterials.GroundNormal(layer));
        }
        material.SetShaderParameter("flag_a", WorldMaterials.Ground("flagstone"));
        material.SetShaderParameter("flag_n", WorldMaterials.GroundNormal("flagstone"));
        material.SetShaderParameter("path_a", GD.Load<Texture2D>("res://assets/textures/pbr/graveyard-cobblestone-albedo.jpg"));
        material.SetShaderParameter("path_n", GD.Load<Texture2D>("res://assets/textures/pbr/graveyard-cobblestone-normal.jpg"));
        material.SetShaderParameter("ash_cracks", GD.Load<Texture2D>("res://assets/textures/world/ash-cracks.png"));
        material.SetShaderParameter("noise_tex", WorldMaterials.Noise);
        return material;
    }
}
