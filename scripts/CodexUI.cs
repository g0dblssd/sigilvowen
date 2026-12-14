using System;
using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Reference book: every class, skill, support link and control.</summary>
public partial class CodexUI : CanvasLayer
{
    private VBoxContainer _page = null!;
    private readonly List<Button> _tabs = new();

    public CodexUI()
    {
        Layer = 125;
        ProcessMode = ProcessModeEnum.Always;
    }

    public override void _Ready()
    {
        var window = new UiWindow("CODEX", $"{Enum.GetValues<HeroClass>().Length} classes  ·  {SkillCatalog.All.Count} skills  ·  {LinkCatalog.All.Count} support links", new Vector2(1100f, 700f), QueueFree);
        AddChild(window);
        var columns = UiKit.Row(14);
        columns.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
        window.Body.AddChild(columns);
        var tabs = UiKit.Column(4);
        tabs.CustomMinimumSize = new Vector2(200f, 0f);
        columns.AddChild(tabs);
        _page = UiKit.Column(6);
        columns.AddChild(UiKit.Scroll(_page));

        foreach (HeroClass heroClass in Enum.GetValues<HeroClass>()) AddTab(tabs, heroClass.ToString().ToUpperInvariant(), () => ShowClass(heroClass));
        AddTab(tabs, "UNIVERSAL", ShowUniversal);
        AddTab(tabs, "SUPPORT LINKS", ShowLinks);
        AddTab(tabs, "CONTROLS", ShowControls);
        Select(0, () => ShowClass(HeroClass.Runeblade));
    }

    private void AddTab(Container parent, string text, Action show)
    {
        int index = _tabs.Count;
        Button tab = UiKit.Button(text, () => Select(index, show), 13, 38f);
        _tabs.Add(tab);
        parent.AddChild(tab);
    }

    private void Select(int index, Action show)
    {
        for (int i = 0; i < _tabs.Count; i++) _tabs[i].AddThemeColorOverride("font_color", i == index ? UiTheme.Gold : UiTheme.Muted);
        UiKit.Clear(_page);
        show();
    }

    private void ShowClass(HeroClass heroClass)
    {
        _page.AddChild(UiKit.Label(heroClass.ToString().ToUpperInvariant(), 26, SkillInfo.ClassColor(heroClass), UiTheme.Heading));
        _page.AddChild(UiKit.Wrapped(SkillInfo.ClassDescription(heroClass), 17, UiTheme.Text, 500f));
        _page.AddChild(new UiDivider());
        foreach (SkillData skill in SkillCatalog.All.FindAll(s => s.RequiredClass == heroClass)) _page.AddChild(SkillRow(skill));
    }

    private void ShowUniversal()
    {
        _page.AddChild(UiKit.Label("UNIVERSAL SKILLS", 24, UiTheme.Gold, UiTheme.Heading));
        foreach (SkillData skill in SkillCatalog.All.FindAll(s => s.RequiredClass == null)) _page.AddChild(SkillRow(skill));
    }

    private void ShowLinks()
    {
        _page.AddChild(UiKit.Label("SUPPORT LINKS", 24, UiTheme.Gold, UiTheme.Heading));
        _page.AddChild(UiKit.Wrapped($"Socket up to {SkillData.MaxLinkCharges} links into a skill. Levelling up and defeating vault guardians unseal more.", 16, UiTheme.Muted, 500f));
        foreach (SkillLinkData link in LinkCatalog.All) _page.AddChild(Entry(null, $"◆ {link.DisplayName}", "", link.Description, UiTheme.Arcane));
    }

    private void ShowControls()
    {
        _page.AddChild(UiKit.Label("CONTROLS", 24, UiTheme.Gold, UiTheme.Heading));
        _page.AddChild(ControlsList());
    }

    public static Control ControlsList()
    {
        (string, string)[] rows =
        {
            ("Left mouse", "Move; attack the enemy under the cursor (hold to repeat)"), ("Right mouse / Shift+LMB", "Attack in place"), ("Space", "Evade toward the cursor"),
            ("1 – 6,  Z X C V", "Cast hotbar skills at the cursor"), ("Q", "Drink life flask"), ("F", "Pick up loot"), ("E", "Speak with townsfolk"),
            ("I", "Inventory"), ("L", "Link forge"), ("P", "Passive constellation"), ("D", "Vault of torment"), ("Esc", "Close window / pause"),
        };
        var grid = new GridContainer { Columns = 2 };
        grid.AddThemeConstantOverride("h_separation", 30);
        grid.AddThemeConstantOverride("v_separation", 4);
        foreach ((string key, string action) in rows)
        {
            grid.AddChild(UiKit.Label(key, 16, UiTheme.Gold, UiTheme.Bold));
            grid.AddChild(UiKit.Label(action, 16, UiTheme.Text));
        }
        return grid;
    }

    private static Control SkillRow(SkillData skill)
    {
        string level = skill.RequiredClass is HeroClass owner ? $"level {ClassLoadouts.RequiredLevel(owner, skill.Id, PlayerProgression.MaxLevel)}  ·  " : "";
        string meta = $"{SkillInfo.TypeName(skill.Type)}  ·  {skill.DamageElement}  ·  {level}{skill.ManaCost:0} mana  ·  {skill.Cooldown:0.0#}s"
            + (skill.BaseDamage > 0f ? $"  ·  {skill.BaseDamage:0} damage" : "");
        return Entry(SkillIconCatalog.Get(skill.Id), skill.DisplayName, meta, SkillInfo.Describe(skill), SkillInfo.ElementColor(skill.DamageElement));
    }

    private static Control Entry(Texture2D? icon, string name, string meta, string description, Color color)
    {
        PanelContainer panel = UiKit.Framed(UiTheme.Inset(8));
        var row = UiKit.Row(12);
        panel.AddChild(row);
        if (icon != null)
        {
            TextureRect image = UiKit.Icon(icon, new Vector2(56f, 56f));
            image.Modulate = new Color(1.3f, 1.25f, 1.18f);
            row.AddChild(image);
        }
        var text = UiKit.Column(1);
        text.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        row.AddChild(text);
        text.AddChild(UiKit.Label(name, 17, color, UiTheme.Bold));
        if (meta.Length > 0) text.AddChild(UiKit.Label(meta, 13, UiTheme.Muted));
        text.AddChild(UiKit.Wrapped(description, 15, UiTheme.Text, 400f));
        return panel;
    }

    public override void _Input(InputEvent @event)
    {
        if (@event is InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape })
        {
            GetViewport().SetInputAsHandled();
            QueueFree();
        }
    }
}
