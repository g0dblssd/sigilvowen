using Godot;

namespace Sigilwoven;

public partial class Minion : CharacterBody3D
{
    private SkillData? _skill;
    private ResolvedCast? _resolved;
    private Node3D? _followTarget;
    private float _attackCooldown;
    private float _lifeLeft;

    private const float Speed = 5f;
    private const float AttackRange = 2.6f;
    private const float AggroRange = 16f;

    public string SkillId => _skill?.Id ?? "";

    public void Configure(SkillData skill, ResolvedCast resolved, Node3D followTarget)
    {
        _skill = skill;
        _resolved = resolved;
        _followTarget = followTarget;
        _lifeLeft = 22f * resolved.DurationMultiplier;
    }

    public override void _Ready()
    {
        AddToGroup("minions");
        CollisionLayer = PhysicsLayers.Ally;
        CollisionMask = PhysicsLayers.World | PhysicsLayers.Enemy;

        BuildVisual();

        var col = new CollisionShape3D { Shape = new CapsuleShape3D { Radius = 0.4f, Height = 1.4f } };
        col.Position = new Vector3(0, 0.9f, 0);
        AddChild(col);
    }

    public override void _PhysicsProcess(double delta)
    {
        _lifeLeft -= (float)delta;
        if (_lifeLeft <= 0f)
        {
            QueueFree();
            return;
        }
        if (_followTarget == null || _skill == null || _resolved == null)
        {
            return;
        }

        // Never let a summon be left behind across the map.
        if (GlobalPosition.DistanceTo(_followTarget.GlobalPosition) > 22f)
        {
            GlobalPosition = _followTarget.GlobalPosition + new Vector3(1.6f, 0.2f, 1.6f);
        }
        var target = FindNearestEnemy();
        Vector3 moveDir;
        if (target != null)
        {
            float dist = GlobalPosition.DistanceTo(target.GlobalPosition);
            if (dist > AttackRange)
            {
                moveDir = (target.GlobalPosition - GlobalPosition);
                moveDir.Y = 0f;
                moveDir = moveDir.Normalized();
            }
            else
            {
                moveDir = Vector3.Zero;
                _attackCooldown -= (float)delta;
                if (_attackCooldown <= 0f)
                {
                    _attackCooldown = 1.0f;
                    Strike(target);
                    PlayStrike();
                }
            }
        }
        else
        {
            float distOwner = GlobalPosition.DistanceTo(_followTarget.GlobalPosition);
            if (distOwner > 3f)
            {
                moveDir = (_followTarget.GlobalPosition - GlobalPosition);
                moveDir.Y = 0f;
                moveDir = moveDir.Normalized();
            }
            else
            {
                moveDir = Vector3.Zero;
            }
        }

        Vector3 vel = Velocity;
        vel.X = moveDir.X * Speed;
        vel.Z = moveDir.Z * Speed;
        vel.Y -= 20f * (float)delta;
        if (GlobalPosition.Y < 0f)
        {
            GlobalPosition = new Vector3(GlobalPosition.X, 0f, GlobalPosition.Z);
            vel.Y = 0f;
        }
        Velocity = vel;
        MoveAndSlide();
        AnimateVisual((float)delta, moveDir, target);
    }

    private Enemy? FindNearestEnemy()
    {
        var tree = GetTree();
        if (tree == null)
        {
            return null;
        }
        Enemy? best = null;
        Enemy? dummy = null;
        float bestDist = AggroRange;
        foreach (var n in tree.GetNodesInGroup("enemies"))
        {
            if (n is Enemy e && IsInstanceValid(e) && e.IsAlive && !e.IsQueuedForDeletion())
            {
                if (e.IsTrainingDummy)
                {
                    // Practise only when the dummy is close; it is not worth crossing the map for.
                    if (GlobalPosition.DistanceTo(e.GlobalPosition) < 9f) dummy = e;
                    continue;
                }
                float d = GlobalPosition.DistanceTo(e.GlobalPosition);
                if (d < bestDist)
                {
                    bestDist = d;
                    best = e;
                }
            }
        }
        return best ?? dummy;
    }

    private void Strike(Enemy enemy)
    {
        if (_resolved == null)
        {
            return;
        }
        // Lightning-form strike: lightning damage + 50% stun handled in TakeDamage.
        enemy.TakeDamage(_resolved.Damage, _resolved.Element, _resolved);
        Node? scene = GetTree().CurrentScene;
        if (scene != null)
        {
            SkillVfx.SpawnProjectileImpact(scene, _skill?.Id ?? "summon", enemy.GlobalPosition + Vector3.Up, _resolved);
        }
    }
}
