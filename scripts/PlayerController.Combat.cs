using Godot;

namespace Sigilwoven;

/// <summary>
/// Moment-to-moment combat input: click-to-attack, hold-to-repeat, a short input buffer,
/// attack commitment and aim snapping onto the enemy under the cursor.
/// </summary>
public partial class PlayerController
{
    private const float BufferWindow = 0.35f;
    private const float HoldRepeatDelay = 0.25f;
    private const float RangedEngageDistance = 9f;
    private const float ArenaLimit = 62.5f;

    private Enemy? _attackTarget;
    private LootDrop? _lootTarget;
    private bool _leftPressConsumed;
    private float _attackRootLeft;
    private int _bufferedSlot = -1;
    private float _bufferedSlotLeft;
    private float _bufferedDodgeLeft;
    private int _heldSlot = -1;
    private Key _heldSlotKey = Key.None;
    private float _heldSlotTime;

    public Enemy? AttackTarget => IsLive(_attackTarget) ? _attackTarget : null;
    public Enemy? HoveredEnemy => IsInsideTree() ? PickEnemyAtCursor() : null;
    public float DodgeCooldownRemaining => _dodgeCooldownLeft;

    private static bool IsLive(Enemy? enemy) => enemy != null && IsInstanceValid(enemy) && enemy.IsAlive && !enemy.IsQueuedForDeletion();

    /// <summary>Model forward is +Z, matching the movement facing below.</summary>
    private Vector3 Forward => GlobalTransform.Basis.Z.Normalized();

    public void Face(Vector3 direction)
    {
        direction.Y = 0f;
        if (direction.LengthSquared() < 0.001f) return;
        Rotation = new Vector3(0f, Mathf.Atan2(direction.X, direction.Z), 0f);
    }

    public static Vector3 ClampToArena(Vector3 point) => new(Mathf.Clamp(point.X, -ArenaLimit, ArenaLimit), point.Y, Mathf.Clamp(point.Z, -ArenaLimit, ArenaLimit));

    /// <summary>Ground point under the cursor, snapped to an enemy when the cursor is on its body.</summary>
    private Vector3 GetCombatAim()
    {
        Enemy? hovered = PickEnemyAtCursor();
        return hovered == null ? GetAimPoint() : new Vector3(hovered.GlobalPosition.X, 0f, hovered.GlobalPosition.Z);
    }

    // Picking is done in screen space: a ground-plane ray lands well behind a tall body.
    private Enemy? PickEnemyAtCursor()
    {
        if (_camera == null) return null;
        Vector2 mouse = GetViewport().GetMousePosition();
        Enemy? best = null;
        float bestScore = 1f;
        foreach (Node node in GetTree().GetNodesInGroup("enemies"))
        {
            if (node is not Enemy enemy || !IsLive(enemy)) continue;
            Vector3 feet = enemy.GlobalPosition;
            if (_camera.IsPositionBehind(feet)) continue;
            Vector2 bottom = _camera.UnprojectPosition(feet);
            Vector2 top = _camera.UnprojectPosition(feet + Vector3.Up * enemy.BodyHeight);
            float radius = Mathf.Max(18f, bottom.DistanceTo(_camera.UnprojectPosition(feet + Vector3.Right * 0.85f)));
            float score = mouse.DistanceTo(Geometry2D.GetClosestPointToSegment(mouse, bottom, top)) / radius;
            if (score < bestScore)
            {
                bestScore = score;
                best = enemy;
            }
        }
        return best;
    }

    private LootDrop? PickLootAtCursor()
    {
        if (_camera == null) return null;
        Vector2 mouse = GetViewport().GetMousePosition();
        LootDrop? best = null;
        float bestDistance = 36f;
        foreach (Node node in GetTree().GetNodesInGroup("loot"))
        {
            if (node is not LootDrop drop || !IsInstanceValid(drop) || !drop.Visible) continue;
            foreach (float height in new[] { 0.3f, 1.35f })
            {
                float distance = mouse.DistanceTo(_camera.UnprojectPosition(drop.GlobalPosition + Vector3.Up * height));
                if (distance < bestDistance)
                {
                    bestDistance = distance;
                    best = drop;
                }
            }
        }
        return best;
    }

    private void HandleLeftPress()
    {
        _attackTarget = null;
        _lootTarget = null;
        if (Input.IsKeyPressed(Key.Shift))
        {
            _leftPressConsumed = true;
            _moveTarget = null;
            PerformPrimary(GetCombatAim());
            return;
        }
        _attackTarget = PickEnemyAtCursor();
        if (_attackTarget == null) _lootTarget = PickLootAtCursor();
        _leftPressConsumed = _attackTarget != null || _lootTarget != null;
        _moveTarget = _leftPressConsumed ? null : GetAimPoint();
    }

    private bool PerformPrimary(Vector3 aim)
    {
        if (Caster == null || IsDodging || !Caster.TryPrimaryAttack(aim)) return false;
        _attackRootLeft = Progression.HeroClass is HeroClass.Berserker or HeroClass.Templar ? 0.26f : 0.18f;
        return true;
    }

    private void PressSkill(int slot, Key key)
    {
        if (Caster == null || slot >= Caster.Slots.Count) return;
        _heldSlot = slot;
        _heldSlotKey = key;
        _heldSlotTime = 0f;
        float remaining = Caster.GetCooldownRemaining(slot);
        if (remaining > 0f && remaining <= BufferWindow)
        {
            _bufferedSlot = slot;
            _bufferedSlotLeft = BufferWindow;
            return;
        }
        CastSlot(slot);
    }

    private void CastSlot(int slot)
    {
        if (Caster == null) return;
        SkillData skill = Caster.Slots[slot].Skill;
        // Dashes go where the cursor is; attacks snap onto the hovered enemy.
        Vector3 aim = skill.Type == SkillType.Movement ? GetAimPoint() : GetCombatAim();
        if (skill.Type is SkillType.Projectile or SkillType.AreaAttack) Face(aim - GlobalPosition);
        Caster.SelectAndCast(slot, aim);
    }

    private void PressDodge()
    {
        if (_dodgeCooldownLeft > 0f && _dodgeCooldownLeft <= BufferWindow)
        {
            _bufferedDodgeLeft = BufferWindow;
            return;
        }
        TryDodge();
    }

    private void ClearCombatIntent()
    {
        _attackTarget = null;
        _lootTarget = null;
        _bufferedSlot = -1;
        _bufferedDodgeLeft = 0f;
        _heldSlot = -1;
    }

    /// <summary>Runs before movement; may steer <c>_moveTarget</c> towards an attack or loot target.</summary>
    private void UpdateCombatInput(float step, bool inputBlocked)
    {
        _attackRootLeft = Mathf.Max(0f, _attackRootLeft - step);
        _bufferedSlotLeft -= step;
        _bufferedDodgeLeft -= step;
        if (IsGameplayInputLocked || Caster == null)
        {
            if (!IsDodging && _stunLeft <= 0f) ClearCombatIntent();
            return;
        }
        if (_bufferedDodgeLeft > 0f && _dodgeCooldownLeft <= 0f)
        {
            _bufferedDodgeLeft = 0f;
            TryDodge();
        }
        UpdateSkillRepeat(step);
        if (IsDodging || inputBlocked) return;

        if (Input.IsMouseButtonPressed(MouseButton.Right))
        {
            _moveTarget = null;
            _attackTarget = null;
            PerformPrimary(GetCombatAim());
            return;
        }

        bool leftHeld = Input.IsMouseButtonPressed(MouseButton.Left);
        if (leftHeld && _leftPressConsumed && Input.IsKeyPressed(Key.Shift))
        {
            PerformPrimary(GetCombatAim());
            return;
        }
        if (leftHeld && !_leftPressConsumed) _moveTarget = GetAimPoint();

        if (_attackTarget != null)
        {
            if (!IsLive(_attackTarget)) _attackTarget = leftHeld ? PickEnemyAtCursor() : null;
            if (_attackTarget == null) { _moveTarget = null; return; }
            Vector3 toTarget = _attackTarget.GlobalPosition - GlobalPosition;
            toTarget.Y = 0f;
            float reach = Caster.HasRangedPrimary ? RangedEngageDistance : Caster.MeleeReach - 0.25f;
            if (toTarget.Length() > reach)
            {
                _moveTarget = _attackTarget.GlobalPosition;
                return;
            }
            _moveTarget = null;
            Face(toTarget);
            // A single click lands one blow; holding the button keeps swinging.
            if (PerformPrimary(new Vector3(_attackTarget.GlobalPosition.X, 0f, _attackTarget.GlobalPosition.Z)) && !leftHeld) _attackTarget = null;
        }
        else if (_lootTarget != null)
        {
            if (!IsInstanceValid(_lootTarget) || _lootTarget.IsQueuedForDeletion()) { _lootTarget = null; return; }
            if (GlobalPosition.DistanceTo(_lootTarget.GlobalPosition) > 1.6f)
            {
                _moveTarget = _lootTarget.GlobalPosition;
                return;
            }
            _lootTarget.Collect(this);
            _lootTarget = null;
            _moveTarget = null;
        }
    }

    private void UpdateSkillRepeat(float step)
    {
        if (Caster == null) return;
        if (_bufferedSlot >= 0)
        {
            if (_bufferedSlotLeft <= 0f) _bufferedSlot = -1;
            else if (Caster.GetCooldownRemaining(_bufferedSlot) <= 0f)
            {
                int slot = _bufferedSlot;
                _bufferedSlot = -1;
                CastSlot(slot);
            }
        }
        if (_heldSlot < 0 || _heldSlot >= Caster.Slots.Count) return;
        if (!Input.IsKeyPressed(_heldSlotKey))
        {
            _heldSlot = -1;
            return;
        }
        _heldSlotTime += step;
        SkillData skill = Caster.Slots[_heldSlot].Skill;
        // Repeats stay silent: they only fire when the cast would actually succeed.
        if (_heldSlotTime >= HoldRepeatDelay && skill.Type is SkillType.Projectile or SkillType.AreaAttack
            && Caster.GetCooldownRemaining(_heldSlot) <= 0f && Mana >= skill.ManaCost && Progression.IsSkillUnlocked(skill.Id))
        {
            CastSlot(_heldSlot);
        }
    }
}
