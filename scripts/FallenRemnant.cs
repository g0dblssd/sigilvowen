using Godot;

namespace Sigilwoven;

/// <summary>Short-lived corpse marker that a Necromancer can raise.</summary>
public partial class FallenRemnant : Node3D
{
    private float _lifetime = 9f;
    private MeshInstance3D? _sigil;
    private bool _consumed;

    public override void _Ready()
    {
        AddToGroup("fallen_remnants");
        _sigil = WorldMaterials.SigilDisc(0.75f, WorldMaterials.Sigil(new Color(0.15f, 1f, 0.3f, 0.75f), 1.3f, 0.2f, 12f, 0f), 0.07f);
        AddChild(_sigil);
        AddChild(SurfaceWorld.Motes(Vector3.Up * 0.15f, new Vector3(0.35f, 0.05f, 0.35f), new Color(0.3f, 1f, 0.4f), 10, 1.4f, 0.8f));
    }

    public override void _Process(double delta)
    {
        if (_consumed) return;
        float step = (float)delta;
        _lifetime -= step;
        _sigil?.RotateY(step * 2.2f);
        if (_lifetime <= 0f) QueueFree();
    }

    public void Resurrect(PlayerController target, float damageMultiplier = 1f)
    {
        if (_consumed || !IsInstanceValid(target)) return;
        _consumed = true;
        Node? scene = GetTree().CurrentScene;
        if (scene != null)
        {
            var risen = new Enemy();
            risen.Configure(42f, false, EnemyArchetype.Raider);
            risen.ApplyDifficulty(1f + (target.Progression.Level - 1) * 0.011f, damageMultiplier, 0f);
            risen.IsSummoned = true;
            scene.AddChild(risen);
            risen.GlobalPosition = GlobalPosition;
            risen.JoinAmbush(target);
            SkillVfx.SpawnImpact(scene, GlobalPosition + Vector3.Up * 0.5f, DamageElement.Poison, true);
        }
        QueueFree();
    }
}
