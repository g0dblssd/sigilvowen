using Godot;

namespace Sigilwoven;

public partial class PlayerController : CharacterBody3D
{
    private const float Speed = 6f;
    private const float Gravity = 20f;
    private const float DodgeSpeed = 17f;
    private const float DodgeDuration = 0.32f;
    private const float DodgeInvulnerability = 0.24f;
    private const float DodgeCooldown = 1.05f;
    private const float MaxPoise = 100f;

    private Node3D? _camPivot;
    private Camera3D? _camera;
    public SkillCaster? Caster { get; private set; }
    public PlayerProgression Progression { get; } = new();
    public PlayerInventory Inventory { get; } = new();
    private LinkMenuUI? _menu;
    private PassiveTreeUI? _passiveTree;
    private GameHud? _hud;
    private bool _isDead;
    private bool _preGameLocked = true;
    private Vector3? _moveTarget;
    private float _stunLeft;
    private float _ritualLockLeft;
    private float _invulnerableLeft;
    private float _hasteLeft;
    private float _stoneSkinLeft;
    private float _frostArmorLeft;
    private float _flaskCooldownLeft;
    private float _flaskHealLeft;
    private float _flaskHealPerSecond;
    private float _dodgeTimeLeft;
    private float _dodgeCooldownLeft;
    private Vector3 _dodgeDirection = Vector3.Forward;
    private float _poise = MaxPoise;
    private float _poiseRegenDelay;
    private float _cameraImpulseLeft;
    private float _cameraImpulseStrength;
    private int _hitStopSerial;
    private float _frenzyLeft;
    private float _echoLeft;

    public const float BaseMaxHealth = 150f;
    public const float BaseMaxMana = 100f;
    public float MaxHealth => BaseMaxHealth + Progression.HealthBonus + Inventory.HealthBonus;
    public float MaxMana => BaseMaxMana + Progression.ManaBonus + Inventory.ManaBonus;
    public float Health { get; private set; } = BaseMaxHealth;
    public float Mana { get; private set; } = BaseMaxMana;
    public const int MaxFlaskCharges = 30;
    public const int FlaskChargeCost = 10;
    public int FlaskCharges { get; private set; } = MaxFlaskCharges;
    public bool CanUseFlask => FlaskCharges >= FlaskChargeCost && _flaskCooldownLeft <= 0f && Health > 0f && Health < MaxHealth;

    public float DamageMultiplier => (_frenzyLeft > 0f ? 1.2f : 1f) * Progression.DamageMultiplier * (1f + Inventory.DamagePercent / 100f);
    public float AttackIntervalMultiplier => _frenzyLeft > 0f ? 0.65f : 1f;
    public float CooldownRate => _echoLeft > 0f ? 1.6f : 1f;
    public float CooldownMultiplier => Progression.CooldownMultiplier * (1f - Inventory.CooldownReduction / 100f);
    public float CriticalChance => Inventory.CriticalChance;
    public float CriticalDamage => Inventory.CriticalDamage;
    public float Armor => Inventory.Armor;
    public float ElementalPenetration => Inventory.ElementalPenetration;
    public float Poise => _poise;
    public bool IsDodging => _dodgeTimeLeft > 0f;
    public bool IsBirthLocked => _stunLeft > 0f;
    public bool IsControlLocked => _ritualLockLeft > 0f;
    // Read-only timers for the HUD.
    public float HasteLeft => _hasteLeft;
    public float FrenzyLeft => _frenzyLeft;
    public float EchoLeft => _echoLeft;
    public float StoneSkinLeft => _stoneSkinLeft;
    public float FrostArmorLeft => _frostArmorLeft;
    public float StunLeft => _stunLeft;
    public float RitualLockLeft => _ritualLockLeft;
    public float PoiseFraction => _poise / MaxPoise;
    public bool IsPreGame => _preGameLocked;
    public bool IsDead => _isDead;
    public bool IsGameplayInputLocked => _preGameLocked || _isDead || IsControlLocked || _stunLeft > 0f || UiWindows.AnyOpen;

    public override void _Ready()
    {
        AddToGroup("player");
        CollisionLayer = PhysicsLayers.Player;
        CollisionMask = PhysicsLayers.World | PhysicsLayers.Enemy;
        AddChild(Progression);
        AddChild(Inventory);
        Inventory.Changed += OnEquipmentChanged;
        Health = MaxHealth;
        Mana = MaxMana;
        Progression.Changed += UpdateProgressionHud;
        Progression.LeveledUp += OnLeveledUp;

        BuildHeroVisual();

        var col = new CollisionShape3D { Shape = new CapsuleShape3D { Radius = 0.4f, Height = 1.6f } };
        col.Position = new Vector3(0, 1f, 0);
        AddChild(col);

        _camPivot = new Node3D();
        _camPivot.Position = new Vector3(0, 1.6f, 0);
        AddChild(_camPivot);

        _camera = new Camera3D();
        _camera.Current = true;
        _camera.Fov = 52f;
        // Top-level prevents the camera from inheriting the hero's facing rotation.
        _camera.TopLevel = true;
        _camPivot.AddChild(_camera);
        UpdateFixedCamera();

        Caster = new SkillCaster();
        AddChild(Caster);
        Caster.Setup(this);

        _menu = new LinkMenuUI();
        AddChild(_menu);
        _menu.Setup(Caster, Progression);

        _passiveTree = new PassiveTreeUI();
        _passiveTree.Setup(Progression);
        AddChild(_passiveTree);

        AddChild(new InventoryUI(Inventory));

        _hud = new GameHud(this, Caster);
        AddChild(_hud);
        UpdateProgressionHud();
        UpdateHud();

        try
        {
            Input.MouseMode = Input.MouseModeEnum.Visible;
        }
        catch
        {
        }
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (IsGameplayInputLocked)
        {
            return;
        }
        if (@event is InputEventMouseButton wheel && wheel.Pressed && wheel.ButtonIndex is MouseButton.WheelUp or MouseButton.WheelDown)
        {
            _zoom = Mathf.Clamp(_zoom + (wheel.ButtonIndex == MouseButton.WheelUp ? -0.06f : 0.06f), 0.6f, 1f);
            GetViewport().SetInputAsHandled();
            return;
        }
        if (@event is InputEventMouseButton mouse && mouse.ButtonIndex == MouseButton.Left && mouse.Pressed)
        {
            HandleLeftPress();
            GetViewport().SetInputAsHandled();
            return;
        }
        if (@event is InputEventMouseButton primary && primary.ButtonIndex == MouseButton.Right && primary.Pressed && Caster != null)
        {
            _moveTarget = null;
            PerformPrimary(GetCombatAim());
            GetViewport().SetInputAsHandled();
            return;
        }
        if (@event is InputEventKey key && key.Pressed && !key.Echo && Caster != null)
        {
            if (key.Keycode == Key.Space)
            {
                PressDodge();
                GetViewport().SetInputAsHandled();
                return;
            }
            if (key.Keycode == Key.F)
            {
                TryPickupNearbyLoot();
                GetViewport().SetInputAsHandled();
                return;
            }
            if (key.Keycode == Key.Q)
            {
                TryUseLifeFlask();
                GetViewport().SetInputAsHandled();
                return;
            }
            int slot = key.Keycode switch
            {
                Key.Key1 => 0,
                Key.Key2 => 1,
                Key.Key3 => 2,
                Key.Key4 => 3,
                Key.Key5 => 4,
                Key.Key6 => 5,
                Key.Z => 6,
                Key.X => 7,
                Key.C => 8,
                Key.V => 9,
                _ => -1,
            };
            if (slot >= 0 && !IsGameplayInputLocked)
            {
                PressSkill(slot, key.Keycode);
                GetViewport().SetInputAsHandled();
            }
        }
    }

    public override void _Process(double delta)
    {
        float step = (float)delta;
        _stunLeft = Mathf.Max(0f, _stunLeft - step);
        _frenzyLeft = Mathf.Max(0f, _frenzyLeft - step);
        _echoLeft = Mathf.Max(0f, _echoLeft - step);
        _ritualLockLeft = Mathf.Max(0f, _ritualLockLeft - (float)delta);
        _invulnerableLeft = Mathf.Max(0f, _invulnerableLeft - step);
        _hasteLeft = Mathf.Max(0f, _hasteLeft - step);
        _stoneSkinLeft = Mathf.Max(0f, _stoneSkinLeft - step);
        _frostArmorLeft = Mathf.Max(0f, _frostArmorLeft - step);
        _flaskCooldownLeft = Mathf.Max(0f, _flaskCooldownLeft - step);
        _actionAnimationLeft = Mathf.Max(0f, _actionAnimationLeft - step);
        _cameraImpulseLeft = Mathf.Max(0f, _cameraImpulseLeft - step);
        if (_cameraImpulseLeft <= 0f) _cameraImpulseStrength = 0f;
        _dodgeTimeLeft = Mathf.Max(0f, _dodgeTimeLeft - step);
        _dodgeCooldownLeft = Mathf.Max(0f, _dodgeCooldownLeft - step);
        _poiseRegenDelay = Mathf.Max(0f, _poiseRegenDelay - step);
        if (_poiseRegenDelay <= 0f && _poise < MaxPoise)
        {
            _poise = Mathf.Min(MaxPoise, _poise + 24f * step);
        }
        if (_flaskHealLeft > 0f && !_isDead)
        {
            float healingStep = Mathf.Min(step, _flaskHealLeft);
            Health = Mathf.Min(MaxHealth, Health + _flaskHealPerSecond * healingStep);
            _flaskHealLeft -= healingStep;
        }
        Mana = Mathf.Min(MaxMana, Mana + 5f * step);
        UpdateHud();
    }

    public override void _PhysicsProcess(double delta)
    {
        // ARPG movement: a ground click gives the hero a destination.
        Vector3 worldDir = Vector3.Zero;
        // Modal windows and interactive UI fully suspend click-to-move.
        // Hovering the HUD stops new orders but lets the current walk finish.
        bool inputBlocked = (IsGameplayInputLocked || IsPointerOverBlockingUi()) && !IsDodging;
        if (IsGameplayInputLocked && !IsDodging)
        {
            _moveTarget = null;
        }
        UpdateCombatInput((float)delta, inputBlocked);
        // Enemies never pin a dodging hero in place.
        CollisionMask = IsDodging ? PhysicsLayers.World : PhysicsLayers.World | PhysicsLayers.Enemy;
        if (IsDodging)
        {
            worldDir = _dodgeDirection;
            _moveTarget = null;
        }
        else if (_moveTarget.HasValue && _attackRootLeft <= 0f)
        {
            worldDir = _moveTarget.Value - GlobalPosition;
            worldDir.Y = 0f;
            if (worldDir.Length() < 0.2f)
            {
                _moveTarget = null;
                worldDir = Vector3.Zero;
            }
            else
            {
                worldDir = worldDir.Normalized();
            }
        }

        Vector3 vel = Velocity;
        float speed = IsDodging ? DodgeSpeed : Speed * (_hasteLeft > 0f ? 1.35f : 1f);
        vel.X = worldDir.X * speed;
        vel.Z = worldDir.Z * speed;
        vel.Y -= Gravity * (float)delta;
        Velocity = vel;
        MoveAndSlide();
        if (GlobalPosition.Y < 0f)
        {
            GlobalPosition = new Vector3(GlobalPosition.X, 0f, GlobalPosition.Z);
        }

        // Face movement direction.
        if (worldDir.Length() > 0.1f)
        {
            Face(worldDir);
        }

        UpdateFixedCamera();
        AnimateHero((float)delta, worldDir.LengthSquared() > 0.01f);

    }

    public void ConfirmClassSelection(HeroClass heroClass)
    {
        Progression.ChooseClassForRun(heroClass);
        Inventory.SetActiveClass(heroClass);
        Caster?.ConfigureClass(heroClass);
        RebuildHeroVisual();
        Health = MaxHealth;
        Mana = MaxMana;
        _preGameLocked = false;
        Progression.UnlockLink(ClassLoadouts.StarterLink(heroClass));
        _hud?.RefreshProgression();
        ShowCombatMessage($"{heroClass.ToString().ToUpperInvariant()} PATH BOUND");
    }

    private bool IsPointerOverBlockingUi()
    {
        Control? hovered = GetViewport().GuiGetHoveredControl();
        return hovered != null && hovered.MouseFilter != Control.MouseFilterEnum.Ignore;
    }

    public void BeginBirth(float seconds)
    {
        _stunLeft = 0f;
        _ritualLockLeft = seconds;
        _moveTarget = null;
        if (_visualRoot == null)
        {
            return;
        }
        _visualRoot.Scale = _visualBaseScale * 0.05f;
        var tween = CreateTween();
        tween.SetTrans(Tween.TransitionType.Cubic);
        tween.SetEase(Tween.EaseType.Out);
        tween.TweenProperty(_visualRoot, "scale", _visualBaseScale, seconds);
    }

    // Mouse wheel zoom; 1 is the widest the old fixed camera ever showed.
    private float _zoom = 0.8f;

    private void UpdateFixedCamera()
    {
        if (_camera == null)
        {
            return;
        }
        // A constant world-space angle, independent of the player's Rotation.
        Vector3 impulse = _cameraImpulseLeft > 0f && GameSettings.ScreenShake
            ? new Vector3((float)GD.RandRange(-_cameraImpulseStrength, _cameraImpulseStrength), (float)GD.RandRange(-_cameraImpulseStrength * 0.35f, _cameraImpulseStrength * 0.35f), (float)GD.RandRange(-_cameraImpulseStrength, _cameraImpulseStrength))
            : Vector3.Zero;
        _camera.GlobalPosition = GlobalPosition + new Vector3(0f, 17.6f, 14f) * _zoom + impulse;
        _camera.LookAt(GlobalPosition + new Vector3(0f, 0.6f, 0f), Vector3.Up);
    }

    public bool TrySpendMana(float amount)
    {
        if (Mana + 0.001f < amount)
        {
            ShowCombatMessage("NOT ENOUGH MANA");
            return false;
        }
        Mana -= amount;
        return true;
    }

    public void RestoreMana(float amount)
    {
        Mana = Mathf.Min(MaxMana, Mana + amount);
        ShowCombatMessage($"AETHER +{(int)amount}");
    }

    public void RechargeFlask(int charges)
    {
        if (charges <= 0)
        {
            return;
        }
        FlaskCharges = Mathf.Min(MaxFlaskCharges, FlaskCharges + charges);
    }

    private void TryPickupNearbyLoot()
    {
        LootDrop? nearest = null;
        float nearestDistance = 3.6f;
        foreach (Node node in GetTree().GetNodesInGroup("loot"))
        {
            if (node is not LootDrop drop || !IsInstanceValid(drop))
            {
                continue;
            }
            if (!Inventory.ShouldShow(drop.Item))
            {
                continue;
            }
            float distance = GlobalPosition.DistanceTo(drop.GlobalPosition);
            if (distance < nearestDistance)
            {
                nearest = drop;
                nearestDistance = distance;
            }
        }
        if (nearest == null)
        {
            ShowCombatMessage("NO LOOT IN REACH");
            return;
        }
        nearest.Collect(this);
    }

    private void OnEquipmentChanged()
    {
        Health = Mathf.Min(Health, MaxHealth);
        Mana = Mathf.Min(Mana, MaxMana);
        ShowCombatMessage(Inventory.BuildEquipmentSummary());
    }

    private void TryUseLifeFlask()
    {
        if (!CanUseFlask)
        {
            ShowCombatMessage(Health >= MaxHealth ? "LIFE ALREADY FULL" : FlaskCharges < FlaskChargeCost ? "LIFE FLASK HAS NO CHARGES" : "LIFE FLASK RECHARGING");
            return;
        }
        FlaskCharges -= FlaskChargeCost;
        _flaskCooldownLeft = 0.65f;
        Health = Mathf.Min(MaxHealth, Health + MaxHealth * 0.22f);
        _flaskHealLeft = 2.5f;
        _flaskHealPerSecond = MaxHealth * 0.13f / _flaskHealLeft;
        ShowCombatMessage("LIFE FLASK — RESTORING 35% HEALTH");
        FlashBody(new Color(1f, 0.16f, 0.22f));
    }

    private void TryDodge()
    {
        if (_dodgeCooldownLeft > 0f || IsDodging || IsGameplayInputLocked)
        {
            if (_dodgeCooldownLeft > 0f) ShowCombatMessage($"DODGE RECHARGING {_dodgeCooldownLeft:0.0}s");
            return;
        }
        Vector3 direction = GetAimPoint() - GlobalPosition;
        direction.Y = 0f;
        if (direction.LengthSquared() < 0.1f)
        {
            direction = Forward;
        }
        _dodgeDirection = direction.Normalized();
        _dodgeTimeLeft = DodgeDuration;
        _dodgeCooldownLeft = DodgeCooldown;
        _invulnerableLeft = Mathf.Max(_invulnerableLeft, DodgeInvulnerability);
        _moveTarget = null;
        _attackRootLeft = 0f;
        _attackTarget = null;
        Face(_dodgeDirection);
        _actionAnimationLeft = DodgeDuration + 0.2f;
        _heroModel?.Play("Roll", 0.533f / (DodgeDuration + 0.2f), restart: true, blend: 0.05f);
        Node? scene = GetTree().CurrentScene;
        if (scene != null)
        {
            SkillVfx.SpawnDashTrail(scene, GlobalPosition, GlobalPosition + _dodgeDirection * 3.2f, DamageElement.Physical, false);
        }
        ShowCombatMessage("EVADE — INVULNERABLE");
    }

    public void TakeDamage(float amount, string source = "Enemy", DamageElement element = DamageElement.Physical, float poiseDamage = 20f)
    {
        if (_invulnerableLeft > 0f || Health <= 0f || float.IsNaN(amount) || float.IsInfinity(amount))
        {
            if (IsDodging) ShowCombatMessage("EVADED");
            return;
        }
        amount = Mathf.Max(0f, amount);
        float defenseMultiplier = element == DamageElement.Physical
            ? 1f - Mathf.Min(0.7f, Armor / (Armor + 250f))
            : 1f - GetResistance(element) / 100f;
        float buffMultiplier = _stoneSkinLeft > 0f ? 0.55f : (_frostArmorLeft > 0f ? 0.75f : 1f);
        float finalDamage = amount * defenseMultiplier * buffMultiplier;
        Health = Mathf.Max(0f, Health - finalDamage);
        _poise = Mathf.Max(0f, _poise - Mathf.Max(0f, poiseDamage));
        _poiseRegenDelay = 2f;
        string defense = element == DamageElement.Physical ? $"ARMOR {Armor:0}" : $"{element.ToString().ToUpperInvariant()} RES {GetResistance(element):0}%";
        ShowCombatMessage($"{source}: -{(int)finalDamage} HP  •  {defense}");
        TriggerHitFeedback(0.16f, false);
        FlashBody(new Color(1f, 0.08f, 0.08f));
        if (_poise <= 0f && Health > 0f)
        {
            _poise = MaxPoise;
            _stunLeft = Mathf.Max(_stunLeft, 0.62f);
            _moveTarget = null;
            ShowCombatMessage("POISE BROKEN — STAGGERED");
        }
        if (Health <= 0f)
        {
            BeginDeath();
        }
    }

    private float GetResistance(DamageElement element)
    {
        return element switch
        {
            DamageElement.Fire => Inventory.FireResistance,
            DamageElement.Cold => Inventory.ColdResistance,
            DamageElement.Lightning => Inventory.LightningResistance,
            DamageElement.Poison => Inventory.PoisonResistance,
            _ => 0f,
        };
    }

    public void TriggerHitFeedback(float strength, bool hitStop)
    {
        _cameraImpulseStrength = Mathf.Max(_cameraImpulseStrength, strength);
        _cameraImpulseLeft = Mathf.Max(_cameraImpulseLeft, hitStop ? 0.12f : 0.08f);
        if (!hitStop) return;
        int serial = ++_hitStopSerial;
        Engine.TimeScale = 0.16;
        SceneTreeTimer timer = GetTree().CreateTimer(0.045, true, false, true);
        timer.Timeout += () =>
        {
            if (serial == _hitStopSerial) Engine.TimeScale = 1.0;
        };
    }

    public void ActivateBuff(string skillId, float duration)
    {
        switch (skillId)
        {
            case "haste_aura": _hasteLeft = Mathf.Max(_hasteLeft, duration); break;
            case "arcane_echo": _echoLeft = Mathf.Max(_echoLeft, duration); break;
            case "war_cry": _frenzyLeft = Mathf.Max(_frenzyLeft, duration); break;
            case "smoke_bomb":
                _hasteLeft = Mathf.Max(_hasteLeft, duration);
                _invulnerableLeft = Mathf.Max(_invulnerableLeft, 1.2f);
                break;
            case "stone_skin":
            case "consecrated_ground": _stoneSkinLeft = Mathf.Max(_stoneSkinLeft, duration); break;
            case "frost_armor": _frostArmorLeft = Mathf.Max(_frostArmorLeft, duration); break;
        }
        ShowCombatMessage($"{skillId.Replace('_', ' ').ToUpper()} {duration:0}s");
    }

    public void DashTo(Vector3 destination)
    {
        PlayAction("Attack", 0.55f);
        Face(destination - GlobalPosition);
        GlobalPosition = ClampToArena(destination);
        _moveTarget = null;
        _attackTarget = null;
        FlashBody(new Color(1f, 0.35f, 0.08f));
    }

    public void ShowCombatMessage(string text)
    {
        _hud?.ShowCombatMessage(text);
    }

    public void SetObjectiveStatus(string text)
    {
        _hud?.SetObjective(text);
    }

    private void UpdateProgressionHud()
    {
        _hud?.RefreshProgression();
    }

    private void BeginDeath()
    {
        if (_isDead) return;
        _isDead = true;
        _moveTarget = null;
        _flaskHealLeft = 0f;
        ClearCombatIntent();
        _heroModel?.Play("Death", restart: true);
        // The hunters lose the trail instead of camping the totem.
        foreach (Node node in GetTree().GetNodesInGroup("enemies"))
        {
            if (node is Enemy enemy) enemy.ResetAggro();
        }
        int experienceLost = Progression.ApplyDeathPenalty();
        ShowCombatMessage(experienceLost > 0 ? $"FALLEN — LOST {experienceLost} XP" : "FALLEN — THE TOTEM CALLS YOU BACK");
        GetTree().CreateTimer(1.45f).Timeout += RespawnAtTotem;
    }

    private void RespawnAtTotem()
    {
        Health = MaxHealth;
        Mana = MaxMana;
        FlaskCharges = MaxFlaskCharges;
        _flaskHealLeft = 0f;
        _poise = MaxPoise;
        _dodgeTimeLeft = 0f;
        _dodgeCooldownLeft = 0f;
        GlobalPosition = new Vector3(0f, 0.2f, 0f);
        _moveTarget = null;
        _invulnerableLeft = 2.5f;
        _isDead = false;
        _actionAnimationLeft = 0f;
        _heroModel?.Play("Idle", restart: true);
        ShowCombatMessage("REBORN AT THE TOTEM — BRIEF WARD");
        FlashBody(new Color(0.2f, 0.85f, 1f));
    }

    private void OnLeveledUp(int level, string rewards)
    {
        if (!_isDead)
        {
            Health = MaxHealth;
            Mana = MaxMana;
        }
        ShowCombatMessage(rewards.Length > 0 ? $"LEVEL {level}  •  {rewards}" : $"LEVEL {level}");
        Node? scene = GetTree().CurrentScene;
        if (scene != null) SkillVfx.SpawnCastRing(scene, GlobalPosition, DamageElement.Lightning, 2.4f);
    }

    private void UpdateHud()
    {
        // GameHud reads live values every frame; retained as a stable update hook.
    }

    public string GetCombatStatus()
    {
        string ritualState = IsControlLocked ? $"  •  RITUAL {Mathf.Ceil(_ritualLockLeft)}s" : "";
        string birthState = IsBirthLocked ? $"  •  STUN {Mathf.Ceil(_stunLeft)}s" : "";
        string buffState = (_frenzyLeft > 0f ? $"  •  FRENZY {Mathf.Ceil(_frenzyLeft)}s" : "") + (_echoLeft > 0f ? $"  •  ECHO {Mathf.Ceil(_echoLeft)}s" : "");
        string defenseState = $"  •  ARM {Armor:0}  •  POISE {_poise:0}/{MaxPoise:0}  •  CRIT {CriticalChance:0.#}%";
        string dodgeState = IsDodging ? "  •  DODGING" : _dodgeCooldownLeft > 0f ? $"  •  DODGE {_dodgeCooldownLeft:0.0}s" : "  •  DODGE READY";
        return (Caster?.GetSelectedName() ?? "-") + ritualState + birthState + buffState + defenseState + dodgeState;
    }

    private Vector3 GetAimPoint()
    {
        if (_camera == null)
        {
            return GlobalPosition + new Vector3(0, 0, -5f);
        }
        Vector2 mouse = GetViewport().GetMousePosition();
        Vector3 origin = _camera.ProjectRayOrigin(mouse);
        Vector3 dir = _camera.ProjectRayNormal(mouse);
        if (Mathf.Abs(dir.Y) < 0.0001f)
        {
            return GlobalPosition + -GlobalTransform.Basis.Z * 5f;
        }
        float t = -origin.Y / dir.Y;
        if (t < 0f || t > 200f)
        {
            return origin + dir * 10f;
        }
        return origin + dir * t;
    }
}
