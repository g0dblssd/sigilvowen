using System.Collections.Generic;
using Godot;

namespace Sigilwoven;

/// <summary>Link forge: pick a hotbar socket, a skill and up to two support links.</summary>
public partial class LinkMenuUI : CanvasLayer, IGameWindow
{
    private SkillCaster? _caster;
    private PlayerProgression? _progression;
    private UiWindow? _window;
    private HBoxContainer _slotRow = null!;
    private VBoxContainer _skillList = null!;
    private VBoxContainer _linkList = null!;
    private RichTextLabel _preview = null!;
    private TextureRect _previewIcon = null!;
    private Label _linkHeader = null!;
    private Label _status = null!;
    private Button _apply = null!;
    private int _slot;
    private SkillData? _skill;
    private readonly List<SkillLinkData> _links = new();

    public void Setup(SkillCaster caster, PlayerProgression progression)
    {
        _caster = caster;
        _progression = progression;
        _progression.LinkUnlocked += OnLinkUnlocked;
        _progression.Changed += OnProgressionChanged;
    }

    public bool IsOpen() => Visible;

    public override void _Ready()
    {
        Layer = 10;
        Visible = false;
        ProcessMode = ProcessModeEnum.Always;
        _window = new UiWindow("SIGIL LINK FORGE", "Weave a skill and its support links into a hotbar socket", new Vector2(1120f, 700f), () => SetOpen(false), "CLOSE  [L]");
        AddChild(_window);

        _slotRow = UiKit.Row(6);
        _slotRow.Alignment = BoxContainer.AlignmentMode.Center;
        _window.Body.AddChild(_slotRow);

        var columns = UiKit.Row(12);
        columns.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
        _window.Body.AddChild(columns);

        _skillList = UiKit.Column(4);
        Section(columns, "SKILLS", UiKit.Scroll(_skillList), 290f, false);

        var previewBody = UiKit.Column(8);
        _previewIcon = UiKit.Icon(null!, new Vector2(96f, 96f));
        previewBody.AddChild(_previewIcon);
        _preview = new RichTextLabel { BbcodeEnabled = true, SizeFlagsVertical = Control.SizeFlags.ExpandFill };
        _preview.AddThemeFontSizeOverride("normal_font_size", 15);
        _preview.AddThemeFontSizeOverride("bold_font_size", 19);
        _preview.AddThemeFontOverride("bold_font", UiTheme.Bold);
        previewBody.AddChild(_preview);
        Section(columns, "RESULTING CAST", previewBody, 300f, true);

        _linkList = UiKit.Column(5);
        _linkHeader = Section(columns, "SUPPORT LINKS", UiKit.Scroll(_linkList), 390f, false);

        var footer = UiKit.Row(12);
        _window.Body.AddChild(footer);
        _status = UiKit.Wrapped("", 15, UiTheme.Muted);
        _status.VerticalAlignment = VerticalAlignment.Center;
        footer.AddChild(_status);
        _apply = UiKit.Button("WEAVE INTO SOCKET", OnApply, 16, 46f);
        _apply.CustomMinimumSize = new Vector2(300f, 46f);
        footer.AddChild(_apply);

        UiWindows.Register(UiWindows.Links, this);
    }

    private static Label Section(Container parent, string title, Control content, float width, bool expand)
    {
        PanelContainer panel = UiKit.Framed(UiTheme.Inset(10));
        panel.CustomMinimumSize = new Vector2(width, 0f);
        if (expand) panel.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill;
        parent.AddChild(panel);
        var column = UiKit.Column(8);
        panel.AddChild(column);
        Label heading = UiKit.Label(title, 14, UiTheme.Bronze, UiTheme.Heading);
        column.AddChild(heading);
        content.SizeFlagsVertical = Control.SizeFlags.ExpandFill;
        column.AddChild(content);
        return heading;
    }

    public override void _ExitTree()
    {
        UiWindows.Unregister(UiWindows.Links, this);
        if (_progression != null)
        {
            _progression.LinkUnlocked -= OnLinkUnlocked;
            _progression.Changed -= OnProgressionChanged;
        }
    }

    public void SetOpen(bool open)
    {
        Visible = open;
        if (open && _caster != null)
        {
            SelectSlot(_caster.SelectedSlot);
            SetStatus("Choose a socket, then a skill and its links.", UiTheme.Muted);
        }
        // Click-to-move needs a visible cursor both in and out of the menu.
        Input.MouseMode = Input.MouseModeEnum.Visible;
    }

    private void SelectSlot(int index)
    {
        if (_caster == null || index < 0 || index >= _caster.Slots.Count) return;
        _slot = index;
        _skill = _caster.Slots[index].Skill;
        _links.Clear();
        _links.AddRange(_caster.Slots[index].Links);
        Rebuild();
    }

    private void SelectSkill(SkillData skill)
    {
        _skill = skill;
        _links.RemoveAll(link => LinkSystem.GetIncompatibilityReason(skill, link) != null);
        SetStatus($"{_caster?.GetLinkCharges(skill)}/{SkillData.MaxLinkCharges} mix charges free for {skill.DisplayName}.", UiTheme.Muted);
        Rebuild();
    }

    private void Rebuild()
    {
        if (_caster == null || _progression == null || _skill == null) return;
        UiTooltip.HideAll();
        UiKit.Clear(_slotRow);
        for (int i = 0; i < _caster.Slots.Count; i++)
        {
            int index = i;
            SkillCaster.Slot bound = _caster.Slots[i];
            var socket = new ActionSlot
            {
                Kind = ActionSlot.SlotKind.Skill, Key = SkillInfo.HotbarKeys[i], Icon = SkillIconCatalog.Get(bound.Skill.Id),
                Accent = SkillInfo.ElementColor(bound.Skill.DamageElement).Darkened(0.3f), Selected = i == _slot, Links = bound.Links.Count,
                Locked = _progression.IsSkillUnlocked(bound.Skill.Id) ? "" : $"Lv {_progression.GetSkillRequiredLevel(bound.Skill.Id)}",
                CustomMinimumSize = new Vector2(58f, 58f),
            };
            socket.GuiInput += @event =>
            {
                if (@event is InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left }) { socket.AcceptEvent(); SelectSlot(index); }
            };
            UiTooltip.Attach(socket, () => UiTooltip.Card(SkillInfo.Tooltip(bound.Skill, bound.Links, Player()), SkillInfo.ElementColor(bound.Skill.DamageElement)));
            _slotRow.AddChild(socket);
        }

        RebuildSkills();
        RebuildLinks();
        RefreshPreview();
    }

    private PlayerController? Player() => GetTree().GetFirstNodeInGroup("player") as PlayerController;

    private void RebuildSkills()
    {
        var scroll = (ScrollContainer)_skillList.GetParent();
        int offset = scroll.ScrollVertical;
        UiKit.Clear(_skillList);
        var usable = SkillCatalog.All.FindAll(skill => skill.IsAllowedFor(_progression!.HeroClass));
        usable.Sort((a, b) => _progression!.GetSkillRequiredLevel(a.Id).CompareTo(_progression.GetSkillRequiredLevel(b.Id)));
        foreach (SkillData skill in usable)
        {
            bool unlocked = _progression!.IsSkillUnlocked(skill.Id);
            Button row = UiKit.Button(unlocked ? skill.DisplayName : $"{skill.DisplayName}  ·  Lv {_progression.GetSkillRequiredLevel(skill.Id)}", () => SelectSkill(skill), 13, 40f);
            row.Icon = SkillIconCatalog.Get(skill.Id);
            row.ExpandIcon = true;
            row.AddThemeConstantOverride("icon_max_width", 34);
            row.Alignment = HorizontalAlignment.Left;
            row.ClipText = true;
            row.AddThemeFontOverride("font", UiTheme.Bold);
            row.AddThemeFontSizeOverride("font_size", 15);
            row.Disabled = !unlocked;
            if (skill == _skill) row.AddThemeStyleboxOverride("normal", UiTheme.Box(new Color(0.22f, 0.15f, 0.06f), UiTheme.Gold, 2, 2, 8));
            UiTooltip.Attach(row, () => UiTooltip.Card(SkillInfo.Tooltip(skill, System.Array.Empty<SkillLinkData>(), Player()), SkillInfo.ElementColor(skill.DamageElement)));
            _skillList.AddChild(row);
        }
        scroll.SetDeferred(ScrollContainer.PropertyName.ScrollVertical, offset);
    }

    private void RebuildLinks()
    {
        UiKit.Clear(_linkList);
        foreach (SkillLinkData link in LinkCatalog.All)
        {
            bool unlocked = _progression!.IsLinkUnlocked(link.Id);
            bool compatible = LinkSystem.GetIncompatibilityReason(_skill!, link) == null;
            bool socketed = _links.Contains(link);
            bool usable = unlocked && compatible && (socketed || _links.Count < SkillData.MaxLinkCharges);
            Color border = socketed ? UiTheme.Arcane : UiTheme.Faint;
            PanelContainer row = UiKit.Framed(UiTheme.Box(socketed ? new Color(0.06f, 0.11f, 0.17f) : new Color(0.05f, 0.042f, 0.035f), border, socketed ? 2 : 1, 2, 8));
            row.MouseFilter = Control.MouseFilterEnum.Stop;
            var text = UiKit.Column(1);
            row.AddChild(text);
            if (!unlocked) row.TooltipText = "Unsealed by levelling up or by defeating vault guardians.";
            string state = socketed ? "  ·  SOCKETED" : !unlocked ? "  ·  sealed" : !compatible ? "  ·  incompatible" : "";
            text.AddChild(UiKit.Label($"◆ {link.DisplayName}{state}", 15, socketed ? UiTheme.Arcane : usable ? UiTheme.Text : UiTheme.Muted, UiTheme.Bold));
            text.AddChild(UiKit.Wrapped(link.Description, 13, UiTheme.Muted, 300f));
            row.Modulate = usable ? Colors.White : new Color(1f, 1f, 1f, 0.45f);
            if (usable)
            {
                row.MouseDefaultCursorShape = Control.CursorShape.PointingHand;
                row.GuiInput += @event =>
                {
                    if (@event is not InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left }) return;
                    row.AcceptEvent();
                    if (!_links.Remove(link)) _links.Add(link);
                    Callable.From(() => { RebuildLinks(); RefreshPreview(); }).CallDeferred();
                };
            }
            _linkList.AddChild(row);
        }
        _linkHeader.Text = $"SUPPORT LINKS  {_links.Count}/{SkillData.MaxLinkCharges}";
    }

    private void RefreshPreview()
    {
        if (_skill == null) return;
        _previewIcon.Texture = SkillIconCatalog.Get(_skill.Id);
        _preview.Text = SkillInfo.Tooltip(_skill, _links, Player());
        _apply.Text = $"WEAVE INTO SOCKET [{SkillInfo.HotbarKeys[_slot]}]";
        _apply.Disabled = _progression?.IsSkillUnlocked(_skill.Id) != true;
    }

    private void OnApply()
    {
        if (_caster == null || _skill == null) return;
        if (!_caster.TryBindSlot(_slot, _skill, new List<SkillLinkData>(_links), out string error))
        {
            SetStatus(error, UiTheme.Bad);
            return;
        }
        SetStatus($"{_skill.DisplayName} bound to socket {SkillInfo.HotbarKeys[_slot]} with {_links.Count} link{(_links.Count == 1 ? "" : "s")}.", UiTheme.Good);
        GD.Print($"[Links] Slot {_slot + 1} set to {_skill.Id} + {_links.Count} links, charges={_caster.GetLinkCharges(_skill)}");
        Rebuild();
    }

    private void SetStatus(string text, Color color)
    {
        _status.Text = text;
        _status.AddThemeColorOverride("font_color", color);
    }

    private void OnLinkUnlocked(string linkId)
    {
        if (!Visible || LinkCatalog.ById(linkId) is not SkillLinkData link) return;
        SetStatus($"Unlocked: {link.DisplayName}.", UiTheme.Good);
        RebuildLinks();
    }

    private void OnProgressionChanged()
    {
        if (Visible) RebuildSkills();
    }
}
