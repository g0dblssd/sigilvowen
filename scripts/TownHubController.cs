using System;
using Godot;

namespace Sigilwoven;

/// <summary>Small functional sanctuary hub: guide, class-biased merchant and dust casino.</summary>
public partial class TownHubController : Node3D, IGameWindow
{
    private enum Service { None, Guide, Merchant, Casino }
    private PlayerController? _player;
    private Node3D? _world;
    private CanvasLayer? _layer;
    private UiWindow? _window;
    private VBoxContainer? _content;
    private Label? _prompt;
    private Service _nearest;
    private readonly ItemData[] _stock = new ItemData[3];

    public void Setup(PlayerController player, Node3D world)
    {
        _player = player;
        _world = world;
        RollStock();
    }

    public override void _Ready()
    {
        BuildNpc(Service.Guide, new Vector3(-5f, 0f, 4f), "WOVEN GUIDE", "OldClassy_Female.fbx", new Color(0.28f, 0.75f, 1f));
        BuildNpc(Service.Merchant, new Vector3(5f, 0f, 4f), "VARRA • RELIC BROKER", "Pirate_Female.fbx", new Color(1f, 0.63f, 0.2f));
        BuildNpc(Service.Casino, new Vector3(8f, 0f, -2f), "THE CROOKED WHEEL", "Suit_Male.fbx", new Color(0.78f, 0.25f, 1f));
        BuildUi();
    }

    public override void _Process(double delta)
    {
        if (_player == null || _prompt == null) return;
        _nearest = Service.None;
        float best = 3.2f;
        foreach (Node child in GetChildren())
        {
            if (child is not Node3D npc || !npc.HasMeta("service")) continue;
            float distance = _player.GlobalPosition.DistanceTo(npc.GlobalPosition);
            if (distance < best) { best = distance; _nearest = (Service)(int)npc.GetMeta("service"); }
        }
        _prompt.Visible = _nearest != Service.None && !UiWindows.AnyOpen && UiWindows.GameActive;
        if (_prompt.Visible) _prompt.Text = $"[E]  SPEAK WITH {ServiceName(_nearest)}";
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (@event is not InputEventKey { Pressed: true, Echo: false, Keycode: Key.E }) return;
        if (_nearest == Service.None) return;
        UiWindows.Open(UiWindows.Npc);
        GetViewport().SetInputAsHandled();
    }

    public override void _ExitTree() => UiWindows.Unregister(UiWindows.Npc, this);

    public bool IsOpen() => _layer?.Visible == true;

    public void SetOpen(bool open)
    {
        if (open) OpenService(_nearest);
        else if (_layer != null) _layer.Visible = false;
    }

    private void BuildNpc(Service service, Vector3 position, string labelText, string modelFile, Color color)
    {
        var anchor = new Node3D { Position = position }; anchor.SetMeta("service", (int)service); AddChild(anchor);
        PackedScene? scene = GD.Load<PackedScene>($"res://assets/models/quaternius_characters/{modelFile}");
        if (scene?.Instantiate() is Node3D model)
        {
            model.Scale = Vector3.One * 0.58f; anchor.AddChild(model);
            AnimationPlayer? animator = model.GetNodeOrNull<AnimationPlayer>("AnimationPlayer");
            if (animator?.GetAnimation("CharacterArmature|Idle") is Animation idle) { idle.LoopMode = Animation.LoopModeEnum.Linear; animator.Play("CharacterArmature|Idle"); }
        }
        else
        {
            var fallback = new MeshInstance3D { Mesh = new CapsuleMesh { Radius = 0.45f, Height = 1.8f }, Position = Vector3.Up };
            fallback.SetSurfaceOverrideMaterial(0, new StandardMaterial3D { AlbedoColor = color }); anchor.AddChild(fallback);
        }
        var label = new Label3D { Text = labelText, Position = new Vector3(0f, 2.65f, 0f), Font = UiTheme.Heading, FontSize = 52, Modulate = color, Billboard = BaseMaterial3D.BillboardModeEnum.Enabled, OutlineSize = 14 };
        anchor.AddChild(label);
        var light = new OmniLight3D { Position = new Vector3(0f, 2f, 0f), LightColor = color, LightEnergy = 0.9f, OmniRange = 4f }; anchor.AddChild(light);
    }

    private void BuildUi()
    {
        var promptLayer = new CanvasLayer { Layer = 9 }; AddChild(promptLayer);
        _prompt = UiKit.Label("", 19, UiTheme.Gold, UiTheme.Heading, HorizontalAlignment.Center);
        _prompt.AnchorLeft = _prompt.AnchorRight = 0.5f;
        _prompt.AnchorTop = _prompt.AnchorBottom = 0.68f;
        _prompt.OffsetLeft = -300f; _prompt.OffsetRight = 300f; _prompt.OffsetTop = -18f; _prompt.OffsetBottom = 18f;
        _prompt.AddThemeConstantOverride("outline_size", 8);
        _prompt.AddThemeColorOverride("font_outline_color", Colors.Black);
        _prompt.Visible = false;
        promptLayer.AddChild(_prompt);

        _layer = new CanvasLayer { Layer = 31, Visible = false, ProcessMode = ProcessModeEnum.Always }; AddChild(_layer);
        _window = new UiWindow("SANCTUARY", "", new Vector2(780f, 560f), () => SetOpen(false), "CLOSE  [E]");
        _layer.AddChild(_window);
        _content = UiKit.Column(12);
        _window.Body.AddChild(UiKit.Scroll(_content));
        UiWindows.Register(UiWindows.Npc, this);
    }

    private void OpenService(Service service)
    {
        if (_layer == null || _window == null || _content == null || _player == null || service == Service.None) return;
        UiTooltip.HideAll();
        UiKit.Clear(_content);
        _layer.Visible = true;
        _window.Title.Text = ServiceName(service);
        if (service == Service.Guide) BuildGuide();
        else if (service == Service.Merchant) BuildMerchant();
        else BuildCasino();
    }

    private void BuildGuide()
    {
        AddText("Welcome, Woven. Left-click moves, or attacks the enemy under the cursor; hold to keep swinging. RMB (or Shift+LMB) attacks in place. Keys 1–6 and Z/X/C/V cast the linked hotbar. Q drinks the life flask, F collects loot, I opens gear, and D opens the Vault map.");
        AddText("Every class begins with one signature skill. New techniques awaken quickly up to level 30, the rarest much later, and all gain ranks through use. Hover every skill for its final linked values. Salvage weak equipment into dust; spend it at Varra or risk it at the Crooked Wheel.");
        AddText("The realm is intentionally cruel. Pull small groups, dodge telegraphs with Space, keep your flask charged by kills, and choose higher Vault torment only when your build can survive it.");
    }

    private void BuildMerchant()
    {
        AddText($"Relics suited to a {_player!.Progression.HeroClass}. Stock refreshes after a purchase.   ◆ {_player.Inventory.SalvageDust} Dust");
        int[] costs = { 12, 22, 36 };
        for (int i = 0; i < _stock.Length; i++)
        {
            int index = i;
            ItemData item = _stock[i];
            Button buy = UiKit.Button($"{item.Name}\n{item.Rarity} {item.Slot}  ·  Power {item.GearScore}  ·  {costs[i]} dust", () => Buy(index, costs[index]), 16, 74f);
            buy.Icon = ItemIconCatalog.Get(item.Slot);
            buy.ExpandIcon = true;
            buy.AddThemeConstantOverride("icon_max_width", 60);
            buy.Alignment = HorizontalAlignment.Left;
            buy.AddThemeFontOverride("font", UiTheme.Bold);
            buy.AddThemeColorOverride("font_color", item.RarityColor);
            UiTooltip.Attach(buy, () => ItemTooltip.Build(item, _player.Inventory, false, $"Click to buy for {costs[index]} dust."));
            _content!.AddChild(buy);
        }
    }

    private void BuildCasino()
    {
        AddText($"10 dust per spin. 55% relic, 25% dust refund, 15% shard cache, 5% jackpot. The house offers no mercy.   ◆ {_player!.Inventory.SalvageDust} Dust");
        Button spin = UiKit.Button("SPIN THE WHEEL  ·  10 DUST", Gamble, 22, 86f);
        spin.AddThemeColorOverride("font_color", new Color(0.85f, 0.55f, 1f));
        _content!.AddChild(spin);
    }

    private void Buy(int index, int cost)
    {
        if (_player == null) return;
        if (_player.Inventory.Items.Count >= PlayerInventory.Capacity) { _player.ShowCombatMessage("INVENTORY FULL"); return; }
        if (!_player.Inventory.TrySpendDust(cost)) { _player.ShowCombatMessage("NOT ENOUGH SALVAGE DUST"); return; }
        _player.Inventory.TryAdd(_stock[index]); _player.ShowCombatMessage($"PURCHASED: {_stock[index].Name.ToUpperInvariant()}");
        RollStock(); OpenService(Service.Merchant);
    }

    private void Gamble()
    {
        if (_player == null || !_player.Inventory.TrySpendDust(10)) { _player?.ShowCombatMessage("THE WHEEL DEMANDS 10 DUST"); return; }
        float roll = GD.Randf();
        if (roll < 0.55f)
        {
            ItemData item = ItemGenerator.Generate(_player.Progression.Level + GD.RandRange(0, 4), 0.12f, _player.Progression.HeroClass);
            if (_player.Inventory.TryAdd(item)) _player.ShowCombatMessage($"WHEEL RELIC: {item.Name.ToUpperInvariant()}"); else _player.Inventory.GrantCurrency(10);
        }
        else if (roll < 0.8f) { int refund = GD.RandRange(4, 18); _player.Inventory.GrantCurrency(refund); _player.ShowCombatMessage($"WHEEL REFUND: {refund} DUST"); }
        else if (roll < 0.95f) { _player.Inventory.GrantCurrency(0, 2); _player.ShowCombatMessage("WHEEL CACHE: 2 SIGIL SHARDS"); }
        else { _player.Inventory.GrantCurrency(50, 5, 1); _player.ShowCombatMessage("JACKPOT — SIGIL CORE + 50 DUST"); }
        OpenService(Service.Casino);
    }

    private void RollStock()
    {
        if (_player == null) return;
        for (int i = 0; i < _stock.Length; i++) _stock[i] = ItemGenerator.Generate(_player.Progression.Level + i * 2, 0.08f + i * 0.1f, _player.Progression.HeroClass);
    }

    private void AddText(string text) => _content!.AddChild(UiKit.Wrapped(text, 17, UiTheme.Text, 600f));
    private static string ServiceName(Service service) => service switch { Service.Guide => "THE WOVEN GUIDE", Service.Merchant => "VARRA • RELIC BROKER", Service.Casino => "THE CROOKED WHEEL", _ => "SANCTUARY" };
}
