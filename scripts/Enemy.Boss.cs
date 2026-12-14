using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Three-phase Sigil Guardian: slam, falling sigils and called-in oathbound.</summary>
public partial class Enemy
{
    private float _slamCooldown = 4f;
    private float _sigilCooldown = 5f;
    private float _bossCastLeft;
    private readonly List<Enemy> _oathbound = new();

    public int BossPhase { get; private set; } = 1;
    public event System.Action<Enemy, int>? BossPhaseChanged;

    private void UpdateBoss(PlayerController player, float step)
    {
        _bossCastLeft = Mathf.Max(0f, _bossCastLeft - step);
        _slamCooldown -= step;
        _sigilCooldown -= step;
        int phase = _hp <= MaxHp * 0.33f ? 3 : _hp <= MaxHp * 0.66f ? 2 : 1;
        if (phase > BossPhase)
        {
            EnterBossPhase(player, phase);
            return;
        }
        float distance = GlobalPosition.DistanceTo(player.GlobalPosition);
        if (_slamCooldown <= 0f && distance <= 6f && _meleeWindup <= 0f && _rangedWindup <= 0f)
        {
            _slamCooldown = 8f - BossPhase;
            _bossCastLeft = 1.2f;
            SpawnHazard(GlobalPosition, 4.8f, 1.2f, 42f, "SIGIL SLAM", DamageElement.Physical);
            _model?.Play("Attack", 0.3f, restart: true); // contact lands with the slam
        }
        if (BossPhase >= 2 && _sigilCooldown <= 0f)
        {
            _sigilCooldown = BossPhase == 2 ? 6f : 4.5f;
            float spin = GD.Randf() * Mathf.Tau;
            SpawnHazard(player.GlobalPosition, 2.1f, 1.25f, 28f, "FALLING SIGIL", DamageElement.Lightning);
            for (int i = 0; i < 2; i++)
            {
                float angle = spin + Mathf.Pi * i;
                SpawnHazard(player.GlobalPosition + new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * 4.2f, 2.1f, 1.25f, 28f, "FALLING SIGIL", DamageElement.Lightning);
            }
        }
    }

    private void EnterBossPhase(PlayerController player, int phase)
    {
        BossPhase = phase;
        _bossCastLeft = 1.4f;
        _meleeWindup = _rangedWindup = 0f;
        _stunTimer = 0f;
        _stunImmunity = 2f;
        _model?.Play("Cast", 0.55f, restart: true);
        SpawnHazard(GlobalPosition, 5.5f, 1.4f, 24f, "OATH SHOCKWAVE", DamageElement.Lightning);
        EnemyArchetype[] adds = phase == 2
            ? new[] { EnemyArchetype.Ghoul, EnemyArchetype.Ghoul, EnemyArchetype.Ghoul }
            : new[] { EnemyArchetype.Leaper, EnemyArchetype.Leaper, EnemyArchetype.SkeletonArcher, EnemyArchetype.SkeletonArcher };
        for (int i = 0; i < adds.Length; i++)
        {
            var add = new Enemy();
            add.Configure(80f, false, adds[i]);
            add.ApplyDifficulty(_difficultyHealthMultiplier, _difficultyDamageMultiplier, 0f);
            add.IsSummoned = true;
            GetParent().AddChild(add);
            float angle = Mathf.Tau * i / adds.Length;
            add.GlobalPosition = PlayerController.ClampToArena(GlobalPosition + new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * 5f);
            add.JoinAmbush(player);
            _oathbound.Add(add);
        }
        player.ShowCombatMessage(phase == 2 ? "THE GUARDIAN CALLS ITS OATHBOUND" : "THE GUARDIAN IS ENRAGED");
        BossPhaseChanged?.Invoke(this, phase);
    }

    private void SpawnHazard(Vector3 position, float radius, float delay, float damage, string source, DamageElement element)
    {
        Node? scene = GetTree().CurrentScene;
        if (scene == null) return;
        var hazard = new EliteDeathHazard();
        hazard.Configure(radius, delay, damage * _difficultyDamageMultiplier, source, element);
        scene.AddChild(hazard);
        hazard.GlobalPosition = new Vector3(position.X, 0f, position.Z);
    }

    private void DismissOathbound()
    {
        foreach (Enemy add in _oathbound)
        {
            if (!IsInstanceValid(add) || !add.IsAlive || add.IsQueuedForDeletion()) continue;
            add.RemoveFromGroup("enemies");
            add.QueueFree();
        }
        _oathbound.Clear();
    }

    private void ResetBoss()
    {
        if (_archetype != EnemyArchetype.Guardian) return;
        BossPhase = 1;
        _bossCastLeft = 0f;
        _slamCooldown = 4f;
        _sigilCooldown = 5f;
        DismissOathbound();
    }
}
