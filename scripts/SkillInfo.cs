using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Player-facing text for skills, links and classes.</summary>
public static class SkillInfo
{
    public static readonly string[] HotbarKeys = { "1", "2", "3", "4", "5", "6", "Z", "X", "C", "V" };

    public static Color ElementColor(DamageElement element) => element switch
    {
        DamageElement.Fire => new Color(1f, 0.55f, 0.24f),
        DamageElement.Cold => new Color(0.52f, 0.82f, 1f),
        DamageElement.Lightning => new Color(0.72f, 0.68f, 1f),
        DamageElement.Poison => new Color(0.55f, 0.90f, 0.40f),
        _ => new Color(0.86f, 0.80f, 0.70f),
    };

    public static string Describe(SkillData skill)
    {
        if (!string.IsNullOrWhiteSpace(skill.Description)) return skill.Description;
        switch (skill.Id)
        {
            case "stone_skin": return "Harden your skin, greatly reducing damage taken for 6 seconds.";
            case "haste_aura": return "Quicken your stride, moving faster for 6 seconds.";
            case "frost_armor": return "Sheathe yourself in ice, reducing damage taken for 6 seconds.";
            case "aether_pulse": return "A harmless, free pulse of aether. Its value is in what you link to it.";
        }
        string element = skill.DamageElement.ToString().ToLowerInvariant();
        return skill.Type switch
        {
            SkillType.Projectile => $"Hurls a {element} projectile at the cursor.",
            SkillType.AreaAttack => $"Blasts the targeted area with {element} force.",
            SkillType.Summon => $"Summons an ally that attacks with {element} damage.",
            SkillType.Movement => $"Dashes toward the cursor, dealing {element} damage on arrival.",
            _ => "Empowers the caster for a short time.",
        };
    }

    public static string TypeName(SkillType type) => type == SkillType.AreaAttack ? "Area attack" : type.ToString();

    /// <summary>Tooltip for a skill; when a player is given the numbers are the final, live ones.</summary>
    public static string Tooltip(SkillData skill, IReadOnlyList<SkillLinkData> links, PlayerController? player, string? footer = null)
    {
        ResolvedCast cast = LinkSystem.ResolveCast(skill, links);
        float damage = cast.Damage;
        float cooldown = skill.Cooldown * cast.CooldownMultiplier;
        if (player != null)
        {
            damage *= player.DamageMultiplier * player.Progression.GetSkillDamageMultiplier(skill.Id);
            cooldown *= player.CooldownMultiplier;
        }
        string muted = UiKit.Hex(UiTheme.Muted);
        string text = $"[b][color={UiKit.Hex(ElementColor(cast.Element))}]{skill.DisplayName}[/color][/b]\n"
            + $"[color={muted}]{TypeName(skill.Type)}  ·  {cast.Element}  ·  {(skill.RequiredClass?.ToString() ?? "Universal")}[/color]\n\n"
            + Describe(skill) + "\n\n";
        if (skill.BaseDamage > 0f) text += $"Damage  [color={UiKit.Hex(UiTheme.Gold)}]{damage:0}[/color]\n";
        text += $"Mana cost  [color={UiKit.Hex(UiTheme.Arcane)}]{skill.ManaCost:0}[/color]\n";
        text += $"Cooldown  [color={UiKit.Hex(UiTheme.Gold)}]{cooldown:0.0}s[/color]";
        if (player != null)
        {
            int rank = player.Progression.GetSkillRank(skill.Id);
            text += $"\nRank {rank}/20  [color={muted}](grows with use)[/color]";
        }
        foreach (SkillLinkData link in links)
        {
            text += $"\n\n[color={UiKit.Hex(UiTheme.Arcane)}]◆ {link.DisplayName}[/color]\n[color={muted}]{link.Description}[/color]";
        }
        if (footer != null) text += $"\n\n{footer}";
        return text;
    }

    public static Color ClassColor(HeroClass heroClass) => heroClass switch
    {
        HeroClass.Runeblade => new Color(0.55f, 0.72f, 0.88f),
        HeroClass.Aetherist => new Color(0.70f, 0.52f, 0.95f),
        HeroClass.Warden => new Color(0.52f, 0.76f, 0.40f),
        HeroClass.Berserker => new Color(0.90f, 0.38f, 0.28f),
        HeroClass.Necromancer => new Color(0.45f, 0.82f, 0.68f),
        HeroClass.Shadowstalker => new Color(0.68f, 0.56f, 0.78f),
        _ => new Color(0.95f, 0.76f, 0.38f),
    };

    public static string ClassTagline(HeroClass heroClass) => heroClass switch
    {
        HeroClass.Runeblade => "Sword · Stagger",
        HeroClass.Aetherist => "Spells · Burst",
        HeroClass.Warden => "Bow · Poison",
        HeroClass.Berserker => "Axe · Rage",
        HeroClass.Necromancer => "Bone · Minions",
        HeroClass.Shadowstalker => "Daggers · Crits",
        _ => "Hammer · Wards",
    };

    public static string ClassDescription(HeroClass heroClass) => heroClass switch
    {
        HeroClass.Runeblade => "Runic melee duelist. Reliable cleaves, high stagger, balanced survival.",
        HeroClass.Aetherist => "Fragile ranged caster. Huge mana pool and elemental burst windows.",
        HeroClass.Warden => "Adaptive hunter. Bow at range, knives up close, venom attrition.",
        HeroClass.Berserker => "Slow heavy weapon master. Highest raw damage, rage and impact attacks.",
        HeroClass.Necromancer => "Grave caster. Bone projectiles, undead summons and spreading decay.",
        HeroClass.Shadowstalker => "Fast assassin. Critical marks, smoke and poisoned throwing blades.",
        _ => "Armored holy vanguard. Hammer stagger, defensive ground and radiant judgment.",
    };

    /// <summary>Class portrait, cropped inside the atlas cell so every class is framed the same way.</summary>
    public static AtlasTexture Portrait(HeroClass heroClass)
    {
        Texture2D atlas = GD.Load<Texture2D>("res://assets/ui/class-portrait-atlas-v2.png");
        float width = atlas.GetWidth() / 4f;
        float height = atlas.GetHeight() / 2f;
        int index = (int)heroClass;
        return new AtlasTexture { Atlas = atlas, Region = new Rect2(index % 4 * width + 10f, index / 4 * height + 10f, width - 20f, height - 20f) };
    }
}
