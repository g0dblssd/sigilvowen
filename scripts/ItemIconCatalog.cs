using Godot;

namespace Sigilwoven;

public static class ItemIconCatalog
{
    private const float CellSize = 313.5f;
    private static Texture2D? _atlas;

    public static Texture2D Get(ItemData item) => Get(item.Slot, item.WeaponType);

    public static Texture2D Get(EquipmentSlot slot, WeaponArchetype weapon = WeaponArchetype.None)
    {
        _atlas ??= GD.Load<Texture2D>("res://assets/ui/equipment-icon-atlas-v2.png");
        int index = slot switch
        {
            EquipmentSlot.Weapon => weapon switch
            {
                WeaponArchetype.Bow => 11,
                WeaponArchetype.Daggers => 12,
                WeaponArchetype.Staff or WeaponArchetype.BoneWand => 13,
                _ => 0,
            },
            EquipmentSlot.Focus => 1,
            EquipmentSlot.Helm => 2,
            EquipmentSlot.Chest => 3,
            EquipmentSlot.Gloves => 4,
            EquipmentSlot.Boots => 5,
            EquipmentSlot.Belt => 6,
            EquipmentSlot.Ring => 7,
            EquipmentSlot.Amulet => 8,
            _ => 15,
        };
        return new AtlasTexture
        {
            Atlas = _atlas,
            Region = new Rect2((index % 4) * CellSize, (index / 4) * CellSize, CellSize, CellSize).Grow(-10f),
        };
    }
}
