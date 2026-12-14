using Godot;

namespace Sigilwoven;

/// <summary>Readable delayed elite death explosion that rewards moving after a kill.</summary>
public partial class EliteDeathHazard : Node3D
{
    private float _radius;
    private float _delay;
    private float _damage;
    private float _elapsed;
    private bool _resolved;

    public void Configure(float radius, float delay, float damage)
    {
        _radius = radius;
        _delay = delay;
        _damage = damage;
    }

    public override void _Ready()
    {
        DangerTelegraph.SpawnCircle(this, GlobalPosition, _radius, _delay, new Color(1f, 0.1f, 0.01f));
        AddChild(new OmniLight3D { LightColor = new Color(1f, 0.12f, 0.02f), LightEnergy = 2.5f, OmniRange = _radius * 1.8f, Position = Vector3.Up * 0.4f });
    }

    public override void _Process(double delta)
    {
        _elapsed += (float)delta;
        if (!_resolved && _elapsed >= _delay)
        {
            _resolved = true;
            foreach (Node node in GetTree().GetNodesInGroup("player"))
            {
                if (node is PlayerController player && IsInstanceValid(player) && player.GlobalPosition.DistanceTo(GlobalPosition) <= _radius)
                    player.TakeDamage(_damage, "MOLTEN DEATH", DamageElement.Fire, 55f);
            }
            Node? scene = GetTree().CurrentScene;
            if (scene != null) SkillVfx.SpawnImpact(scene, GlobalPosition + Vector3.Up * 0.25f, DamageElement.Fire, true);
            GetTree().CreateTimer(0.22f).Timeout += QueueFree;
        }
    }
}
