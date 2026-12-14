using Godot;

namespace Sigilwoven;

/// <summary>Model-agnostic damage flash: tints every mesh under a node with a short-lived overlay.</summary>
public static class HitFlash
{
    private const string SerialKey = "hit_flash_serial";

    public static void Play(Node3D? root, Color color, float duration = 0.1f)
    {
        if (root == null || !GodotObject.IsInstanceValid(root) || !root.IsInsideTree()) return;
        var overlay = new StandardMaterial3D
        {
            AlbedoColor = new Color(color.R, color.G, color.B, 0.55f),
            Transparency = BaseMaterial3D.TransparencyEnum.Alpha,
            ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded,
        };
        int serial = root.HasMeta(SerialKey) ? root.GetMeta(SerialKey).AsInt32() + 1 : 1;
        root.SetMeta(SerialKey, serial);
        Apply(root, overlay);
        root.GetTree().CreateTimer(duration).Timeout += () =>
        {
            if (GodotObject.IsInstanceValid(root) && root.GetMeta(SerialKey).AsInt32() == serial) Apply(root, null);
        };
    }

    private static void Apply(Node node, Material? overlay)
    {
        if (node is MeshInstance3D mesh) mesh.MaterialOverlay = overlay;
        foreach (Node child in node.GetChildren()) Apply(child, overlay);
    }
}
