using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

public partial class SkillCaster : Node
{
    public class Slot
    {
        public SkillData Skill;
        public List<SkillLinkData> Links = new();
        public Slot(SkillData skill, List<SkillLinkData> links)
        {
            Skill = skill;
            Links = links;
        }
    }

    public List<Slot> Slots = new();
    public int SelectedSlot;
    // Keyed by skill, so re-binding a slot in the Link Forge cannot reset a cooldown.
    private readonly Dictionary<string, float> _cooldowns = new();
    private const float AreaCastRange = 11f;
    private const float ConeRange = 4.6f;
    private const int MaxMinionsPerSkill = 2;
    private const int MaxMinions = 5;
    private Node3D? _ownerPlayer;
    private float _primaryCooldown;

    public void Setup(Node3D player)
    {
        _ownerPlayer = player;
    }

    public override void _Ready()
    {
        HeroClass heroClass = _ownerPlayer is PlayerController player ? player.Progression.HeroClass : HeroClass.Runeblade;
        ConfigureClass(heroClass);
    }

    public void ConfigureClass(HeroClass heroClass)
    {
        PlayerProgression? progression = (_ownerPlayer as PlayerController)?.Progression;
        Slots.Clear();
        foreach (string id in ClassLoadouts.For(heroClass))
        {
            SkillData? skill = SkillCatalog.ById(id);
            if (skill != null) Slots.Add(new Slot(skill, new List<SkillLinkData>()));
        }
        // Keep one visible example of the Link system in every class loadout.
        SkillLinkData? starter = LinkCatalog.ById(ClassLoadouts.StarterLink(heroClass));
        if (Slots.Count > 0 && starter != null && LinkSystem.GetIncompatibilityReason(Slots[0].Skill, starter) == null)
        {
            Slots[0].Links.Add(starter);
        }
        RestoreHotbar(heroClass, progression);
        _cooldowns.Clear();
        SelectedSlot = 0;
    }

    private void RestoreHotbar(HeroClass heroClass, PlayerProgression? progression)
    {
        HotbarSlotSave[]? saved = progression?.GetHotbar(heroClass);
        if (saved == null) return;
        for (int i = 0; i < saved.Length && i < Slots.Count; i++)
        {
            SkillData? skill = SkillCatalog.ById(saved[i].Skill);
            if (skill == null || !skill.IsAllowedFor(heroClass)) continue;
            var links = new List<SkillLinkData>();
            foreach (string linkId in saved[i].Links)
            {
                if (links.Count < SkillData.MaxLinkCharges && LinkCatalog.ById(linkId) is SkillLinkData link
                    && LinkSystem.GetIncompatibilityReason(skill, link) == null) links.Add(link);
            }
            Slots[i] = new Slot(skill, links);
        }
    }

    private void StoreHotbar()
    {
        if (_ownerPlayer is not PlayerController player) return;
        var saved = new HotbarSlotSave[Slots.Count];
        for (int i = 0; i < Slots.Count; i++)
        {
            saved[i] = new HotbarSlotSave { Skill = Slots[i].Skill.Id, Links = Slots[i].Links.ConvertAll(link => link.Id).ToArray() };
        }
        player.Progression.SetHotbar(player.Progression.HeroClass, saved);
    }

    public int GetLinkCharges(SkillData skill)
    {
        int used = 0;
        foreach (Slot slot in Slots)
        {
            if (slot.Skill.Id == skill.Id) used += slot.Links.Count;
        }
        return Mathf.Max(0, SkillData.MaxLinkCharges - used);
    }

    public bool TryBindSlot(int slotIndex, SkillData skill, List<SkillLinkData> links, out string error)
    {
        error = "";
        if (slotIndex < 0 || slotIndex >= 10)
        {
            error = "Invalid hotbar slot.";
            return false;
        }
        if (_ownerPlayer is PlayerController player)
        {
            if (!skill.IsAllowedFor(player.Progression.HeroClass))
            {
                error = $"{skill.DisplayName} belongs to {skill.RequiredClass}.";
                return false;
            }
            if (!player.Progression.IsSkillUnlocked(skill.Id))
            {
                error = $"{skill.DisplayName} unlocks at level {player.Progression.GetSkillRequiredLevel(skill.Id)}.";
                return false;
            }
        }
        if (links.Count > SkillData.MaxLinkCharges)
        {
            error = $"Only {SkillData.MaxLinkCharges} links can be socketed into one skill.";
            return false;
        }
        foreach (SkillLinkData link in links)
        {
            string? incompatibility = LinkSystem.GetIncompatibilityReason(skill, link);
            if (incompatibility != null)
            {
                error = incompatibility;
                return false;
            }
        }
        int usedElsewhere = 0;
        for (int i = 0; i < Slots.Count; i++)
        {
            if (i != slotIndex && Slots[i].Skill.Id == skill.Id) usedElsewhere += Slots[i].Links.Count;
        }
        if (usedElsewhere + links.Count > SkillData.MaxLinkCharges)
        {
            error = $"{skill.DisplayName} has only {Mathf.Max(0, SkillData.MaxLinkCharges - usedElsewhere)} mix charges available.";
            return false;
        }
        while (Slots.Count <= slotIndex) Slots.Add(new Slot(skill, new List<SkillLinkData>()));
        Slots[slotIndex] = new Slot(skill, new List<SkillLinkData>(links));
        SelectedSlot = slotIndex;
        StoreHotbar();
        return true;
    }

    public override void _Process(double delta)
    {
        _primaryCooldown = Mathf.Max(0f, _primaryCooldown - (float)delta);
        float rate = _ownerPlayer is PlayerController owner ? owner.CooldownRate : 1f;
        foreach (string id in new List<string>(_cooldowns.Keys))
        {
            _cooldowns[id] -= (float)delta * rate;
            if (_cooldowns[id] <= 0f) _cooldowns.Remove(id);
        }
    }

    public string GetSelectedName()
    {
        if (Slots.Count == 0)
        {
            return "-";
        }
        var s = Slots[SelectedSlot];
        float cooldown = GetCooldownRemaining(SelectedSlot);
        string cooldownText = cooldown > 0f ? $" CD {cooldown:0.0}s" : " READY";
        return $"[{SelectedSlot + 1}] {s.Skill.DisplayName} | {s.Skill.ManaCost:0} mana | {s.Links.Count} links | mix {GetLinkCharges(s.Skill)}/{SkillData.MaxLinkCharges} |{cooldownText}";
    }

    public float GetCooldownRemaining(int index)
    {
        return index >= 0 && index < Slots.Count && _cooldowns.TryGetValue(Slots[index].Skill.Id, out float left) ? Mathf.Max(0f, left) : 0f;
    }

    public void SelectAndCast(int index, Vector3 target)
    {
        if (index < 0 || index >= Slots.Count)
        {
            return;
        }
        SelectedSlot = index;
        TryCast(target);
    }

    public void TryCast(Vector3 target)
    {
        if (_ownerPlayer == null || Slots.Count == 0)
        {
            return;
        }
        if (_ownerPlayer is PlayerController lockedPlayer && (lockedPlayer.IsGameplayInputLocked || lockedPlayer.Health <= 0f))
        {
            return;
        }
        if (SelectedSlot < 0 || SelectedSlot >= Slots.Count)
        {
            return;
        }
        var selectedSkill = Slots[SelectedSlot].Skill;
        if (_ownerPlayer is PlayerController classOwner && !selectedSkill.IsAllowedFor(classOwner.Progression.HeroClass))
        {
            classOwner.ShowCombatMessage($"{selectedSkill.DisplayName.ToUpperInvariant()} REQUIRES {selectedSkill.RequiredClass}");
            return;
        }
        if (_ownerPlayer is PlayerController progressionPlayer && !progressionPlayer.Progression.IsSkillUnlocked(selectedSkill.Id))
        {
            int requiredLevel = progressionPlayer.Progression.GetSkillRequiredLevel(selectedSkill.Id);
            progressionPlayer.ShowCombatMessage($"{selectedSkill.DisplayName.ToUpperInvariant()} UNLOCKS AT LEVEL {requiredLevel}");
            return;
        }
        if (GetCooldownRemaining(SelectedSlot) > 0f)
        {
            if (_ownerPlayer is PlayerController player)
            {
                player.ShowCombatMessage($"{slotName(SelectedSlot)} recharging");
            }
            return;
        }
        var slot = Slots[SelectedSlot];
        if (_ownerPlayer is PlayerController manaOwner && !manaOwner.TrySpendMana(slot.Skill.ManaCost))
        {
            return;
        }
        if (_ownerPlayer is PlayerController animatedOwner)
        {
            animatedOwner.PlaySkillAnimation(slot.Skill);
        }
        var resolved = LinkSystem.ResolveCast(slot.Skill, slot.Links);
        if (float.IsNaN(resolved.Damage) || float.IsInfinity(resolved.Damage))
        {
            resolved.Damage = 0f;
        }
        if (_ownerPlayer is PlayerController damageOwner)
        {
            float scale = damageOwner.DamageMultiplier * damageOwner.Progression.GetSkillDamageMultiplier(slot.Skill.Id);
            resolved.Damage *= scale;
            // Damage over time grows with the same level, gear and mastery as the hit.
            resolved.BurnDps *= scale;
            resolved.PoisonDps *= scale;
            resolved.GroundFireDps *= scale;
            resolved.ElementalPenetration = damageOwner.ElementalPenetration;
            if (slot.Skill.Type != SkillType.Summon && resolved.Damage > 0f && GD.Randf() < damageOwner.CriticalChance / 100f)
            {
                resolved.IsCritical = true;
                resolved.CriticalMultiplier = damageOwner.CriticalDamage / 100f;
                resolved.Damage *= resolved.CriticalMultiplier;
            }
        }
        resolved.StaggerDamage = Mathf.Max(4f, resolved.Damage * (resolved.Element == DamageElement.Physical ? 0.75f : 0.42f));
        float progressionCooldown = _ownerPlayer is PlayerController progressionOwner
            ? progressionOwner.CooldownMultiplier
            : 1f;
        _cooldowns[slot.Skill.Id] = slot.Skill.Cooldown * resolved.CooldownMultiplier * progressionCooldown;
        if (_ownerPlayer is PlayerController masteryOwner) masteryOwner.Progression.GainSkillMastery(slot.Skill.Id);

        switch (slot.Skill.Type)
        {
            case SkillType.Summon:
                CastSummon(slot.Skill, resolved, target);
                break;
            case SkillType.AreaAttack:
                CastArea(slot.Skill, resolved, target);
                break;
            case SkillType.Projectile:
                CastProjectile(slot.Skill, resolved, target);
                break;
            case SkillType.Buff:
                CastBuff(slot.Skill, resolved);
                break;
            case SkillType.Movement:
                CastMovement(slot.Skill, resolved, target);
                break;
        }
    }

    public float MeleeReach => _ownerPlayer is PlayerController owner && owner.Progression.HeroClass is HeroClass.Runeblade or HeroClass.Berserker or HeroClass.Templar ? 2.75f : 2.15f;
    public bool HasRangedPrimary => _ownerPlayer is PlayerController owner && owner.Progression.HeroClass is HeroClass.Aetherist or HeroClass.Necromancer or HeroClass.Warden or HeroClass.Shadowstalker;

    public bool TryPrimaryAttack(Vector3 target)
    {
        if (_primaryCooldown > 0f || _ownerPlayer is not PlayerController player || player.IsGameplayInputLocked || player.Health <= 0f) return false;
        Vector3 direction = target - player.GlobalPosition;
        direction.Y = 0f;
        if (direction.LengthSquared() < 0.04f) direction = player.GlobalTransform.Basis.Z;
        direction = direction.Normalized();
        player.Face(direction);
        player.PlayCastAnimation();

        float baseDamage = player.Progression.HeroClass switch
        {
            HeroClass.Runeblade => 31f,
            HeroClass.Aetherist => 22f,
            HeroClass.Warden => 25f,
            HeroClass.Berserker => 36f,
            HeroClass.Necromancer => 23f,
            HeroClass.Shadowstalker => 28f,
            HeroClass.Templar => 30f,
            _ => 25f,
        };
        var resolved = new ResolvedCast
        {
            Element = player.Progression.HeroClass is HeroClass.Aetherist or HeroClass.Templar ? DamageElement.Lightning : player.Progression.HeroClass is HeroClass.Warden or HeroClass.Shadowstalker or HeroClass.Necromancer ? DamageElement.Poison : DamageElement.Physical,
            Damage = baseDamage * player.DamageMultiplier,
            StaggerDamage = player.Progression.HeroClass is HeroClass.Runeblade or HeroClass.Berserker or HeroClass.Templar ? 35f : 15f,
            ElementalPenetration = player.ElementalPenetration,
        };
        if (GD.Randf() < player.CriticalChance / 100f)
        {
            resolved.IsCritical = true;
            resolved.CriticalMultiplier = player.CriticalDamage / 100f;
            resolved.Damage *= resolved.CriticalMultiplier;
        }

        float targetDistance = player.GlobalPosition.DistanceTo(target);
        bool rangedPrimary = player.Progression.HeroClass is HeroClass.Aetherist or HeroClass.Necromancer
            || (player.Progression.HeroClass is HeroClass.Warden or HeroClass.Shadowstalker && targetDistance > 2.6f);
        resolved.AttackForm = rangedPrimary ? AttackForm.Projectile : AttackForm.Melee;
        if (rangedPrimary)
        {
            Node? scene = GetTree().CurrentScene;
            if (scene == null) return false;
            var projectile = new Projectile();
            string projectileId = player.Progression.HeroClass switch { HeroClass.Warden => "stone_shot", HeroClass.Shadowstalker => "death_mark", HeroClass.Necromancer => "bone_spear", _ => "arc_surge" };
            projectile.Configure(projectileId, resolved.Damage, direction, resolved);
            projectile.Speed = player.Progression.HeroClass is HeroClass.Warden or HeroClass.Shadowstalker ? 25f : 20f;
            scene.AddChild(projectile);
            projectile.GlobalPosition = player.GlobalPosition + Vector3.Up * 1.35f;
            SkillVfx.SpawnCastRing(scene, player.GlobalPosition, resolved.Element, 0.72f);
            _primaryCooldown = (player.Progression.HeroClass is HeroClass.Warden or HeroClass.Shadowstalker ? 0.58f : 0.72f) * player.AttackIntervalMultiplier;
            player.ShowCombatMessage(player.Progression.HeroClass switch { HeroClass.Warden => "BOW SHOT", HeroClass.Shadowstalker => "SHADOW KNIFE", HeroClass.Necromancer => "BONE SHARD", _ => "AETHER BOLT" });
            return true;
        }

        float range = MeleeReach;
        bool connected = false;
        foreach (Node node in GetTree().GetNodesInGroup("enemies"))
        {
            if (node is not Enemy enemy || !IsInstanceValid(enemy)) continue;
            Vector3 toEnemy = enemy.GlobalPosition - player.GlobalPosition;
            toEnemy.Y = 0f;
            if (!enemy.IsAlive || toEnemy.Length() > range || direction.Dot(toEnemy.Normalized()) <= 0.12f) continue;
            enemy.TakeDamage(resolved.Damage, resolved.Element, resolved);
            enemy.Knockback(direction, 3.2f);
            connected = true;
        }
        foreach (Node node in GetTree().GetNodesInGroup("warden_pylons"))
        {
            if (node is not WardenPylon pylon || !IsInstanceValid(pylon)) continue;
            Vector3 toPylon = pylon.GlobalPosition - player.GlobalPosition;
            toPylon.Y = 0f;
            if (toPylon.Length() <= range && direction.Dot(toPylon.Normalized()) > 0.12f) pylon.TakeDamage(resolved.Damage, resolved.Element, resolved);
        }
        Node? impactScene = GetTree().CurrentScene;
        if (impactScene != null) SkillVfx.SpawnMeleeHit(impactScene, player.GlobalPosition + direction * 1.5f + Vector3.Up * 0.7f);
        if (connected) player.TriggerHitFeedback(0.09f, false);
        _primaryCooldown = (player.Progression.HeroClass switch { HeroClass.Berserker => 0.82f, HeroClass.Templar => 0.72f, HeroClass.Runeblade => 0.62f, _ => 0.4f }) * player.AttackIntervalMultiplier;
        player.ShowCombatMessage(player.Progression.HeroClass switch { HeroClass.Berserker => "HEAVY CLEAVE", HeroClass.Templar => "HAMMER BLOW", HeroClass.Runeblade => "RUNE SLASH", _ => "DAGGER CUT" });
        return true;
    }

    private string slotName(int index) => index >= 0 && index < Slots.Count ? Slots[index].Skill.DisplayName : "Skill";

    private void CastBuff(SkillData skill, ResolvedCast resolved)
    {
        if (_ownerPlayer is PlayerController player)
        {
            if (skill.Id == "aether_pulse")
            {
                var pulseScene = GetTree().CurrentScene;
                if (pulseScene != null)
                {
                    SkillVfx.SpawnCastRing(pulseScene, player.GlobalPosition, DamageElement.Lightning, 0.8f);
                    SkillVfx.SpawnLinkLayers(pulseScene, player.GlobalPosition, resolved);
                }
                player.ShowCombatMessage("AETHER PULSE — no damage");
                return;
            }
            player.ActivateBuff(skill.Id, 6f * resolved.DurationMultiplier);
            var scene = GetTree().CurrentScene;
            if (scene != null)
            {
                SkillVfx.SpawnCastRing(scene, player.GlobalPosition, skill.DamageElement, 1.7f);
                SkillVfx.SpawnLinkLayers(scene, player.GlobalPosition, resolved);
            }
        }
        GD.Print($"[Caster] Buff cast: {skill.DisplayName}");
    }

    private void CastMovement(SkillData skill, ResolvedCast resolved, Vector3 target)
    {
        if (_ownerPlayer is not PlayerController player)
        {
            return;
        }
        Vector3 from = player.GlobalPosition;
        Vector3 direction = target - from;
        direction.Y = 0f;
        // Mana and cooldown are already paid: a cursor on the hero dashes forward instead of fizzling.
        if (direction.Length() < 0.3f) direction = player.GlobalTransform.Basis.Z * 4f;
        Vector3 destination = PlayerController.ClampToArena(from + direction.Normalized() * Mathf.Min(7f, direction.Length()));
        destination.Y = 0.2f;
        var scene = GetTree().CurrentScene;
        if (scene == null)
        {
            return;
        }
        SkillVfx.SpawnDashTrail(scene, from, destination, resolved.Element, resolved.HasLightningInfusion);
        SkillVfx.SpawnLinkLayers(scene, destination, resolved);
        player.DashTo(destination);
        foreach (var node in GetTree().GetNodesInGroup("enemies"))
        {
            if (node is Enemy enemy && IsInstanceValid(enemy) && enemy.GlobalPosition.DistanceTo(destination) < 2.7f)
            {
                enemy.TakeDamage(resolved.Damage, resolved.Element, resolved);
            }
        }
        DamagePylonsInRadius(destination, 2.7f, resolved);
        GD.Print($"[Caster] Movement {skill.DisplayName} dash={direction.Length():0.0} linked={resolved.HasLightningInfusion}");
    }

    private void CastSummon(SkillData skill, ResolvedCast resolved, Vector3 target)
    {
        var scene = GetTree().CurrentScene;
        if (scene == null || _ownerPlayer == null)
        {
            return;
        }
        RetireOldMinions(skill.Id);
        Vector3 reach = target - _ownerPlayer.GlobalPosition;
        reach.Y = 0f;
        if (reach.Length() > AreaCastRange) target = _ownerPlayer.GlobalPosition + reach.Normalized() * AreaCastRange;
        var minion = new Minion();
        minion.Configure(skill, resolved, _ownerPlayer);
        scene.AddChild(minion);
        Vector3 spawn = target;
        spawn.Y = 0.2f;
        minion.GlobalPosition = spawn;
        SkillVfx.SpawnSummon(scene, spawn, resolved.Element, resolved.LightningForm);
        SkillVfx.SpawnLinkLayers(scene, spawn, resolved);
        GD.Print($"[Caster] Summoned {skill.DisplayName} lightningForm={resolved.LightningForm}");
    }

    private void RetireOldMinions(string skillId)
    {
        var all = new List<Minion>();
        var same = new List<Minion>();
        foreach (Node node in GetTree().GetNodesInGroup("minions"))
        {
            if (node is not Minion minion || minion.IsQueuedForDeletion()) continue;
            all.Add(minion);
            if (minion.SkillId == skillId) same.Add(minion);
        }
        if (same.Count >= MaxMinionsPerSkill) same[0].QueueFree();
        else if (all.Count >= MaxMinions) all[0].QueueFree();
    }

    private void CastArea(SkillData skill, ResolvedCast resolved, Vector3 target)
    {
        var scene = GetTree().CurrentScene;
        if (scene == null)
        {
            return;
        }
        if (_ownerPlayer == null) return;
        Vector3 origin = _ownerPlayer.GlobalPosition;
        Vector3 aim = target - origin;
        aim.Y = 0f;
        Vector3 facing = aim.LengthSquared() > 0.04f ? aim.Normalized() : _ownerPlayer.GlobalTransform.Basis.Z.Normalized();
        float radius = 4f;
        bool cone = skill.Id == "rune_cleave";
        if (cone)
        {
            target = origin + facing * 2.2f;
        }
        else if (skill.Id is "blade_vortex" or "venom_knives" or "fan_of_knives" or "seismic_rage" or "judgment_bell" or "ice_nova" or "plague_nova")
        {
            target = origin;
            radius = 4.6f;
        }
        else if (aim.Length() > AreaCastRange)
        {
            target = origin + facing * AreaCastRange;
        }
        target.Y = 0.1f;
        SkillVfx.SpawnSkillImpact(scene, skill, target, resolved);

        foreach (var n in GetTree().GetNodesInGroup("enemies"))
        {
            if (n is not Enemy e || !IsInstanceValid(e)) continue;
            bool hit;
            if (cone)
            {
                Vector3 toEnemy = e.GlobalPosition - origin;
                toEnemy.Y = 0f;
                hit = toEnemy.Length() <= ConeRange && (toEnemy.Length() < 1.2f || facing.Dot(toEnemy.Normalized()) > 0.3f);
            }
            else
            {
                hit = e.GlobalPosition.DistanceTo(target) <= radius;
            }
            if (hit) e.TakeDamage(resolved.Damage, resolved.Element, resolved);
        }
        DamagePylonsInRadius(target, radius, resolved);

        if (resolved.HasGroundFire)
        {
            var ground = new BurningGround();
            ground.Configure(resolved.GroundFireDps, resolved.GroundFireDuration, resolved.GroundFireRadius, resolved);
            scene.AddChild(ground);
            ground.GlobalPosition = target;
        }
        GD.Print($"[Caster] Area {skill.DisplayName} dmg={resolved.Damage} groundFire={resolved.HasGroundFire}");
    }

    private void CastProjectile(SkillData skill, ResolvedCast resolved, Vector3 target)
    {
        var scene = GetTree().CurrentScene;
        if (scene == null || _ownerPlayer == null)
        {
            return;
        }
        Vector3 from = _ownerPlayer.GlobalPosition + new Vector3(0, 1.4f, 0);
        Vector3 dir = target - from;
        dir.Y = 0f;
        if (dir.Length() < 0.5f)
        {
            dir = -_ownerPlayer.GlobalTransform.Basis.Z;
        }
        var proj = new Projectile();
        proj.Configure(skill.Id, resolved.Damage, dir.Normalized(), resolved);
        scene.AddChild(proj);
        proj.GlobalPosition = from;
        SkillVfx.SpawnCastRing(scene, from, resolved.Element, 1f);
        SkillVfx.SpawnLinkLayers(scene, from, resolved);
        GD.Print($"[Caster] Projectile {skill.DisplayName} chain={resolved.ChainCount}");
    }

    private void DamagePylonsInRadius(Vector3 center, float radius, ResolvedCast resolved)
    {
        foreach (Node node in GetTree().GetNodesInGroup("warden_pylons"))
        {
            if (node is WardenPylon pylon && IsInstanceValid(pylon) && pylon.GlobalPosition.DistanceTo(center) <= radius)
            {
                pylon.TakeDamage(resolved.Damage, resolved.Element, resolved);
            }
        }
    }

    private static void SpawnExplosionVisual(Node scene, Vector3 pos, DamageElement element)
    {
        var mat = new StandardMaterial3D
        {
            AlbedoColor = element == DamageElement.Fire ? new Color(1f, 0.4f, 0.1f) : new Color(0.6f, 0.8f, 1f),
            EmissionEnabled = true,
            Emission = new Color(1f, 0.5f, 0.1f),
            EmissionEnergyMultiplier = 2f,
        };
        var mesh = new MeshInstance3D { Mesh = new SphereMesh { Radius = 1.2f, Height = 2.4f } };
        mesh.SetSurfaceOverrideMaterial(0, mat);
        scene.AddChild(mesh);
        mesh.GlobalPosition = pos + new Vector3(0, 1f, 0);
        var tween = mesh.CreateTween();
        tween.TweenProperty(mesh, "scale", Vector3.One * 2f, 0.25);
        tween.TweenCallback(Callable.From(mesh.QueueFree));
    }
}
