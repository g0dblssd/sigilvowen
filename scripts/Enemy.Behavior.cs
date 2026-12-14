using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Leashing, crowd separation and knockback.</summary>
public partial class Enemy
{
    private const float LeashDistance = 32f;

    private Vector3 _home;
    private bool _homeSet;
    private bool _returningHome;
    private Vector3 _knockback;
    private float _stunImmunity;
    private static readonly List<Enemy> Crowd = new();
    private static ulong _crowdFrame = ulong.MaxValue;

    /// <summary>Surface hunters give up and walk home when the hero outruns them.</summary>
    public bool Leashes { get; set; }
    /// <summary>Raised or called-in adds: no loot, no corpse, little experience.</summary>
    public bool IsSummoned { get; set; }
    public bool IsAlive => _hp > 0f;
    public float BodyHeight => _bodyBaseY * 2f;

    /// <summary>Drops the current target, heals and sends the enemy back where it started.</summary>
    public void ResetAggro()
    {
        if (_isTrainingDummy || _hp <= 0f) return;
        if (IsSummoned)
        {
            RemoveFromGroup("enemies");
            QueueFree();
            return;
        }
        if (_encounterTarget == null && _hp >= MaxHp) return;
        _encounterTarget = null;
        _queuedMeleeTarget = null;
        _queuedRangedTarget = null;
        _meleeWindup = _rangedWindup = _leapWindup = _leapTravel = _ritualWindup = 0f;
        _ritualRemnant = null;
        _burnTimer = _poisonTimer = _chillTimer = _chillSlow = 0f;
        ClearStatusFx(ref _burnFx);
        ClearStatusFx(ref _poisonFx);
        ClearStatusFx(ref _chillFx);
        _hp = MaxHp;
        _poise = _poiseMax;
        _awarenessTimer = 3.5f;
        _returningHome = _homeSet;
        ResetBoss();
        UpdateHealthLabel();
    }

    public void Knockback(Vector3 direction, float strength)
    {
        if (_isTrainingDummy || _hp <= 0f || _archetype == EnemyArchetype.Guardian) return;
        if (_archetype is EnemyArchetype.Brute or EnemyArchetype.Shieldbearer || IsElite) strength *= 0.45f;
        direction.Y = 0f;
        _knockback = direction.Normalized() * strength;
    }

    private Vector3 UpdateHoming()
    {
        if (!_homeSet)
        {
            // Packs are positioned after their members enter the tree, so home is read on the first tick.
            _home = GlobalPosition;
            _homeSet = true;
        }
        if (Leashes && _encounterTarget != null && IsInstanceValid(_encounterTarget)
            && GlobalPosition.DistanceTo(_home) > LeashDistance && GlobalPosition.DistanceTo(_encounterTarget.GlobalPosition) > 14f)
        {
            ResetAggro();
        }
        if (_encounterTarget != null) _returningHome = false;
        if (!_returningHome) return Vector3.Zero;
        Vector3 toHome = _home - GlobalPosition;
        toHome.Y = 0f;
        if (toHome.Length() < 0.6f)
        {
            _returningHome = false;
            return Vector3.Zero;
        }
        LookAt(GlobalPosition + toHome, Vector3.Up, true);
        return toHome.Normalized() * GetMoveSpeed() * 1.4f;
    }

    // Enemies do not collide with each other, so without this a pack collapses into one body.
    private Vector3 SeparationVelocity()
    {
        if (_isTrainingDummy || _encounterTarget == null) return Vector3.Zero;
        ulong frame = Engine.GetPhysicsFrames();
        if (frame != _crowdFrame)
        {
            _crowdFrame = frame;
            Crowd.Clear();
            foreach (Node node in GetTree().GetNodesInGroup("enemies"))
            {
                if (node is Enemy enemy && !enemy._isTrainingDummy) Crowd.Add(enemy);
            }
        }
        Vector3 push = Vector3.Zero;
        Vector3 here = GlobalPosition;
        float radius = _archetype == EnemyArchetype.Guardian ? 1.2f : 0.55f;
        foreach (Enemy other in Crowd)
        {
            if (other == this || !IsInstanceValid(other) || other.IsQueuedForDeletion() || other._hp <= 0f) continue;
            Vector3 apart = here - other.GlobalPosition;
            apart.Y = 0f;
            float minimum = radius + (other._archetype == EnemyArchetype.Guardian ? 1.2f : 0.55f);
            float squared = apart.LengthSquared();
            if (squared >= minimum * minimum) continue;
            if (squared < 0.0001f) apart = new Vector3(GD.Randf() - 0.5f, 0f, GD.Randf() - 0.5f);
            push += apart.Normalized() * (minimum - Mathf.Sqrt(squared));
        }
        return (push * 3.5f).LimitLength(2.6f);
    }
}
