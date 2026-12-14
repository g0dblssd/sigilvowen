using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Combat-first ARPG HUD: resource globes, flask, hotbar, radar, target and boss frames.</summary>
public partial class GameHud : CanvasLayer
{
    private const int SlotCount = 10;
    private const float SlotSize = 50f;

    private readonly PlayerController _player;
    private readonly SkillCaster _caster;
    private readonly ActionSlot[] _slots = new ActionSlot[SlotCount];
    private readonly string[] _displayedSkillIds = new string[SlotCount];

    private EnemyBars _enemyBars = null!;
    private VitalGlobe _health = null!;
    private VitalGlobe _mana = null!;
    private ActionSlot _flask = null!;
    private ActionSlot _dodge = null!;
    private GaugeBar _experience = null!;
    private GaugeBar _poise = null!;
    private GaugeBar _bossBar = null!;
    private Label _bossName = null!;
    private Control _bossFrame = null!;
    private Control _targetFrame = null!;
    private GaugeBar _targetBar = null!;
    private Label _targetName = null!;
    private Label _combatMessage = null!;
    private Label _objective = null!;
    private PanelContainer _objectivePlate = null!;
    private PanelContainer _lootPanel = null!;
    private RichTextLabel _lootText = null!;
    private Button _pointsNotice = null!;
    private HBoxContainer _buffs = null!;
    private ColorRect _vignette = null!;
    private Label _fallen = null!;
    private Control _root = null!;
    private float _messageLeft;
    private string _buffSignature = "";
    private readonly Dictionary<string, Label> _buffTimers = new();
    private float _pulse;
    private Label _levelTitle = null!;
    private Label _levelRewards = null!;
    private VBoxContainer _levelBanner = null!;
    private Tween? _levelTween;

    public GameHud(PlayerController player, SkillCaster caster)
    {
        _player = player;
        _caster = caster;
        Layer = 8;
        ProcessMode = ProcessModeEnum.Always;
    }

    public override void _Ready()
    {
        _root = new Control { AnchorRight = 1f, AnchorBottom = 1f, MouseFilter = Control.MouseFilterEnum.Ignore };
        UiTheme.Apply(_root);
        AddChild(_root);

        BuildVignette();
        _enemyBars = new EnemyBars(_player);
        _root.AddChild(_enemyBars);
        BuildTopFrames();
        BuildRightColumn();
        BuildBottomBar();
        BuildCornerHints();
        BuildLevelBanner();
        _player.Progression.LeveledUp += ShowLevelUp;
        RefreshProgression();
    }

    public override void _ExitTree() => _player.Progression.LeveledUp -= ShowLevelUp;

    private void BuildLevelBanner()
    {
        _levelBanner = UiKit.Column(0);
        _levelBanner.AnchorRight = 1f;
        _levelBanner.AnchorTop = _levelBanner.AnchorBottom = 0.2f;
        _levelBanner.OffsetBottom = 110f;
        _levelBanner.Modulate = new Color(1f, 1f, 1f, 0f);
        _levelTitle = UiKit.Label("", 46, UiTheme.Gold, UiTheme.Heading, HorizontalAlignment.Center);
        _levelRewards = UiKit.Label("", 17, UiTheme.Text, UiTheme.Bold, HorizontalAlignment.Center);
        foreach (Label label in new[] { _levelTitle, _levelRewards })
        {
            label.AddThemeConstantOverride("outline_size", 9);
            label.AddThemeColorOverride("font_outline_color", new Color(0.08f, 0.04f, 0.01f, 0.95f));
        }
        _levelBanner.AddChild(_levelTitle);
        _levelBanner.AddChild(new UiDivider(18f, UiTheme.Gold));
        _levelBanner.AddChild(_levelRewards);
        _root.AddChild(_levelBanner);
    }

    private void ShowLevelUp(int level, string rewards)
    {
        _levelTitle.Text = $"LEVEL {level}";
        _levelRewards.Text = rewards;
        _levelTween?.Kill();
        _levelTween = _levelBanner.CreateTween();
        _levelTween.TweenProperty(_levelBanner, "modulate:a", 1f, 0.25f);
        _levelTween.TweenInterval(2.8f);
        _levelTween.TweenProperty(_levelBanner, "modulate:a", 0f, 0.8f);
    }

    public void ShowCombatMessage(string text)
    {
        if (_combatMessage == null) return;
        _combatMessage.Text = text;
        _messageLeft = 2.8f;
    }

    public void SetObjective(string text)
    {
        if (_objective != null) _objective.Text = text;
    }

    public void RefreshProgression()
    {
        if (_experience == null) return;
        PlayerProgression p = _player.Progression;
        bool paragon = p.Level >= PlayerProgression.MaxLevel;
        int current = paragon ? p.ParagonExperience : p.Experience;
        int needed = paragon ? p.ExperienceToNextParagon : p.ExperienceToNextLevel;
        _experience.Value = needed <= 0 ? 1f : (float)current / needed;
        _experience.Text = paragon
            ? $"PARAGON {p.ParagonLevel}   ·   {current} / {needed} XP"
            : $"{p.HeroClass.ToString().ToUpperInvariant()}   ·   LEVEL {p.Level}   ·   {current} / {needed} XP";
        int points = paragon ? p.ParagonPoints + p.PassivePoints : p.PassivePoints;
        _pointsNotice.Visible = p.PassivePoints > 0;
        _pointsNotice.Text = $"{points} PASSIVE POINT{(points == 1 ? "" : "S")}  [P]";
    }

    private static Control Anchored(float anchorX, float anchorY, float left, float top, float width, float height)
    {
        return new Control
        {
            AnchorLeft = anchorX, AnchorRight = anchorX, AnchorTop = anchorY, AnchorBottom = anchorY,
            OffsetLeft = left, OffsetRight = left + width, OffsetTop = top, OffsetBottom = top + height,
            MouseFilter = Control.MouseFilterEnum.Ignore,
        };
    }

    private static T Place<T>(Control parent, T control, float x, float y, float width, float height) where T : Control
    {
        control.Position = new Vector2(x, y);
        control.Size = new Vector2(width, height);
        parent.AddChild(control);
        return control;
    }

    private void BuildVignette()
    {
        var shader = new Shader { Code = "shader_type canvas_item; uniform float strength = 0.0; uniform vec4 tint : source_color = vec4(0.5,0.0,0.0,1.0); void fragment(){ float d = length((UV - 0.5) * vec2(1.25, 1.35)); COLOR = vec4(tint.rgb, smoothstep(0.35, 0.95, d) * strength); }" };
        _vignette = new ColorRect { AnchorRight = 1f, AnchorBottom = 1f, Material = new ShaderMaterial { Shader = shader }, MouseFilter = Control.MouseFilterEnum.Ignore };
        _root.AddChild(_vignette);
        _fallen = UiKit.Label("YOU HAVE FALLEN", 54, UiTheme.Warning, UiTheme.Heading, HorizontalAlignment.Center);
        _fallen.AnchorRight = 1f;
        _fallen.AnchorTop = 0.32f;
        _fallen.AnchorBottom = 0.32f;
        _fallen.OffsetBottom = 80f;
        _fallen.AddThemeConstantOverride("outline_size", 10);
        _fallen.AddThemeColorOverride("font_outline_color", Colors.Black);
        _fallen.Visible = false;
        _root.AddChild(_fallen);
    }

    private void BuildTopFrames()
    {
        var center = new CenterContainer { AnchorRight = 1f, OffsetTop = 8f, OffsetBottom = 46f, MouseFilter = Control.MouseFilterEnum.Ignore };
        _root.AddChild(center);
        StyleBoxFlat plate = UiTheme.Box(new Color(0.03f, 0.022f, 0.018f, 0.82f), new Color(UiTheme.Bronze, 0.7f), 1, 2, 5);
        plate.ContentMarginLeft = plate.ContentMarginRight = 28f;
        _objectivePlate = UiKit.Framed(plate);
        _objectivePlate.MouseFilter = Control.MouseFilterEnum.Ignore;
        center.AddChild(_objectivePlate);
        _objective = UiKit.Label("AWAKEN", 15, UiTheme.Gold, UiTheme.Heading, HorizontalAlignment.Center);
        _objectivePlate.AddChild(_objective);
        _objectivePlate.Draw += () =>
        {
            float mid = _objectivePlate.Size.Y * 0.5f;
            UiOrnaments.Diamond(_objectivePlate, new Vector2(12f, mid), 5f, UiTheme.Bronze);
            UiOrnaments.Diamond(_objectivePlate, new Vector2(_objectivePlate.Size.X - 12f, mid), 5f, UiTheme.Bronze);
        };

        _bossFrame = Anchored(0.5f, 0f, -300f, 56f, 600f, 52f);
        _root.AddChild(_bossFrame);
        _bossName = Place(_bossFrame, UiKit.Label("", 18, UiTheme.Gold, UiTheme.Heading, HorizontalAlignment.Center), 0f, 0f, 600f, 24f);
        _bossBar = Place(_bossFrame, new GaugeBar { Ornate = true, Marks = new[] { 0.33f, 0.66f } }, 0f, 29f, 600f, 18f);
        _bossFrame.Visible = false;

        _targetFrame = Anchored(0.5f, 0f, -170f, 56f, 340f, 46f);
        _root.AddChild(_targetFrame);
        _targetName = Place(_targetFrame, UiKit.Label("", 14, UiTheme.Text, UiTheme.Heading, HorizontalAlignment.Center), -60f, 0f, 460f, 20f);
        _targetBar = Place(_targetFrame, new GaugeBar { Ornate = true }, 0f, 25f, 340f, 14f);
        _targetBar.TextSize = 11;
        _targetFrame.Visible = false;
    }

    private void BuildRightColumn()
    {
        var map = new MinimapControl(_player) { AnchorLeft = 1f, AnchorRight = 1f, OffsetLeft = -206f, OffsetRight = -12f, OffsetTop = 8f, OffsetBottom = 202f };
        _root.AddChild(map);

        _lootPanel = UiKit.Framed(UiTheme.Box(new Color(0.03f, 0.024f, 0.02f, 0.86f), UiTheme.Faint, 1, 2, 9));
        _lootPanel.AnchorLeft = _lootPanel.AnchorRight = 1f;
        _lootPanel.GrowHorizontal = Control.GrowDirection.Begin;
        _lootPanel.OffsetLeft = -250f;
        _lootPanel.OffsetRight = -12f;
        _lootPanel.OffsetTop = 212f;
        _lootPanel.MouseFilter = Control.MouseFilterEnum.Ignore;
        _lootText = new RichTextLabel { BbcodeEnabled = true, FitContent = true, ScrollActive = false, AutowrapMode = TextServer.AutowrapMode.Off, CustomMinimumSize = new Vector2(220f, 0f), ClipContents = true, MouseFilter = Control.MouseFilterEnum.Ignore };
        _lootText.AddThemeFontSizeOverride("normal_font_size", 13);
        _lootPanel.AddChild(_lootText);
        _lootPanel.Visible = false;
        _root.AddChild(_lootPanel);

        _pointsNotice = UiKit.Button("", () => UiWindows.Toggle(UiWindows.Passives), 13, 34f);
        _pointsNotice.Position = new Vector2(14f, 14f);
        _pointsNotice.AddThemeColorOverride("font_color", UiTheme.Gold);
        _pointsNotice.Visible = false;
        _root.AddChild(_pointsNotice);
    }

    private void BuildBottomBar()
    {
        Control bar = Anchored(0.5f, 1f, -500f, -200f, 1000f, 200f);
        _root.AddChild(bar);

        StyleBoxFlat plateStyle = UiTheme.Box(new Color(0.045f, 0.034f, 0.026f, 0.95f), UiTheme.Bronze, 1, 3, 0);
        plateStyle.ShadowColor = new Color(0f, 0f, 0f, 0.6f);
        plateStyle.ShadowSize = 10;
        var plate = new Panel();
        plate.AddThemeStyleboxOverride("panel", plateStyle);
        Place(bar, plate, 150f, 115f, 700f, 79f);
        // The plate swallows clicks so that pressing between sockets does not walk the hero.
        plate.MouseFilter = Control.MouseFilterEnum.Stop;
        plate.Draw += () =>
        {
            var top = new Vector2(plate.Size.X * 0.5f, 0f);
            UiOrnaments.Diamond(plate, top, 9f, UiTheme.Bronze);
            UiOrnaments.Diamond(plate, top, 4f, new Color(0.1f, 0.06f, 0.04f));
            UiOrnaments.Grain(plate, new Rect2(Vector2.Zero, plate.Size).Grow(-1f), 0.2f);
        };

        _poise = Place(bar, new GaugeBar { Color = new Color(0.6f, 0.46f, 0.18f) }, 350f, 105f, 300f, 4f);

        const float flaskX = 174f;
        _flask = Place(bar, new ActionSlot { Kind = ActionSlot.SlotKind.Flask, Key = "Q", Accent = new Color(0.7f, 0.28f, 0.2f) }, flaskX, 122f, SlotSize, SlotSize);
        UiTooltip.Attach(_flask, () => UiTooltip.Card($"[b]Life Flask[/b]\n\nRestores 35% of maximum health over a few seconds.\nUses left: {_player.FlaskCharges / PlayerController.FlaskChargeCost}  ({_player.FlaskCharges}/{PlayerController.MaxFlaskCharges} charges)\n\n[color={UiKit.Hex(UiTheme.Muted)}]Slaying enemies refills it.[/color]", new Color(0.7f, 0.28f, 0.2f)));

        float x = flaskX + SlotSize + 8f;
        for (int i = 0; i < SlotCount; i++)
        {
            int index = i;
            var slot = Place(bar, new ActionSlot { Kind = ActionSlot.SlotKind.Skill, Key = SkillInfo.HotbarKeys[i] }, x + i * (SlotSize + 4f), 122f, SlotSize, SlotSize);
            UiTooltip.Attach(slot, () => BuildSkillTooltip(index));
            slot.GuiInput += @event =>
            {
                if (@event is InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left })
                {
                    _caster.SelectedSlot = index;
                    slot.AcceptEvent();
                }
            };
            _slots[i] = slot;
        }

        _dodge = Place(bar, new ActionSlot { Kind = ActionSlot.SlotKind.Dodge, Key = "SPACE", Accent = new Color(0.35f, 0.55f, 0.75f) }, x + SlotCount * (SlotSize + 4f) + 4f, 122f, SlotSize, SlotSize);
        UiTooltip.Attach(_dodge, () => UiTooltip.Card("[b]Evade[/b]\n\nDash toward the cursor, briefly invulnerable.", UiTheme.Arcane, 260f));

        _experience = Place(bar, new GaugeBar { Color = new Color(0.34f, 0.26f, 0.12f), TextSize = 12 }, 174f, 176f, 652f, 14f);

        _health = Place(bar, new VitalGlobe("LIFE", new Color(0.48f, 0.045f, 0.03f), new Color(0.11f, 0.008f, 0.008f)), 0f, 30f, 168f, 168f);
        _mana = Place(bar, new VitalGlobe("MANA", new Color(0.10f, 0.20f, 0.40f), new Color(0.012f, 0.025f, 0.085f)), 832f, 30f, 168f, 168f);

        var buffCenter = new CenterContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        Place(bar, buffCenter, 170f, 62f, 660f, 40f);
        _buffs = UiKit.Row(6);
        buffCenter.AddChild(_buffs);

        _combatMessage = Place(bar, UiKit.Label("", 17, UiTheme.Gold, UiTheme.Bold, HorizontalAlignment.Center), 100f, 34f, 800f, 24f);
        _combatMessage.AddThemeConstantOverride("outline_size", 6);
        _combatMessage.AddThemeColorOverride("font_outline_color", new Color(0f, 0f, 0f, 0.9f));
    }

    private void BuildCornerHints()
    {
        var menu = UiKit.Column(4);
        menu.AnchorLeft = menu.AnchorRight = 1f;
        menu.AnchorTop = menu.AnchorBottom = 1f;
        menu.OffsetLeft = -130f;
        menu.OffsetRight = -8f;
        menu.OffsetBottom = -8f;
        menu.OffsetTop = -200f;
        menu.Alignment = BoxContainer.AlignmentMode.End;
        _root.AddChild(menu);
        AddMenuButton(menu, "I", "INVENTORY", () => UiWindows.Toggle(UiWindows.Inventory));
        AddMenuButton(menu, "L", "LINKS", () => UiWindows.Toggle(UiWindows.Links));
        AddMenuButton(menu, "P", "PASSIVES", () => UiWindows.Toggle(UiWindows.Passives));
        AddMenuButton(menu, "D", "VAULT", () => UiWindows.Toggle(UiWindows.Vault));
        AddMenuButton(menu, "ESC", "MENU", () => PauseMenuUI.Instance?.Open());

        var hints = new Control { AnchorTop = 1f, AnchorBottom = 1f, OffsetLeft = 10f, OffsetRight = 134f, OffsetTop = -118f, OffsetBottom = -8f, MouseFilter = Control.MouseFilterEnum.Ignore };
        _root.AddChild(hints);
        (string Key, string Text)[] rows = { ("LMB", "Move / hit"), ("RMB", "Attack here"), ("F", "Pick up"), ("E", "Speak"), ("1-V", "Skills") };
        hints.Draw += () =>
        {
            for (int i = 0; i < rows.Length; i++)
            {
                float y = i * 22f;
                hints.DrawRect(new Rect2(0f, y, 38f, 18f), new Color(0.04f, 0.03f, 0.024f, 0.85f));
                hints.DrawRect(new Rect2(0f, y, 38f, 18f), new Color(UiTheme.Bronze, 0.7f), false, 1f);
                hints.DrawString(UiTheme.Bold, new Vector2(0f, y + 14f), rows[i].Key, HorizontalAlignment.Center, 38f, 12, UiTheme.Gold);
                UiOrnaments.Text(hints, UiTheme.Body, new Vector2(46f, y + 14f), rows[i].Text, 14, UiTheme.Text);
            }
        };
    }

    private static void AddMenuButton(Container parent, string key, string text, System.Action pressed)
    {
        Button button = UiKit.Button(text, pressed, 12, 30f);
        button.Alignment = HorizontalAlignment.Left;
        foreach (string state in new[] { "normal", "hover", "pressed" })
        {
            var style = (StyleBoxFlat)UiTheme.Get().GetStylebox(state, "Button").Duplicate();
            style.ContentMarginTop = style.ContentMarginBottom = 3f;
            button.AddThemeStyleboxOverride(state, style);
        }
        button.Draw += () =>
        {
            int size = key.Length > 1 ? 10 : 13;
            var rect = new Rect2(button.Size.X - 32f, 6f, 26f, button.Size.Y - 12f);
            button.DrawRect(rect, new Color(0f, 0f, 0f, 0.6f));
            button.DrawString(UiTheme.Bold, new Vector2(rect.Position.X, rect.Position.Y + rect.Size.Y * 0.5f + size * 0.36f), key, HorizontalAlignment.Center, rect.Size.X, size, UiTheme.Gold);
        };
        parent.AddChild(button);
    }

    private Control? BuildSkillTooltip(int index)
    {
        if (index >= _caster.Slots.Count) return null;
        SkillCaster.Slot slot = _caster.Slots[index];
        bool unlocked = _player.Progression.IsSkillUnlocked(slot.Skill.Id);
        string footer = unlocked
            ? $"[color={UiKit.Hex(UiTheme.Muted)}]Press {SkillInfo.HotbarKeys[index]} to cast at the cursor. Re-socket links with L.[/color]"
            : $"[color={UiKit.Hex(UiTheme.Bad)}]Unlocks at level {_player.Progression.GetSkillRequiredLevel(slot.Skill.Id)}.[/color]";
        return UiTooltip.Card(SkillInfo.Tooltip(slot.Skill, slot.Links, _player, footer), SkillInfo.ElementColor(slot.Skill.DamageElement));
    }

    public override void _Process(double delta)
    {
        float step = (float)delta;
        _root.Visible = UiWindows.GameActive;
        if (!_root.Visible) return;

        _health.SetValue(_player.Health, _player.MaxHealth, step);
        _mana.SetValue(_player.Mana, _player.MaxMana, step);

        _flask.Count = $"{_player.FlaskCharges / PlayerController.FlaskChargeCost}";
        _flask.Fill = (float)_player.FlaskCharges / PlayerController.MaxFlaskCharges;
        _flask.Tick(step);
        _dodge.Cooldown = _player.DodgeCooldownRemaining;
        _dodge.Tick(step);
        RefreshSkills(step);

        _poise.Value = _player.PoiseFraction;
        _poise.Visible = _player.PoiseFraction < 0.995f;
        _poise.Tick(step);
        _experience.Tick(step);

        _messageLeft = Mathf.Max(0f, _messageLeft - step);
        _combatMessage.Modulate = new Color(1f, 1f, 1f, Mathf.Clamp(_messageLeft / 0.6f, 0f, 1f));

        RefreshBuffs();
        RefreshTargets(step);
        RefreshLoot();

        _pulse += step;
        float fraction = _player.MaxHealth <= 0f ? 0f : _player.Health / _player.MaxHealth;
        float danger = _player.Health <= 0f ? 0.95f : fraction < 0.35f ? (0.35f - fraction) * 2f * (0.8f + 0.2f * Mathf.Sin(_pulse * 5f)) : 0f;
        ((ShaderMaterial)_vignette.Material).SetShaderParameter("strength", danger);
        _fallen.Visible = _player.Health <= 0f;
    }

    private void RefreshSkills(float step)
    {
        for (int i = 0; i < SlotCount && i < _caster.Slots.Count; i++)
        {
            SkillData skill = _caster.Slots[i].Skill;
            ActionSlot slot = _slots[i];
            if (_displayedSkillIds[i] != skill.Id)
            {
                _displayedSkillIds[i] = skill.Id;
                slot.Icon = SkillIconCatalog.Get(skill.Id);
                slot.Accent = SkillInfo.ElementColor(skill.DamageElement).Darkened(0.3f);
            }
            slot.Locked = _player.Progression.IsSkillUnlocked(skill.Id) ? "" : $"Lv {_player.Progression.GetSkillRequiredLevel(skill.Id)}";
            slot.Cooldown = _caster.GetCooldownRemaining(i);
            slot.NoResource = _player.Mana + 0.001f < skill.ManaCost;
            slot.Selected = i == _caster.SelectedSlot;
            slot.Links = _caster.Slots[i].Links.Count;
            slot.Tick(step);
        }
    }

    private void RefreshBuffs()
    {
        var active = new List<(string Id, string Name, float Left, Color Color, string Icon, string Help)>();
        if (_player.FrenzyLeft > 0f) active.Add(("frenzy", "FRENZY", _player.FrenzyLeft, UiTheme.Warning, "war_cry", "Attacks are faster and deal more damage."));
        if (_player.EchoLeft > 0f) active.Add(("echo", "ECHO", _player.EchoLeft, new Color(0.75f, 0.6f, 1f), "arcane_echo", "Cooldowns recover much faster."));
        if (_player.HasteLeft > 0f) active.Add(("haste", "HASTE", _player.HasteLeft, UiTheme.Arcane, "haste_aura", "Moving faster."));
        if (_player.StoneSkinLeft > 0f) active.Add(("stone", "WARD", _player.StoneSkinLeft, UiTheme.Gold, "stone_skin", "Damage taken is greatly reduced."));
        if (_player.FrostArmorLeft > 0f) active.Add(("frost", "FROST", _player.FrostArmorLeft, new Color(0.55f, 0.85f, 1f), "frost_armor", "Damage taken is reduced."));
        if (_player.StunLeft > 0f) active.Add(("stun", "STUNNED", _player.StunLeft, UiTheme.Warning, "", "You cannot act."));
        if (_player.RitualLockLeft > 0f) active.Add(("ritual", "BINDING", _player.RitualLockLeft, new Color(0.75f, 0.55f, 1f), "", "The totem is binding your path. You cannot act yet."));

        string signature = string.Join(",", active.ConvertAll(buff => buff.Id));
        if (signature != _buffSignature)
        {
            _buffSignature = signature;
            UiKit.Clear(_buffs);
            _buffTimers.Clear();
            foreach (var buff in active)
            {
                PanelContainer chip = UiKit.Framed(UiTheme.Box(new Color(0.035f, 0.028f, 0.022f, 0.92f), buff.Color, 1, 2, 4));
                var row = UiKit.Row(6);
                chip.AddChild(row);
                if (buff.Icon.Length > 0) row.AddChild(UiKit.Icon(SkillIconCatalog.Get(buff.Icon), new Vector2(26f, 26f)));
                row.AddChild(UiKit.Label(buff.Name, 12, buff.Color, UiTheme.Heading));
                Label timer = UiKit.Label("", 14, UiTheme.Text, UiTheme.Bold);
                timer.CustomMinimumSize = new Vector2(20f, 0f);
                row.AddChild(timer);
                _buffTimers[buff.Id] = timer;
                string help = $"[b]{buff.Name}[/b]\n{buff.Help}";
                Color color = buff.Color;
                UiTooltip.Attach(chip, () => UiTooltip.Card(help, color, 220f));
                _buffs.AddChild(chip);
            }
        }
        foreach (var buff in active)
        {
            if (_buffTimers.TryGetValue(buff.Id, out Label? timer)) timer.Text = $"{Mathf.CeilToInt(buff.Left)}s";
        }
    }

    private void RefreshTargets(float step)
    {
        Enemy? boss = null;
        foreach (Node node in GetTree().GetNodesInGroup("enemies"))
        {
            if (node is not Enemy enemy || !IsInstanceValid(enemy) || enemy.IsTrainingDummy || enemy.Health <= 0f) continue;
            if (enemy.Archetype == EnemyArchetype.Guardian) boss = enemy;
        }

        _bossFrame.Visible = boss != null;
        if (boss != null)
        {
            _bossName.Text = boss.BossPhase > 1 ? $"{boss.DisplayTitle}   ·   PHASE {new string('I', boss.BossPhase)}" : boss.DisplayTitle;
            _bossBar.Value = boss.MaxHp <= 0f ? 0f : boss.Health / boss.MaxHp;
            _bossBar.Text = $"{Mathf.CeilToInt(boss.Health)} / {Mathf.CeilToInt(boss.MaxHp)}";
            _bossBar.Tick(step);
        }

        Enemy? target = _enemyBars.Hovered ?? _player.AttackTarget;
        if (target != null && (!IsInstanceValid(target) || target.Archetype == EnemyArchetype.Guardian)) target = null;
        _targetFrame.Visible = target != null;
        _targetFrame.OffsetTop = boss != null ? 116f : 56f;
        _targetFrame.OffsetBottom = _targetFrame.OffsetTop + 46f;
        if (target == null) return;
        _targetName.Text = target.DisplayTitle;
        _targetName.AddThemeColorOverride("font_color", target.IsElite ? UiTheme.Gold : UiTheme.Text);
        _targetBar.Color = target.IsElite ? new Color(0.78f, 0.36f, 0.06f) : new Color(0.66f, 0.10f, 0.08f);
        _targetBar.Value = target.MaxHp <= 0f ? 0f : target.Health / target.MaxHp;
        _targetBar.Text = $"{Mathf.CeilToInt(target.Health)} / {Mathf.CeilToInt(target.MaxHp)}";
        _targetBar.Tick(step);
    }

    private void RefreshLoot()
    {
        var drops = new List<(LootDrop Drop, float Distance)>();
        foreach (Node node in GetTree().GetNodesInGroup("loot"))
        {
            if (node is not LootDrop drop || !IsInstanceValid(drop) || !drop.Visible) continue;
            float distance = drop.GlobalPosition.DistanceTo(_player.GlobalPosition);
            if (distance <= 16f) drops.Add((drop, distance));
        }
        _lootPanel.Visible = drops.Count > 0;
        if (drops.Count == 0) return;
        drops.Sort((left, right) => left.Distance.CompareTo(right.Distance));
        string text = $"[color={UiKit.Hex(UiTheme.Muted)}]NEARBY RELICS   [F] pick up[/color]";
        int count = Mathf.Min(4, drops.Count);
        for (int i = 0; i < count; i++)
        {
            ItemData item = drops[i].Drop.Item;
            text += $"\n[color={UiKit.Hex(item.RarityColor)}]◆ {item.Name}[/color]  [color={UiKit.Hex(UiTheme.Muted)}]{drops[i].Distance:0}m[/color]";
        }
        if (drops.Count > count) text += $"\n[color={UiKit.Hex(UiTheme.Muted)}]+{drops.Count - count} more[/color]";
        if (_lootText.Text != text)
        {
            _lootText.Text = text;
            _lootPanel.ResetSize();
        }
    }
}
