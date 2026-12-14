using System;
using Godot;

namespace Sigilwoven;

/// <summary>Item cards, side by side with whatever is equipped in the same slot.</summary>
public static class ItemTooltip
{
    public static string StatName(ItemStat stat) => stat switch
    {
        ItemStat.DamagePercent => "damage",
        ItemStat.MaxHealth => "maximum health",
        ItemStat.MaxMana => "maximum mana",
        ItemStat.CooldownReduction => "cooldown recovery",
        ItemStat.Armor => "armor",
        ItemStat.FireResistance => "fire resistance",
        ItemStat.ColdResistance => "cold resistance",
        ItemStat.LightningResistance => "lightning resistance",
        ItemStat.PoisonResistance => "poison resistance",
        ItemStat.CriticalChance => "critical chance",
        ItemStat.CriticalDamage => "critical damage",
        _ => "elemental penetration",
    };

    private static string Suffix(ItemStat stat) => stat is ItemStat.MaxHealth or ItemStat.MaxMana or ItemStat.Armor ? "" : "%";

    private static string Body(ItemData item)
    {
        string muted = UiKit.Hex(UiTheme.Muted);
        string weapon = item.WeaponType == WeaponArchetype.None ? "" : $"  ·  {item.WeaponType}";
        string text = $"[b][color={UiKit.Hex(item.RarityColor)}]{item.Name}[/color][/b]\n"
            + $"[color={muted}]{item.Rarity} {item.Slot}{weapon}\nItem level {item.ItemLevel}  ·  Power {item.GearScore}[/color]\n";
        if (item.Affixes.Count == 0) text += $"\n[color={muted}]No magical properties.[/color]";
        foreach (ItemAffix affix in item.Affixes) text += $"\n{affix.Format()}";
        return text;
    }

    /// <summary>Stat changes if the candidate replaced the currently equipped item.</summary>
    public static string Deltas(ItemData candidate, ItemData? current)
    {
        string text = "";
        foreach (ItemStat stat in Enum.GetValues<ItemStat>())
        {
            float delta = candidate.GetStat(stat) - (current?.GetStat(stat) ?? 0f);
            if (Mathf.Abs(delta) < 0.05f) continue;
            Color color = delta > 0f ? UiTheme.Good : UiTheme.Bad;
            text += $"\n[color={UiKit.Hex(color)}]{(delta > 0f ? "▲ +" : "▼ ")}{delta:0.#}{Suffix(stat)} {StatName(stat)}[/color]";
        }
        return text;
    }

    public static Control Build(ItemData item, PlayerInventory inventory, bool isEquipped, string? hint = null)
    {
        string muted = UiKit.Hex(UiTheme.Muted);
        string text = Body(item);
        inventory.Equipped.TryGetValue(item.Slot, out ItemData? current);
        if (isEquipped) text = $"[color={UiKit.Hex(UiTheme.Gold)}]EQUIPPED[/color]\n" + text;
        else if (!item.CanEquip(inventory.ActiveClass))
        {
            text += $"\n\n[color={UiKit.Hex(UiTheme.Bad)}]A {inventory.ActiveClass} cannot wield this {item.WeaponType}.[/color]";
        }
        else
        {
            string changes = Deltas(item, current);
            text += current == null ? $"\n\n[color={muted}]Empty slot. Equipping grants:[/color]" : $"\n\n[color={muted}]If equipped:[/color]";
            text += changes.Length == 0 ? $"\n[color={muted}]No change in stats.[/color]" : changes;
        }
        if (hint != null) text += $"\n\n[color={muted}]{hint}[/color]";

        var row = UiKit.Row(8);
        row.AddChild(UiTooltip.Card(text, item.RarityColor, 280f));
        if (!isEquipped && current != null)
        {
            PanelContainer other = UiTooltip.Card($"[color={muted}]CURRENTLY EQUIPPED[/color]\n" + Body(current), current.RarityColor, 260f);
            other.SizeFlagsVertical = Control.SizeFlags.ShrinkBegin;
            row.AddChild(other);
        }
        return row;
    }
}
