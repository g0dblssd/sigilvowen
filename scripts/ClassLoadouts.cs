namespace Sigilwoven;

/// <summary>Default hotbar of every class and the hero level at which each entry awakens.</summary>
public static class ClassLoadouts
{
    // The first hour has to hand out new buttons quickly; later slots are long-term goals.
    private static readonly int[] SlotUnlockLevels = { 1, 2, 4, 6, 9, 12, 16, 20, 25, 30 };

    public static string[] For(HeroClass heroClass) => heroClass switch
    {
        HeroClass.Aetherist => new[] { "fireball", "frostbolt", "chain_lightning", "void_lance", "gravity_well", "meteor", "ice_nova", "arcane_echo", "flame_dash", "lightning_elemental" },
        HeroClass.Warden => new[] { "split_arrow", "venom_fang", "stone_shot", "venom_knives", "toxic_cloud", "plague_nova", "shadow_step", "frost_armor", "dread_hound", "haste_aura" },
        HeroClass.Berserker => new[] { "war_cry", "seismic_rage", "executioner_leap", "rune_cleave", "earthquake", "blood_lunge", "stone_skin", "blade_vortex", "firestorm", "haste_aura" },
        HeroClass.Necromancer => new[] { "bone_spear", "raise_legion", "corpse_bloom", "dread_hound", "bone_golem", "plague_nova", "toxic_cloud", "frost_armor", "shadow_step", "aether_pulse" },
        HeroClass.Shadowstalker => new[] { "fan_of_knives", "smoke_bomb", "death_mark", "shadow_step", "venom_knives", "venom_fang", "toxic_cloud", "haste_aura", "frost_spider", "plague_nova" },
        HeroClass.Templar => new[] { "holy_smite", "consecrated_ground", "judgment_bell", "stone_skin", "chain_lightning", "earthquake", "frost_armor", "lightning_elemental", "flame_dash", "haste_aura" },
        _ => new[] { "rune_cleave", "blade_vortex", "blood_lunge", "earthquake", "stone_skin", "flame_dash", "firestorm", "bone_golem", "frost_armor", "haste_aura" },
    };

    public static string StarterLink(HeroClass heroClass) => heroClass switch
    {
        HeroClass.Warden or HeroClass.Shadowstalker or HeroClass.Necromancer => "venom_seal",
        HeroClass.Aetherist => "chain_extension",
        _ => "stun_impacts",
    };

    /// <summary>Never later than the legacy requirement, so existing saves cannot lose a skill.</summary>
    public static int RequiredLevel(HeroClass heroClass, string skillId, int legacyLevel)
    {
        int index = System.Array.IndexOf(For(heroClass), skillId);
        int paced = index >= 0 ? SlotUnlockLevels[index] : System.Math.Max(10, legacyLevel / 4);
        return System.Math.Min(legacyLevel, paced);
    }
}
