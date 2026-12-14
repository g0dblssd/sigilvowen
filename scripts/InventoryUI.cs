using System;
using Godot;

namespace Sigilwoven;

/// <summary>Paper doll, stat sheet and backpack grid.</summary>
public partial class InventoryUI : CanvasLayer, IGameWindow
{
    private const float Cell = 92f;
    private readonly PlayerInventory _inventory;
    private UiWindow? _window;
    private GridContainer _itemGrid = null!;
    private GridContainer _equipmentGrid = null!;
    private RichTextLabel _stats = null!;
    private Label _bagTitle = null!;
    private Label _currencies = null!;
    private Label _selectedName = null!;
    private Button _filterButton = null!;
    private Button _equipButton = null!;
    private Button _salvageButton = null!;
    private ItemData? _selected;

    public InventoryUI(PlayerInventory inventory) { _inventory = inventory; Layer = 30; ProcessMode = ProcessModeEnum.Always; }

    public override void _Ready()
    {
        BuildWindow();
        _inventory.Changed += Refresh;
        Visible = false;
        UiWindows.Register(UiWindows.Inventory, this);
    }

    public override void _ExitTree()
    {
        _inventory.Changed -= Refresh;
        UiWindows.Unregister(UiWindows.Inventory, this);
    }

    public bool IsOpen() => Visible;

    public void SetOpen(bool open)
    {
        // The opening ritual keeps the armory sealed.
        if (open && GetTree().GetFirstNodeInGroup("player") is PlayerController { IsControlLocked: true }) return;
        Visible = open;
        _selected = null;
        if (open) Refresh();
    }

    private void BuildWindow()
    {
        _window = new UiWindow("SIGIL ARMORY", "", new Vector2(1060f, 690f), () => SetOpen(false), "CLOSE  [I]");
        AddChild(_window);
        var columns = UiKit.Row(16);
        columns.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
        _window.Body.AddChild(columns);

        var left = UiKit.Column(8);
        left.CustomMinimumSize = new Vector2(3f * (Cell + 8f), 0f);
        columns.AddChild(left);
        left.AddChild(UiKit.Label("EQUIPPED", 15, UiTheme.Bronze, UiTheme.Heading, HorizontalAlignment.Center));
        _equipmentGrid = new GridContainer { Columns = 3, SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter };
        _equipmentGrid.AddThemeConstantOverride("h_separation", 8);
        _equipmentGrid.AddThemeConstantOverride("v_separation", 8);
        left.AddChild(_equipmentGrid);
        PanelContainer statPanel = UiKit.Framed(UiTheme.Inset(10));
        statPanel.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
        left.AddChild(statPanel);
        _stats = new RichTextLabel { BbcodeEnabled = true, ScrollActive = true };
        _stats.AddThemeFontSizeOverride("normal_font_size", 14);
        statPanel.AddChild(_stats);

        columns.AddChild(new VSeparator());

        var bag = UiKit.Column(8);
        bag.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        columns.AddChild(bag);
        var bagHeader = UiKit.Row(8);
        bag.AddChild(bagHeader);
        _bagTitle = UiKit.Label("", 15, UiTheme.Bronze, UiTheme.Heading);
        _bagTitle.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        _bagTitle.VerticalAlignment = VerticalAlignment.Center;
        bagHeader.AddChild(_bagTitle);
        _filterButton = UiKit.Button("", _inventory.CycleLootFilter, 12, 32f);
        bagHeader.AddChild(_filterButton);
        bagHeader.AddChild(UiKit.Button("SORT", _inventory.SortInventory, 12, 32f));
        bagHeader.AddChild(UiKit.Button("SALVAGE COMMON + MAGIC", () =>
        {
            int count = _inventory.SalvageBelowRare();
            _selected = null;
            _selectedName.Text = $"Salvaged {count} low-rarity item{(count == 1 ? "" : "s")}.";
            Refresh();
        }, 12, 32f));

        _itemGrid = new GridContainer { Columns = 6, SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter };
        _itemGrid.AddThemeConstantOverride("h_separation", 6);
        _itemGrid.AddThemeConstantOverride("v_separation", 6);
        var holder = new CenterContainer();
        holder.AddChild(_itemGrid);
        bag.AddChild(UiKit.Scroll(holder));

        PanelContainer actions = UiKit.Framed(UiTheme.Inset(8));
        bag.AddChild(actions);
        var actionRow = UiKit.Row(8);
        actions.AddChild(actionRow);
        _selectedName = UiKit.Label("", 16, UiTheme.Muted, UiTheme.Bold);
        _selectedName.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        _selectedName.VerticalAlignment = VerticalAlignment.Center;
        _selectedName.ClipText = true;
        actionRow.AddChild(_selectedName);
        _equipButton = UiKit.Button("EQUIP", () => { if (_selected != null) Equip(_selected); }, 14, 34f);
        actionRow.AddChild(_equipButton);
        _salvageButton = UiKit.Button("SALVAGE", () => { if (_selected != null) Salvage(_selected); }, 14, 34f);
        actionRow.AddChild(_salvageButton);

        _currencies = UiKit.Label("", 15, UiTheme.Gold, UiTheme.Bold);
        bag.AddChild(_currencies);
        bag.AddChild(UiKit.Label("Click to select  ·  Right-click to equip or unequip  ·  Shift + right-click to salvage", 13, UiTheme.Muted));
    }

    private void Equip(ItemData item)
    {
        UiTooltip.HideAll();
        _selected = null;
        if (!_inventory.Equip(item)) _selectedName.Text = "Your class cannot equip that.";
    }

    private void Salvage(ItemData item)
    {
        UiTooltip.HideAll();
        _selected = null;
        _inventory.Salvage(item);
    }

    private void Refresh()
    {
        if (!Visible || _window == null) return;
        UiKit.Clear(_itemGrid);
        UiKit.Clear(_equipmentGrid);
        if (_selected != null && !_inventory.Items.Contains(_selected)) _selected = null;

        _window.Subtitle.Text = _inventory.ActiveClass.ToString();
        _window.Subtitle.Visible = true;
        _bagTitle.Text = $"BACKPACK  {_inventory.Items.Count}/{PlayerInventory.Capacity}";
        _currencies.Text = $"◆ {_inventory.SalvageDust} Dust      ◆ {_inventory.SigilShards} Sigil Shards      ◆ {_inventory.SigilCores} Sigil Cores";
        _filterButton.Text = $"LOOT: {_inventory.MinimumVisibleRarity.ToString().ToUpperInvariant()}+";

        foreach (ItemData item in _inventory.Items) _itemGrid.AddChild(BagCell(item));
        for (int i = _inventory.Items.Count; i < PlayerInventory.Capacity; i++) _itemGrid.AddChild(new ItemCell(null, null, Cell));
        foreach (EquipmentSlot slot in Enum.GetValues<EquipmentSlot>()) _equipmentGrid.AddChild(EquipmentCell(slot));

        RefreshActions();
        RefreshStats();
    }

    private void RefreshActions()
    {
        _equipButton.Disabled = _selected == null || !_selected.CanEquip(_inventory.ActiveClass);
        _salvageButton.Disabled = _selected == null;
        if (_selected != null) _selectedName.Text = _selected.Name;
        else if (_selectedName.Text.Length == 0 || !_selectedName.Text.EndsWith('.')) _selectedName.Text = "Select an item.";
        _selectedName.AddThemeColorOverride("font_color", _selected?.RarityColor ?? UiTheme.Muted);
    }

    private void RefreshStats()
    {
        if (GetTree().GetFirstNodeInGroup("player") is not PlayerController player) return;
        string muted = UiKit.Hex(UiTheme.Muted);
        string Line(string name, string value) => $"[color={muted}]{name}[/color]  {value}\n";
        _stats.Text = Line("Life", $"{player.MaxHealth:0}") + Line("Mana", $"{player.MaxMana:0}")
            + Line("Damage", $"×{player.DamageMultiplier:0.00}") + Line("Cooldowns", $"×{player.CooldownMultiplier:0.00}")
            + Line("Critical", $"{player.CriticalChance:0.#}% for {player.CriticalDamage:0}%")
            + Line("Armor", $"{player.Armor:0}") + Line("Penetration", $"{player.ElementalPenetration:0.#}%")
            + Line("Fire / Cold", $"{_inventory.FireResistance:0}% / {_inventory.ColdResistance:0}%")
            + Line("Lightning / Poison", $"{_inventory.LightningResistance:0}% / {_inventory.PoisonResistance:0}%");
    }

    private ItemCell BagCell(ItemData item)
    {
        var cell = new ItemCell(item, item.Slot, Cell) { Selected = item == _selected };
        cell.Unusable = !item.CanEquip(_inventory.ActiveClass);
        _inventory.Equipped.TryGetValue(item.Slot, out ItemData? current);
        cell.Upgrade = !cell.Unusable && (current == null || item.GearScore > current.GearScore);
        cell.Primary = () =>
        {
            _selected = item;
            foreach (Node node in _itemGrid.GetChildren())
            {
                if (node is ItemCell other) { other.Selected = other == cell; other.QueueRedraw(); }
            }
            RefreshActions();
        };
        cell.Secondary = shift => { if (shift) Salvage(item); else Equip(item); };
        UiTooltip.Attach(cell, () => ItemTooltip.Build(item, _inventory, false));
        return cell;
    }

    private ItemCell EquipmentCell(EquipmentSlot slot)
    {
        _inventory.Equipped.TryGetValue(slot, out ItemData? item);
        var cell = new ItemCell(item, slot, Cell) { Caption = slot.ToString() };
        if (item != null)
        {
            cell.Secondary = _ => { UiTooltip.HideAll(); _inventory.Unequip(slot); };
            UiTooltip.Attach(cell, () => ItemTooltip.Build(item, _inventory, true, "Right-click to unequip."));
        }
        return cell;
    }
}

/// <summary>One square socket in the armory or a shop.</summary>
public partial class ItemCell : Control
{
    private readonly ItemData? _item;
    private readonly Texture2D? _icon;
    private bool _hovered;
    public bool Selected;
    public bool Upgrade;
    public bool Unusable;
    public string Caption = "";
    public Action? Primary;
    public Action<bool>? Secondary;

    public ItemCell(ItemData? item, EquipmentSlot? slot, float size)
    {
        _item = item;
        _icon = item != null ? ItemIconCatalog.Get(item) : slot.HasValue ? ItemIconCatalog.Get(slot.Value) : null;
        CustomMinimumSize = new Vector2(size, size);
        MouseEntered += () => { _hovered = true; QueueRedraw(); };
        MouseExited += () => { _hovered = false; QueueRedraw(); };
    }

    public override void _GuiInput(InputEvent @event)
    {
        if (@event is not InputEventMouseButton { Pressed: true } click) return;
        if (click.ButtonIndex == MouseButton.Left) Primary?.Invoke();
        else if (click.ButtonIndex == MouseButton.Right) Secondary?.Invoke(click.ShiftPressed);
        else return;
        AcceptEvent();
    }

    public override void _Draw()
    {
        var rect = new Rect2(Vector2.Zero, Size);
        DrawRect(rect, new Color(0.02f, 0.017f, 0.015f));
        if (_item != null)
        {
            Color rarity = _item.RarityColor;
            // Rarity glows up from the bottom of the socket.
            DrawPolygon(new[] { new Vector2(0f, Size.Y * 0.3f), new Vector2(Size.X, Size.Y * 0.3f), Size, new Vector2(0f, Size.Y) },
                new[] { new Color(rarity, 0f), new Color(rarity, 0f), new Color(rarity, 0.3f), new Color(rarity, 0.3f) });
        }
        if (_icon != null) DrawTextureRect(_icon, rect.Grow(-6f), false, _item != null ? new Color(1.7f, 1.65f, 1.55f) : new Color(0.9f, 0.85f, 0.75f, 0.28f));
        if (_hovered) DrawRect(rect, new Color(1f, 0.9f, 0.65f, 0.10f));
        Color border = _item?.RarityColor ?? UiTheme.Faint;
        DrawRect(rect.Grow(-1f), border, false, _item != null && _item.Rarity >= ItemRarity.Rare ? 2f : 1f);
        if (Selected) DrawRect(rect.Grow(1.5f), UiTheme.Gold, false, 2.5f);
        if (_item == null && Caption.Length > 0) UiOrnaments.Text(this, UiTheme.Bold, new Vector2(0f, Size.Y - 7f), Caption, 12, UiTheme.Muted, Size.X, HorizontalAlignment.Center);
        if (_item != null) UiOrnaments.Text(this, UiTheme.Bold, new Vector2(0f, Size.Y - 6f), $"{_item.GearScore}", 13, Colors.White, Size.X - 6f, HorizontalAlignment.Right);
        if (Upgrade) DrawColoredPolygon(new[] { new Vector2(12f, 5f), new Vector2(19f, 15f), new Vector2(5f, 15f) }, UiTheme.Good);
        if (Unusable)
        {
            DrawRect(rect.Grow(-2f), new Color(0.5f, 0f, 0f, 0.25f));
            UiOrnaments.Text(this, UiTheme.Bold, new Vector2(5f, 16f), "✕", 15, UiTheme.Bad);
        }
    }
}
